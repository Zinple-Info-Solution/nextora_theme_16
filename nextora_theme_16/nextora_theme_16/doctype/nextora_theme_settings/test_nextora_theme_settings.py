# Copyright (c) 2026, akshay and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase

from nextora_theme_16.theme import build_css, build_login_css, compile_theme, contrast_color

# Turns off the Studio layout defaults, so a test sees only the CSS of the options it sets.
PLAIN = {"layout_style": "Classic", "button_shape": "Default"}


class UnitTestNextoraThemeSettings(UnitTestCase):
	def test_plain_settings_emit_nothing(self):
		doc = {**PLAIN, "enabled": 1, "color_preset": "Frappe Default"}
		self.assertEqual(build_css(doc), "")
		self.assertEqual(build_login_css(doc), "")

	def test_unset_layout_uses_studio_defaults(self):
		theme = compile_theme({"enabled": 1, "color_preset": "Blue"})
		self.assertEqual(theme["layout_style"], "Studio")
		self.assertEqual(
			[theme[k] for k in ("glass_panels", "show_app_rail", "rail_show_labels", "show_menu_search")],
			[1, 1, 1, 1],
		)
		self.assertEqual(theme["rail_icon_style"], "Colorful")
		self.assertIn(".btn:not(.btn-reset){border-radius:999px}", theme["css"])
		self.assertIn("color-mix(in srgb, #2563EB 28%, #fff)", theme["css"])  # Brand Glow
		# An explicit "off" is respected.
		theme = compile_theme({"enabled": 1, "show_app_rail": 0, "glass_panels": "0"})
		self.assertEqual((theme["show_app_rail"], theme["glass_panels"]), (0, 0))

	def test_disabled(self):
		self.assertEqual(compile_theme({"enabled": 0, "color_preset": "Blue"}), {"enabled": 0})

	def test_preset_sets_frappe_tokens(self):
		css = build_css({"color_preset": "Blue"})
		self.assertIn("--primary:#2563EB", css)
		self.assertIn("--btn-primary:#2563EB", css)

	def test_custom_color_is_validated(self):
		self.assertEqual(build_css({**PLAIN, "color_preset": "Custom", "primary_color": "red;}body{x:y"}), "")
		self.assertIn("--primary:#123456", build_css({"color_preset": "Custom", "primary_color": "#123456"}))

	def test_solid_sidebar_restores_popup_tokens(self):
		css = build_css({"color_preset": "Blue", "sidebar_style": "Brand Color"})
		self.assertIn(".body-sidebar.body-sidebar{--surface-menu-bar:#2563EB", css)
		self.assertIn("--ink-gray-6:var(--nx-saved-ink-gray-6)", css)

	def test_custom_font_rejects_injection(self):
		theme = compile_theme({"enabled": 1, "font_family": "Custom", "custom_font_family": 'x"}body{'})
		self.assertIsNone(theme["font_family"])
		self.assertIsNone(theme["font_url"])

	def test_contrast(self):
		self.assertEqual(contrast_color("#2563EB"), "#ffffff")
		self.assertEqual(contrast_color("#FDE047"), "#111111")

	def test_main_section_is_desk_light_only(self):
		css = build_css(
			{
				"main_style": "Soft Gray",
				"card_bg_color": "#FAFAFA",
				"page_head_bg_color": "#FFFFFF",
			}
		)
		selector = ':root:root[data-nx-theme]:not([data-theme="dark"])'
		self.assertIn(selector + "{--bg-color:#F4F5F7;--fg-color:#FAFAFA;--card-bg:#FAFAFA}", css)
		self.assertIn(selector + " .page-head{background:#FFFFFF}", css)
		# Never on the shared :root block, which the login page also uses.
		self.assertNotIn(":root:root{--bg-color", css)

	def test_main_custom_color_is_validated(self):
		self.assertEqual(build_css({**PLAIN, "main_style": "Custom Color", "main_bg_color": "white;}x{"}), "")

	def test_file_urls_with_spaces_are_encoded(self):
		theme = compile_theme({"enabled": 1, "app_logo": "/files/Screenshot from 2026-08-08 12-14-40.png"})
		self.assertEqual(theme["app_logo"], "/files/Screenshot%20from%202026-08-08%2012-14-40.png")
		# Quotes and brackets are encoded, so they cannot break out of url("...") or src="...".
		self.assertEqual(compile_theme({"enabled": 1, "app_logo": '/files/a").png'})["app_logo"], "/files/a%22%29.png")

	def test_form_colors(self):
		css = build_css(
			{
				"input_bg_color": "#FFFFFF",
				"label_color": "#334155",
				"table_header_bg_color": "#1E3A8A",
				"form_sidebar_bg_color": "#F8FAFC",
				"input_style": "Outlined",
			}
		)
		desk_light = ':root:root[data-nx-theme]:not([data-theme="dark"])'
		self.assertIn(desk_light + "{--control-bg:#FFFFFF}", css)
		self.assertIn(desk_light + " .control-label{color:#334155}", css)
		self.assertIn("background-color:#1E3A8A;color:#ffffff", css)
		self.assertIn(desk_light + " .layout-side-section{background-color:#F8FAFC}", css)
		self.assertIn(":root:root[data-nx-theme] .form-control:focus", css)

	def test_studio_background(self):
		css = build_css({"layout_style": "Studio", "background_style": "Lavender Mist", "button_shape": "Pill"})
		self.assertIn("--nx-app-bg:radial-gradient(at 0% 0%, #E9D5FF 0, transparent 55%)", css)
		self.assertIn('[data-theme="dark"]{--nx-app-bg:', css)
		self.assertIn(".btn:not(.btn-reset){border-radius:999px}", css)
		# Classic layout never emits a background.
		self.assertNotIn("--nx-app-bg", build_css({"layout_style": "Classic", "background_style": "Lavender Mist"}))

	def test_studio_custom_gradient_needs_a_color(self):
		self.assertNotIn("--nx-app-bg", build_css({"layout_style": "Studio", "background_style": "Custom Gradient"}))
		css = build_css({"layout_style": "Studio", "background_style": "Custom Gradient", "bg_color_1": "#FFE4E6"})
		self.assertIn("#FFE4E6", css)
