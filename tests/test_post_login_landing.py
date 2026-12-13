"""Landing post-login (/desk) et cache de page sur pour les sessions.

Deux gates de la fourche sont couvertes ici :

- GATE-DESK-LANDING (frappe/www/login.py) : un System User sans `redirect-to`
  explicite repart vers /desk, sans passer par `get_default_path()` (qui
  resolvait vers l'espace de travail par defaut, capte par helpdesk -> /help).
- GATE-CACHE-USER-SAFE (frappe/website/utils.py::can_cache) : le HTML de page
  n'est ni mis en cache ni resservi a un utilisateur connecte. La cle de cache
  (prefixe + path + lang) n'inclut pas l'utilisateur, donc le HTML rendu pour
  un Guest/Website User (avatar sans entree "Desk") etait resservi au System
  User pendant le TTL, et le nom d'un utilisateur fuyait vers un autre.

Le test est standalone : aucune installation de frappe (ni site, ni base) n'est
requise. Les modules importes par les modules sous test sont stubbes dans
`sys.modules` (restaures apres chaque test), et les modules sous test sont
charges par chemin.

    python -m pytest -q tests/test_post_login_landing.py
"""

import importlib.util
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


class _Dict(dict):
	"""Stand-in minimal de `frappe._dict` (acces attribut + item)."""

	def __getattr__(self, key):
		try:
			return self[key]
		except KeyError:
			raise AttributeError(key)

	def __setattr__(self, key, value):
		self[key] = value


class Redirect(Exception):
	def __init__(self, http_status_code=301):
		super().__init__("redirect")
		self.http_status_code = http_status_code


def _cint(value):
	return 0 if value in (None, "") else int(value)


class _Stub:
	"""Stand-in pour les symboles du framework seulement references, jamais appeles ici."""


STATE = {
	"is_system_user": False,
	"default_path": None,
	"home_page": "home",
	"website_settings_context": {},
	"calls": [],
}


def _stub(monkeypatch, name, **attrs):
	module = types.ModuleType(name)
	module.__dict__.update(attrs)
	monkeypatch.setitem(sys.modules, name, module)
	return module


def _install_stubs(monkeypatch):
	frappe = _stub(
		monkeypatch,
		"frappe",
		_dict=_Dict,
		_=lambda s, *a, **k: s.format(*a) if a else s,
		local=_Dict(
			request=_Dict(args=_Dict(), scheme="https", path="/login"),
			flags=_Dict(),
			conf=_Dict(),
			lang="en",
		),
		session=_Dict(user="Guest", data=_Dict(user_type="System User")),
		conf=_Dict(developer_mode=0, disable_website_cache=0, website_context={}),
		request=None,
		db=_Dict(get_value=lambda *a, **k: None),
		cache=_Dict(get_value=lambda *a, **k: None, set_value=lambda *a, **k: None),
		Redirect=Redirect,
		whitelist=lambda **kw: lambda fn: fn,
		get_website_settings=lambda key=None: (
			STATE["website_settings_context"].get(key) if key else STATE["website_settings_context"]
		),
		get_system_settings=lambda key=None: None,
		get_hooks=lambda *a, **k: [],
		get_attr=lambda path: lambda *a, **k: None,
		get_template=lambda path: _Dict(render=lambda: ""),
		get_all=lambda *a, **k: [],
		generate_hash=lambda: "hash",
		throw=lambda *a, **k: None,
		respond_as_web_page=lambda *a, **k: None,
		sendmail=lambda *a, **k: None,
		enqueue=lambda *a, **k: None,
		log_error=lambda *a, **k: None,
		clear_messages=lambda: None,
		get_traceback=lambda *a, **k: "",
		DoesNotExistError=type("DoesNotExistError", (Exception,), {}),
		OutgoingEmailError=type("OutgoingEmailError", (Exception,), {}),
		PermissionError=type("PermissionError", (Exception,), {}),
	)
	frappe.flags = frappe.local.flags

	_stub(
		monkeypatch,
		"frappe.utils",
		cint=_cint,
		cstr=str,
		get_request_host=lambda request: "site.local",
		get_url=lambda path, **k: f"https://site.local{path}",
		get_assets_json=lambda *a, **k: {},
		get_build_version=lambda: "v",
		get_system_timezone=lambda: "UTC",
		md_to_html=lambda *a, **k: "",
	)
	_stub(
		monkeypatch,
		"frappe.utils.data",
		escape_html=lambda s: str(s),
		get_url_to_workspace=lambda *a, **k: "/desk",
	)
	_stub(monkeypatch, "frappe.utils.user", is_portal_user=lambda user=None: False)
	_stub(monkeypatch, "frappe.utils.html_utils", get_icon_html=lambda *a, **k: "")
	_stub(monkeypatch, "frappe.utils.jinja", guess_is_path=lambda p: True)
	_stub(
		monkeypatch,
		"frappe.utils.oauth",
		get_oauth2_authorize_url=lambda *a, **k: "",
		get_oauth_keys=lambda *a, **k: None,
		redirect_post_login=lambda *a, **k: None,
	)
	_stub(monkeypatch, "frappe.utils.password", get_decrypted_password=lambda *a, **k: None)
	_stub(monkeypatch, "frappe.utils.frappecloud", on_frappecloud=lambda: False)
	_stub(
		monkeypatch,
		"frappe.apps",
		get_apps=lambda *a, **k: [],
		get_default_path=_get_default_path,
		is_desk_apps=lambda: True,
	)
	_stub(monkeypatch, "frappe.model")
	_stub(monkeypatch, "frappe.model.document", Document=_Stub)
	_stub(monkeypatch, "frappe.auth", LoginManager=_Stub)
	_stub(monkeypatch, "frappe.rate_limiter", rate_limit=lambda **kw: lambda fn: fn)
	_stub(monkeypatch, "frappe.core")
	_stub(monkeypatch, "frappe.core.doctype")
	_stub(monkeypatch, "frappe.core.doctype.navbar_settings")
	_stub(monkeypatch, "frappe.core.doctype.navbar_settings.navbar_settings", get_app_logo=lambda: "logo.png")
	_stub(monkeypatch, "frappe.integrations")
	_stub(monkeypatch, "frappe.integrations.frappe_providers")
	_stub(
		monkeypatch,
		"frappe.integrations.frappe_providers.frappecloud_billing",
		get_site_login_url=lambda: "/login",
	)
	_stub(monkeypatch, "frappe.website")
	_stub(monkeypatch, "frappe.website.utils", get_home_page=_get_home_page)
	_stub(monkeypatch, "frappe.website.doctype")
	_stub(monkeypatch, "frappe.website.doctype.website_settings")
	_stub(
		monkeypatch,
		"frappe.website.doctype.website_settings.website_settings",
		get_website_settings=_get_website_settings,
	)
	_stub(monkeypatch, "frappe.permissions", is_system_user=lambda user=None: STATE["is_system_user"])
	# Dependances tierces de frappe/website/utils.py : jamais utilisees par can_cache().
	_stub(monkeypatch, "yaml", safe_load=lambda *a, **k: {}, dump=lambda *a, **k: "")
	_stub(monkeypatch, "werkzeug")
	_stub(monkeypatch, "werkzeug.wrappers", Response=_Stub)

	return frappe


def _get_default_path():
	STATE["calls"].append("get_default_path")
	return STATE["default_path"]


def _get_home_page():
	STATE["calls"].append("get_home_page")
	return STATE["home_page"]


def _get_website_settings(context=None):
	STATE["calls"].append("get_website_settings")
	return dict(STATE["website_settings_context"])


def _load(monkeypatch, name, relative_path):
	spec = importlib.util.spec_from_file_location(name, REPO_ROOT / relative_path)
	module = importlib.util.module_from_spec(spec)
	monkeypatch.setitem(sys.modules, name, module)
	spec.loader.exec_module(module)
	return module


class Env:
	def __init__(self, frappe, login, utils):
		self.frappe = frappe
		self.login = login
		self.utils = utils


@pytest.fixture(autouse=True)
def _reset_state():
	STATE.update(
		is_system_user=False,
		default_path=None,
		home_page="home",
		website_settings_context={},
		calls=[],
	)
	yield


@pytest.fixture
def env(monkeypatch):
	frappe = _install_stubs(monkeypatch)
	login = _load(monkeypatch, "frappe.www.login", "frappe/www/login.py")
	# Nom distinct de "frappe.website.utils" : ce dernier est stubbe pour login.py,
	# on charge ici le vrai module pour exercer can_cache().
	utils = _load(monkeypatch, "ui_utils_under_test", "frappe/website/utils.py")
	return Env(frappe, login, utils)


def _login_redirect(env, user, user_type):
	"""Joue `login.get_context` et rend la destination de redirection."""
	env.frappe.session.update(user=user, data=_Dict(user_type=user_type))
	with pytest.raises(Redirect):
		env.login.get_context(_Dict())
	return env.frappe.local.flags.redirect_location


def _can_cache(env, user="Guest", **overrides):
	"""Pose l'etat de session/conf puis appelle can_cache() du vrai module."""
	env.frappe.session["user"] = user
	env.frappe.flags.force_website_cache = overrides.get("force", False)
	env.frappe.conf["developer_mode"] = overrides.get("developer_mode", 0)
	env.frappe.conf["disable_website_cache"] = overrides.get("disable_website_cache", 0)
	env.frappe.local["no_cache"] = overrides.get("local_no_cache", False)
	env.frappe.request = overrides.get("request")
	return env.utils.can_cache(overrides.get("no_cache", False))


# --- GATE-DESK-LANDING : atterrissage post-login ---------------------------


def test_system_user_without_redirect_lands_on_desk(env):
	"""get_default_path() (= route /help en prod) est ignore pour un desk user."""
	STATE["default_path"] = "/help"
	STATE["home_page"] = "home"

	location = _login_redirect(env, "marty@mhtraiteur.fr", "System User")

	assert location == "/desk"
	assert "get_default_path" not in STATE["calls"]


def test_website_user_without_redirect_keeps_current_behaviour(env):
	"""Website User : get_default_path() or get_home_page(), inchange."""
	STATE["default_path"] = None
	STATE["home_page"] = "home"

	location = _login_redirect(env, "client@example.com", "Website User")

	assert location == "home"
	assert STATE["calls"] == ["get_default_path", "get_home_page"]


def test_website_user_still_honours_default_path(env):
	STATE["default_path"] = "/boutique"

	location = _login_redirect(env, "client@example.com", "Website User")

	assert location == "/boutique"


def test_explicit_redirect_to_is_honoured_for_system_user(env):
	env.frappe.local.request.args = _Dict({"redirect-to": "/me"})

	location = _login_redirect(env, "marty@mhtraiteur.fr", "System User")

	assert location.endswith("/me")
	assert STATE["calls"] == []


# --- GATE-CACHE-USER-SAFE : le cache de page ne sert que les non-connectes --


def test_can_cache_true_for_guest_when_base_conditions_met(env):
	"""Non-regression : pour un Guest, les conditions de base continuent de cacher."""
	assert _can_cache(env, user="Guest") is True


def test_can_cache_false_for_logged_in_user_whatever_the_page(env):
	"""Aucune page, aucun flag ne doit rouvrir le cache a une session."""
	for user in ("marty@mhtraiteur.fr", "client@example.com"):
		assert _can_cache(env, user=user) is False
		# controle dur : meme force_website_cache ne doit pas rouvrir le cache.
		assert _can_cache(env, user=user, force=True) is False


def test_can_cache_false_for_guest_when_existing_conditions_block(env):
	"""Non-regression des conditions existantes pour un Guest."""
	assert _can_cache(env, user="Guest", developer_mode=1) is False
	assert _can_cache(env, user="Guest", disable_website_cache=1) is False
	assert _can_cache(env, user="Guest", local_no_cache=True) is False
	assert _can_cache(env, user="Guest", no_cache=True) is False
	assert _can_cache(env, user="Guest", request=_Dict(query_string="a=1")) is False


def test_can_cache_guest_without_query_string_is_not_blocked_by_request(env):
	assert _can_cache(env, user="Guest", request=_Dict(query_string="")) is True
