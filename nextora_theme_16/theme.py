"""Nextora Theme engine.

Every visual option in *Nextora Theme Settings* is turned into CSS here, in one place, and the
same CSS is used by the desk (sent through boot) and by website pages such as /login (sent
through ``update_website_context``).

The theme only ever overrides Frappe's own design tokens (``--primary``, ``--btn-primary``,
``--surface-menu-bar``, ``--border-radius``...) instead of restyling individual components.
Anything Frappe builds on those tokens follows the theme automatically, and when an option is
left on its default nothing is emitted, so the desk looks exactly like stock Frappe.
"""

import re
from urllib.parse import quote

import frappe
from frappe.model.document import Document

DOCTYPE = "Nextora Theme Settings"
CACHE_KEY = "nextora_theme_16:theme"

# Selectors with a fixed, higher specificity than Frappe's ``:root`` / ``[data-theme="dark"]``
# so the theme wins no matter in which order the stylesheets end up in <head>.
LIGHT = ":root:root"
DARK = ':root:root[data-theme="dark"]'
# Desk only (the desk script sets data-nx-theme; website pages never have it), light mode only.
# The login page also uses --bg-color, and it has its own background settings.
DESK_LIGHT = ':root:root[data-nx-theme]:not([data-theme="dark"])'

MAIN_SOFT_GRAY = "#F4F5F7"
MAIN_TINT_FALLBACK = "#64748B"

PRESET_COLORS = {
	"Blue": "#2563EB",
	"Indigo": "#4F46E5",
	"Violet": "#7C3AED",
	"Pink": "#DB2777",
	"Red": "#DC2626",
	"Orange": "#EA580C",
	"Amber": "#D97706",
	"Green": "#16A34A",
	"Teal": "#0D9488",
	"Cyan": "#0891B2",
	"Slate": "#334155",
}

FONT_FALLBACK = (
	'-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
)

# tiny, sm, base, md, lg, xl, 2xl
RADIUS_TOKENS = (
	"--border-radius-tiny",
	"--border-radius-sm",
	"--border-radius",
	"--border-radius-md",
	"--border-radius-lg",
	"--border-radius-xl",
	"--border-radius-2xl",
)
RADIUS_SCALES = {
	"Sharp": (2, 3, 4, 4, 6, 8, 10),
	"Rounded": (6, 10, 10, 12, 14, 18, 22),
	"Extra Rounded": (8, 14, 14, 16, 20, 24, 28),
}

DENSITY = {
	"Compact": {"--input-height": "26px", "--btn-height": "26px", "--list-row-height": "28px"},
	"Comfortable": {"--input-height": "32px", "--btn-height": "32px", "--list-row-height": "36px"},
}

FONT_SCALE = {
	"Small": {
		"--text-xs": "11px",
		"--text-sm": "12px",
		"--text-base": "13px",
		"--text-md": "13px",
		"--text-lg": "15px",
	},
	"Large": {
		"--text-xs": "13px",
		"--text-sm": "14px",
		"--text-base": "15px",
		"--text-md": "15px",
		"--text-lg": "17px",
	},
}

SIDEBAR_DARK_BG = "#111827"

# Studio layout backgrounds: four soft color blobs in the corners over a base color.
# (top-left, top-right, bottom-right, bottom-left, base)
BACKGROUND_PRESETS = {
	"Lavender Mist": ("#E9D5FF", "#FBCFE8", "#A5F3FC", "#C7D2FE", "#F5F3FF"),
	"Ocean Breeze": ("#BFDBFE", "#A5F3FC", "#C7D2FE", "#BAE6FD", "#F0F9FF"),
	"Peach Glow": ("#FED7AA", "#FBCFE8", "#FDE68A", "#FECDD3", "#FFF7ED"),
	"Mint Fresh": ("#BBF7D0", "#A7F3D0", "#BAE6FD", "#D9F99D", "#F0FDF4"),
}
DARK_BACKGROUND_BASE = "#0E0E13"

BUTTON_RADIUS = {"Rounded": "10px", "Pill": "999px"}

# Layout options used when a value is not set. Keep in step with the field defaults in
# nextora_theme_settings.json.
LAYOUT_DEFAULTS = {
	"layout_style": "Studio",
	"background_style": "Brand Glow",
	"glass_panels": 1,
	"button_shape": "Pill",
	"show_app_rail": 1,
	"rail_show_labels": 1,
	"rail_icon_style": "Colorful",
	"show_menu_search": 1,
}

HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
FONT_RE = re.compile(r"^[A-Za-z0-9 ]{2,60}$")
URL_RE = re.compile(r"^[\w\-./:%?=&~+@#]+$")
URL_SAFE_CHARS = "/:%?=&~+@#"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_theme() -> dict:
	"""The compiled theme for this site, cached in redis until the settings change."""
	return frappe.cache.get_value(CACHE_KEY, generator=_load_theme)


def clear_theme_cache():
	frappe.cache.delete_value(CACHE_KEY)


def compile_theme(doc) -> dict:
	"""Turn a settings document (or any dict-like with the same fields) into what the client needs.

	Only public, presentation-level values are returned: this goes to every logged-in user via
	boot and, for logos, to guests on the login page.
	"""
	# Not hasattr(doc, "as_dict"): frappe._dict answers every attribute with None.
	doc = frappe._dict(doc.as_dict() if isinstance(doc, Document) else doc)

	if not frappe.utils.cint(doc.enabled):
		return {"enabled": 0}

	font_family = get_font_family(doc)

	return {
		"enabled": 1,
		"brand_name": (doc.brand_name or "").strip(),
		"app_logo": safe_url(doc.app_logo),
		"app_logo_dark": safe_url(doc.app_logo_dark),
		"login_logo": safe_url(doc.login_logo) or safe_url(doc.app_logo),
		"favicon": safe_url(doc.favicon),
		"splash_image": safe_url(doc.splash_image) or safe_url(doc.app_logo),
		"sidebar_icon": doc.sidebar_icon or "Workspace Icon",
		"layout_style": layout_option(doc, "layout_style"),
		"glass_panels": layout_option(doc, "glass_panels"),
		"show_app_rail": layout_option(doc, "show_app_rail"),
		"rail_icon_style": layout_option(doc, "rail_icon_style"),
		"rail_show_labels": layout_option(doc, "rail_show_labels"),
		"show_menu_search": layout_option(doc, "show_menu_search"),
		"primary_color": get_primary_color(doc),
		"font_family": font_family,
		"font_url": get_font_url(doc, font_family),
		"css": build_css(doc),
		"login_css": build_login_css(doc),
	}


# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------


def boot_session(bootinfo):
	"""``extend_bootinfo`` hook: ship the compiled theme to the desk."""
	theme = get_theme()
	bootinfo.nextora_theme = {k: v for k, v in theme.items() if k != "login_css"}
	bootinfo.nextora_theme["presets"] = PRESET_COLORS


def update_website_context(context):
	"""``update_website_context`` hook: runs for every website page, the desk shell included.

	It runs after the page's own ``get_context``, so the values set here win over Frappe's.
	"""
	theme = get_theme()
	if not theme.get("enabled"):
		return

	out = {}
	if theme.get("favicon"):
		out["favicon"] = theme["favicon"]
	if theme.get("splash_image"):
		out["splash_image"] = theme["splash_image"]
	if theme.get("brand_name"):
		out["app_name"] = theme["brand_name"]

	path = (context.get("path") or "").strip("/")
	if path in ("login", "update-password") and theme.get("login_logo"):
		out["logo"] = theme["login_logo"]

	# head_html is printed in the <head> of every page built on templates/base.html.
	head = []
	if theme.get("font_url"):
		head.append(
			'<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
			f'<link rel="stylesheet" href="{theme["font_url"]}">'
		)
	css = (theme.get("css") or "") + (theme.get("login_css") or "")
	if css:
		head.append(f'<style id="nextora-theme">{escape_style(css)}</style>')

	if head:
		out["head_html"] = (context.get("head_html") or "") + "".join(head)

	return out


# ---------------------------------------------------------------------------
# Resolving settings
# ---------------------------------------------------------------------------


def _load_theme() -> dict:
	if not frappe.db.exists("DocType", DOCTYPE):
		# During install / migrate before the doctype is synced.
		return {"enabled": 0}
	return compile_theme(frappe.get_cached_doc(DOCTYPE))


def get_primary_color(doc) -> str | None:
	preset = doc.get("color_preset") or "Frappe Default"
	if preset == "Frappe Default":
		return None
	if preset in PRESET_COLORS:
		return PRESET_COLORS[preset]
	return safe_color(doc.get("primary_color"))


def get_font_family(doc) -> str | None:
	choice = doc.get("font_family") or "Default"
	if choice == "Default":
		return None
	if choice == "Custom":
		choice = (doc.get("custom_font_family") or "").strip()
	return choice if FONT_RE.match(choice or "") else None


def get_font_url(doc, family: str | None) -> str | None:
	if not family or not frappe.utils.cint(doc.get("load_google_font")):
		return None
	return (
		"https://fonts.googleapis.com/css2?family="
		+ family.replace(" ", "+")
		+ ":wght@300;400;500;600;700&display=swap"
	)


# ---------------------------------------------------------------------------
# CSS builders
# ---------------------------------------------------------------------------


def build_css(doc) -> str:
	"""Desk + website tokens. Empty when every option is on its default."""
	light: dict[str, str] = {}
	dark: dict[str, str] = {}
	rules: list[str] = []

	primary = get_primary_color(doc)
	if primary:
		on_primary = contrast_color(primary)
		light.update(
			{
				"--nx-primary": primary,
				"--nx-on-primary": on_primary,
				"--nx-primary-hover": f"color-mix(in srgb, {primary} 85%, #000)",
				"--nx-primary-subtle": f"color-mix(in srgb, {primary} 10%, #fff)",
				"--primary": primary,
				"--primary-color": primary,
				"--brand-color": primary,
				"--btn-primary": primary,
				"--border-primary": primary,
				"--progress-bar-bg": primary,
				"--date-active-bg": primary,
				"--date-active-text": on_primary,
			}
		)
		dark["--nx-primary-subtle"] = f"color-mix(in srgb, {primary} 22%, #171717)"
		rules += [
			".btn.btn-primary{color:var(--nx-on-primary);--icon-fill-bg:var(--nx-primary)}",
			".btn.btn-primary:hover,.btn.btn-primary:focus{background-color:var(--nx-primary-hover);"
			"color:var(--nx-on-primary)}",
			".btn.btn-primary:active{background-color:var(--nx-primary-hover)!important;"
			"color:var(--nx-on-primary)!important}",
		]

	rules += sidebar_rules(doc, primary, light, dark)
	rules += main_rules(doc, primary)
	rules += form_rules(doc, primary)
	rules += layout_rules(doc, primary)

	scale = RADIUS_SCALES.get(doc.get("border_radius") or "")
	if scale:
		light.update({token: f"{px}px" for token, px in zip(RADIUS_TOKENS, scale, strict=True)})

	light.update(DENSITY.get(doc.get("density") or "", {}))
	light.update(FONT_SCALE.get(doc.get("font_size") or "", {}))

	family = get_font_family(doc)
	if family:
		light["--font-stack"] = f'"{family}", {FONT_FALLBACK}'

	css = block(LIGHT, light) + block(DARK, dark) + "".join(rules)

	custom_css = (doc.get("custom_css") or "").strip()
	if custom_css:
		css += "\n/* Custom CSS */\n" + custom_css

	return css


def sidebar_rules(doc, primary, light, dark) -> list[str]:
	style = doc.get("sidebar_style") or "Default"

	if style == "Tinted":
		tint = primary or "#64748B"
		light.update(
			{
				"--surface-menu-bar": f"color-mix(in srgb, {tint} 6%, #fff)",
				"--nx-sidebar-bg": "var(--surface-menu-bar)",
				"--sidebar-hover-color": f"color-mix(in srgb, {tint} 12%, #fff)",
				"--sidebar-border-color": f"color-mix(in srgb, {tint} 14%, #fff)",
			}
		)
		dark.update(
			{
				"--surface-menu-bar": f"color-mix(in srgb, {tint} 10%, #0f0f0f)",
				"--nx-sidebar-bg": "var(--surface-menu-bar)",
				"--sidebar-hover-color": f"color-mix(in srgb, {tint} 18%, #0f0f0f)",
				"--sidebar-border-color": f"color-mix(in srgb, {tint} 20%, #0f0f0f)",
			}
		)
		return []

	background = {
		"Brand Color": primary,
		"Dark": SIDEBAR_DARK_BG,
		"Custom Color": safe_color(doc.get("sidebar_color")),
	}.get(style)

	if not background:
		return []

	fg = contrast_color(background)
	# A solid sidebar re-points the ink tokens inside .body-sidebar. Popups that open inside the
	# sidebar (header menu, notifications) get the page's own tokens back, saved at :root.
	ink = ("--ink-gray-5", "--ink-gray-6", "--ink-gray-7", "--ink-gray-8", "--ink-gray-9")
	saved = {f"--nx-saved{t[1:]}": f"var({t})" for t in (*ink, "--icon-stroke", "--text-color")}
	light.update(saved)

	scoped = {
		"--surface-menu-bar": background,
		"--nx-sidebar-bg": background,
		"--sidebar-border-color": "transparent",
		"--sidebar-hover-color": f"color-mix(in srgb, {fg} 12%, transparent)",
		"--sidebar-active-color": f"color-mix(in srgb, {fg} 20%, transparent)",
		"--ink-gray-5": f"color-mix(in srgb, {fg} 60%, transparent)",
		"--ink-gray-6": f"color-mix(in srgb, {fg} 75%, transparent)",
		"--ink-gray-7": f"color-mix(in srgb, {fg} 85%, transparent)",
		"--ink-gray-8": fg,
		"--ink-gray-9": fg,
		"--icon-stroke": fg,
		"--text-color": fg,
	}
	restore = {t: f"var(--nx-saved{t[1:]})" for t in (*ink, "--icon-stroke", "--text-color")}
	popups = (
		".body-sidebar .dropdown-menu,.body-sidebar .sidebar-header-menu,"
		".body-sidebar .popover,.body-sidebar .notifications-list"
	)

	return [
		block(".body-sidebar.body-sidebar", scoped),
		".body-sidebar.body-sidebar{background:var(--surface-menu-bar);color:var(--text-color)}",
		".body-sidebar .item-anchor,.body-sidebar .sidebar-item-label,.body-sidebar .header-title"
		"{color:var(--ink-gray-8)}",
		".body-sidebar .active-sidebar{box-shadow:none}",
		f".body-sidebar .divider{{border-color:color-mix(in srgb, {fg} 18%, transparent)}}",
		block(popups, restore),
		f"{popups}{{color:var(--text-color)}}",
	]


def main_rules(doc, primary) -> list[str]:
	"""Colors of the content area: page background, page header and cards/forms."""
	style = doc.get("main_style") or "Default"
	background = {
		"Soft Gray": MAIN_SOFT_GRAY,
		"Tinted": f"color-mix(in srgb, {primary or MAIN_TINT_FALLBACK} 5%, #fff)",
		"Custom Color": safe_color(doc.get("main_bg_color")),
	}.get(style)
	card = safe_color(doc.get("card_bg_color"))
	page_head = safe_color(doc.get("page_head_bg_color"))

	tokens = {}
	if background:
		tokens["--bg-color"] = background
	if card:
		tokens.update({"--fg-color": card, "--card-bg": card})

	rules = [block(DESK_LIGHT, tokens)] if tokens else []
	if page_head:
		rules.append(f"{DESK_LIGHT} .page-head{{background:{page_head}}}")
	return rules


def form_rules(doc, primary) -> list[str]:
	"""Form view: inputs, read-only fields, labels, child tables and the right side panel.

	Colors are light mode, desk only, like the Main Section. The Outlined input style uses
	theme-aware tokens, so it is applied in dark mode as well.
	"""
	desk = ":root:root[data-nx-theme]"
	tokens = {}
	rules = []

	input_bg = safe_color(doc.get("input_bg_color"))
	if input_bg:
		tokens["--control-bg"] = input_bg
	readonly_bg = safe_color(doc.get("readonly_bg_color"))
	if readonly_bg:
		tokens["--disabled-control-bg"] = readonly_bg
	if tokens:
		rules.append(block(DESK_LIGHT, tokens))

	if (doc.get("input_style") or "Default") == "Outlined":
		focus = primary or "var(--gray-500)"
		rules += [
			f"{desk} .form-control,{desk} .like-disabled-input"
			"{border:1px solid var(--border-color);box-shadow:none}",
			f"{desk} .form-control:not([disabled]):not([readonly])"
			f"{{background-color:{input_bg or 'var(--fg-color)'}}}",
			f"{desk} .form-control:focus{{border-color:{focus};"
			f"box-shadow:0 0 0 2px color-mix(in srgb, {focus} 20%, transparent)}}",
		]

	label = safe_color(doc.get("label_color"))
	if label:
		rules.append(f"{DESK_LIGHT} .control-label{{color:{label}}}")

	table_head = safe_color(doc.get("table_header_bg_color"))
	if table_head:
		text = contrast_color(table_head)
		rules.append(
			f"{DESK_LIGHT} .grid-heading-row,{DESK_LIGHT} .grid-heading-row .grid-row"
			f"{{background-color:{table_head};color:{text};--icon-stroke:{text}}}"
		)
		rules.append(
			f"{DESK_LIGHT} .grid-heading-row .static-area,{DESK_LIGHT} .grid-heading-row .grid-static-col"
			f"{{color:{text}}}"
		)

	side_panel = safe_color(doc.get("form_sidebar_bg_color"))
	if side_panel:
		rules.append(f"{DESK_LIGHT} .layout-side-section{{background-color:{side_panel}}}")

	return rules


def layout_rules(doc, primary) -> list[str]:
	"""Studio layout tokens and button shape.

	The Studio structure itself (floating panels, app rail) lives in the static stylesheet,
	switched on by the data-nx-layout attribute the desk script sets. Only values that depend on
	settings are produced here, as --nx-* tokens that stylesheet reads.
	"""
	rules = []

	radius = BUTTON_RADIUS.get(layout_option(doc, "button_shape"))
	if radius:
		rules.append(f":root:root[data-nx-theme] .btn:not(.btn-reset){{border-radius:{radius}}}")

	if layout_option(doc, "layout_style") != "Studio":
		return rules

	colors = background_colors(doc, primary)
	if colors:
		*blobs, base = colors
		rules.append(block(DESK_LIGHT, {"--nx-app-bg": mesh_gradient(blobs, base, 100)}))
		rules.append(
			block(
				':root:root[data-nx-theme][data-theme="dark"]',
				{"--nx-app-bg": mesh_gradient(blobs, DARK_BACKGROUND_BASE, 22)},
			)
		)
	return rules


def layout_option(doc, field):
	"""A layout setting, or its LAYOUT_DEFAULTS value when not set. Checks come back as 0/1.

	An explicit 0 or "Default" is kept: only a missing or empty value takes the default.
	"""
	default = LAYOUT_DEFAULTS[field]
	value = doc.get(field)
	if value is None or value == "":
		return default
	return frappe.utils.cint(value) if isinstance(default, int) else value


def background_colors(doc, primary) -> tuple | None:
	style = layout_option(doc, "background_style")
	if style in BACKGROUND_PRESETS:
		return BACKGROUND_PRESETS[style]
	if style == "Brand Glow":
		p = primary or "#6366F1"
		return (
			f"color-mix(in srgb, {p} 28%, #fff)",
			f"color-mix(in srgb, {p} 14%, #FBCFE8)",
			f"color-mix(in srgb, {p} 18%, #A5F3FC)",
			f"color-mix(in srgb, {p} 22%, #fff)",
			f"color-mix(in srgb, {p} 4%, #fff)",
		)
	if style == "Custom Gradient":
		picked = [c for c in (safe_color(doc.get(f"bg_color_{i}")) for i in (1, 2, 3)) if c]
		if not picked:
			return None
		c1, c2, c3 = (picked * 3)[:3]
		return (c1, c2, c3, c1, f"color-mix(in srgb, {c1} 10%, #fff)")
	return None


def mesh_gradient(blobs, base, strength) -> str:
	"""Soft corner glows. ``strength`` (percent) mixes the colors toward transparent for dark mode."""
	corners = ("0% 0%", "100% 0%", "100% 100%", "0% 100%")

	def tone(color):
		return color if strength >= 100 else f"color-mix(in srgb, {color} {strength}%, transparent)"

	layers = [
		f"radial-gradient(at {at}, {tone(color)} 0, transparent 55%)"
		for at, color in zip(corners, blobs, strict=True)
	]
	return ", ".join([*layers, base])


def build_login_css(doc) -> str:
	"""Styles for the login page only (scoped to body[data-path="login"])."""
	page = 'body[data-path="login"]'
	rules: list[str] = []

	height = frappe.utils.cint(doc.get("login_logo_height"))
	if height:
		rules.append(
			f"{page} .page-card-head .app-logo{{height:{min(height, 160)}px;width:auto;max-width:100%;"
			"object-fit:contain}"
		)

	primary = get_primary_color(doc)
	if primary:
		rules.append(
			f"{page} .btn-login:not(.btn-ldap-login){{background-color:{primary};"
			f"border-color:{primary};color:{contrast_color(primary)}}}"
		)

	background = login_background(doc, primary)
	layout = doc.get("login_layout") or "Default"

	if layout == "Split Screen" and background:
		rules += [
			f"@media (min-width: 992px){{{page}{{padding-left:50%}}"
			f'{page}::before{{content:"";position:fixed;inset:0 50% 0 0;background:{background}}}}}',
			f"@media (max-width: 991.98px){{{page}{{background:{background}}}}}",
		]
	elif background:
		rules.append(f"{page}{{background:{background}}}")

	if layout in ("Card", "Split Screen") or (background and layout != "Split Screen"):
		rules.append(
			f"{page} .page-card{{border:1px solid var(--border-color);box-shadow:var(--shadow-lg)}}"
		)

	return "".join(rules)


def login_background(doc, primary) -> str | None:
	kind = doc.get("login_background") or "None"
	color = safe_color(doc.get("login_bg_color")) or primary

	if kind == "Color" and color:
		return color
	if kind == "Gradient" and color:
		end = safe_color(doc.get("login_bg_color_2")) or f"color-mix(in srgb, {color} 55%, #000)"
		return f"linear-gradient(135deg, {color}, {end})"
	if kind == "Image":
		url = safe_url(doc.get("login_bg_image"))
		if url:
			return f'{color or "var(--bg-color)"} url("{url}") center / cover no-repeat'
	return None


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def block(selector: str, props: dict) -> str:
	if not props:
		return ""
	return selector + "{" + ";".join(f"{k}:{v}" for k, v in props.items()) + "}"


def safe_color(value) -> str | None:
	value = (value or "").strip()
	return value if HEX_RE.match(value) else None


def safe_url(value) -> str | None:
	"""A file URL that is safe inside CSS url("...") and HTML attributes.

	Uploaded files often have spaces or brackets in their names ("Screenshot from ... .png"), so
	those are percent-encoded rather than rejected. Quotes, parentheses and angle brackets end up
	encoded too, which is what keeps the value from breaking out of url("...") or src="...".
	"""
	value = (value or "").strip()
	if not value:
		return None
	value = quote(value, safe=URL_SAFE_CHARS)
	return value if URL_RE.match(value) else None


def escape_style(css: str) -> str:
	"""Keep user CSS from closing the <style> element it is printed in."""
	return css.replace("</", "<\\/")


def contrast_color(hex_color: str) -> str:
	"""Text color for ``hex_color``: white whenever it meets WCAG's 3:1 for UI text, else near-black.

	Brand buttons conventionally carry white text, so white wins whenever it is readable (teal,
	green, amber...) and near-black is used only on light colors (yellow, pastel, white).
	"""
	h = hex_color.lstrip("#")
	if len(h) == 3:
		h = "".join(c * 2 for c in h)
	r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))

	def channel(c):
		return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

	luminance = 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
	return "#ffffff" if 1.05 / (luminance + 0.05) >= 3 else "#111111"
