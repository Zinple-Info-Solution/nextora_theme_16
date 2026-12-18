# Copyright (c) 2026, akshay and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document

from nextora_theme_16.theme import (
	FONT_RE,
	HEX_RE,
	PRESET_COLORS,
	clear_theme_cache,
	compile_theme,
	contrast_color,
)

# Images that guests must be able to load (login page, favicon, loading screen).
PUBLIC_IMAGE_FIELDS = ("app_logo", "app_logo_dark", "login_logo", "favicon", "splash_image", "login_bg_image")
COLOR_FIELDS = (
	"primary_color",
	"sidebar_color",
	"main_bg_color",
	"page_head_bg_color",
	"card_bg_color",
	"input_bg_color",
	"readonly_bg_color",
	"label_color",
	"table_header_bg_color",
	"form_sidebar_bg_color",
	"bg_color_1",
	"bg_color_2",
	"bg_color_3",
	"login_bg_color",
	"login_bg_color_2",
)
# Content-area colors: page text stays dark, so these must be light.
LIGHT_ONLY_COLOR_FIELDS = (
	"main_bg_color",
	"page_head_bg_color",
	"card_bg_color",
	"input_bg_color",
	"readonly_bg_color",
	"form_sidebar_bg_color",
)


class NextoraThemeSettings(Document):
	def validate(self):
		self.sync_preset_color()
		self.validate_colors()
		self.warn_dark_main_colors()
		self.validate_images()
		self.validate_font()

	def on_update(self):
		self.update_navbar_logo()
		clear_theme_cache()
		# Boot info and rendered website pages are cached; both carry the theme.
		frappe.clear_cache()

	def sync_preset_color(self):
		if self.color_preset in PRESET_COLORS:
			self.primary_color = PRESET_COLORS[self.color_preset]

	def validate_colors(self):
		for fieldname in COLOR_FIELDS:
			value = (self.get(fieldname) or "").strip()
			if value and not HEX_RE.match(value):
				frappe.throw(
					_("{0} must be a hex color such as #2563EB.").format(
						frappe.bold(_(self.meta.get_label(fieldname)))
					)
				)
			self.set(fieldname, value)

	def warn_dark_main_colors(self):
		dark = [
			_(self.meta.get_label(fieldname))
			for fieldname in LIGHT_ONLY_COLOR_FIELDS
			if self.get(fieldname) and contrast_color(self.get(fieldname)) == "#ffffff"
		]
		if dark:
			frappe.msgprint(
				_("{0}: page text is dark, so it may be hard to read on this color. Pick a lighter shade.").format(
					", ".join(frappe.bold(label) for label in dark)
				),
				title=_("Dark Background Color"),
				indicator="orange",
			)

	def validate_images(self):
		for fieldname in PUBLIC_IMAGE_FIELDS:
			url = self.get(fieldname) or ""
			if url.startswith("/private/"):
				frappe.throw(
					_(
						"{0} is a private file, so the login page and loading screen cannot show it. "
						"Upload it again with Private unchecked."
					).format(frappe.bold(_(self.meta.get_label(fieldname))))
				)

	def validate_font(self):
		if self.font_family == "Custom":
			self.custom_font_family = (self.custom_font_family or "").strip()
			if not FONT_RE.match(self.custom_font_family):
				frappe.throw(_("Custom Font Family may only contain letters, digits and spaces."))

	def update_navbar_logo(self):
		"""Mirror the App Logo into Navbar Settings without clobbering a logo set there by hand."""
		before = self.get_doc_before_save()
		previous = before.app_logo if before else None
		navbar_logo = frappe.db.get_single_value("Navbar Settings", "app_logo")

		if self.sync_navbar_logo and self.app_logo:
			if navbar_logo != self.app_logo:
				frappe.db.set_single_value("Navbar Settings", "app_logo", self.app_logo)
		elif navbar_logo and navbar_logo == previous:
			# We set it earlier and the logo was removed (or syncing switched off): undo our change.
			frappe.db.set_single_value("Navbar Settings", "app_logo", None)


@frappe.whitelist()
def get_preview(doc: str | dict) -> dict:
	"""Compile unsaved settings so the form can preview them on the live desk before saving."""
	frappe.only_for("System Manager")
	if isinstance(doc, str):
		doc = json.loads(doc)
	doc = frappe._dict(doc)
	if doc.get("color_preset") in PRESET_COLORS:
		doc.primary_color = PRESET_COLORS[doc.color_preset]
	return compile_theme(doc)
