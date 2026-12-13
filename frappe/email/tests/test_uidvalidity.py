# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

"""Standalone regression tests for ``EmailServer.check_imap_uidvalidity``.

``parse_imap_response`` returns the UIDVALIDITY as a **str** while
``EmailAccount.uid_validity`` comes from the database as an **int**: comparing
the two directly made every pull look like a UIDVALIDITY change and reset the
uid of every Communication to -1.

Run with ``python -m pytest -q frappe/email/tests/test_uidvalidity.py``.
No bench/site is required: the framework is stubbed before ``frappe.email.receive``
is loaded, and only ``frappe.db.set_value`` / ``frappe.flags`` are exercised.
"""

import importlib.util
import sys
import types
from pathlib import Path

RECEIVE_PY = Path(__file__).resolve().parents[1] / "receive.py"


class _Stub(Exception):
	"""Stand-in for framework symbols receive.py only references, never calls here."""


def _identity(value):
	return value


def _cint(value):
	return 0 if value in (None, "") else int(value)


def _module(name, **attributes):
	module = types.ModuleType(name)
	module.__dict__.update(attributes)
	sys.modules[name] = module
	return module


def _load_receive():
	# Only the symbols receive.py imports are provided, so a missing one fails loudly
	# instead of silently returning a mock.
	_module("frappe", _=_identity, safe_decode=_identity, safe_encode=_identity, ValidationError=_Stub)
	_module("frappe.core")
	_module("frappe.core.doctype")
	_module("frappe.core.doctype.file")
	_module("frappe.core.doctype.file.exceptions", MaxFileSizeReachedError=_Stub)
	_module("frappe.core.doctype.file.utils", get_random_filename=_identity)
	_module("frappe.email")
	_module("frappe.email.oauth", Oauth=_Stub)
	_module(
		"frappe.utils",
		add_days=_identity,
		cint=_cint,
		convert_utc_to_system_timezone=_identity,
		cstr=str,
		extract_email_id=_identity,
		get_datetime=_identity,
		get_string_between=_identity,
		markdown=_identity,
		now=_identity,
		parse_addr=_identity,
		sanitize_html=_identity,
		strip=_identity,
	)
	_module("frappe.utils.html_utils", clean_email_html=_identity)
	_module("frappe.utils.user", is_system_user=lambda user=None: False)
	_module("chardet")
	_module("email_reply_parser", EmailReplyParser=_Stub)

	spec = importlib.util.spec_from_file_location("frappe.email.receive", RECEIVE_PY)
	module = importlib.util.module_from_spec(spec)
	sys.modules["frappe.email.receive"] = module
	spec.loader.exec_module(module)
	return module


receive = _load_receive()
frappe = sys.modules["frappe"]


class _FakeImap:
	def __init__(self, uid_validity, uidnext):
		self.response = f"INBOX (UIDVALIDITY {uid_validity} UIDNEXT {uidnext})".encode()

	def status(self, folder, items):
		return "OK", [self.response]


class _DbRecorder:
	"""Records ``frappe.db.set_value`` calls as (doctype, name, fieldname, value, kwargs)."""

	def __init__(self):
		self.calls = []

	def set_value(self, doctype, name, fieldname=None, value=None, **kwargs):
		self.calls.append((doctype, name, fieldname, value, kwargs))


def _make_server(stored_uid_validity, imap_uid_validity, uidnext=42):
	"""Build an EmailServer without connecting: only settings and imap are used."""
	frappe.flags = types.SimpleNamespace()
	frappe.db = _DbRecorder()

	server = receive.EmailServer.__new__(receive.EmailServer)
	server.settings = types.SimpleNamespace(
		uid_validity=stored_uid_validity,
		email_account="account@example.com",
		email_account_name="account@example.com",
		use_imap=0,
		initial_sync_count=100,
		email_sync_rule="ALL",
	)
	server.imap = _FakeImap(imap_uid_validity, uidnext)
	server.uid_reindexed = False
	return server


def _repairs(db):
	"""Calls that reset the uid of every Communication to -1."""
	return [call for call in db.calls if call[0] == "Communication" and call[2] == "uid" and call[3] == -1]


def test_int_stored_vs_str_from_imap_does_not_repair():
	"""(a) int 3280756681 stored vs '3280756681' from the server: no repair."""
	server = _make_server(3280756681, 3280756681)

	server.check_imap_uidvalidity("INBOX")

	assert _repairs(frappe.db) == []

	uidnext_updates = [call for call in frappe.db.calls if call[2] == "uidnext"]
	assert len(uidnext_updates) == 1
	assert uidnext_updates[0][3] == 42
	assert not hasattr(frappe.flags, "initial_sync")
	assert server.uid_reindexed is False


def test_changed_uid_validity_triggers_repair():
	"""(b) stored 111 vs '222' from the server: the repair is triggered."""
	server = _make_server(111, 222)

	server.check_imap_uidvalidity("INBOX")

	assert len(_repairs(frappe.db)) == 1
	assert server.uid_reindexed is True


def test_missing_uid_validity_marks_initial_sync_and_repairs():
	"""(c) nothing stored yet: initial_sync is flagged and the repair is triggered."""
	server = _make_server(None, 222)

	server.check_imap_uidvalidity("INBOX")

	assert frappe.flags.initial_sync is True
	assert len(_repairs(frappe.db)) == 1
