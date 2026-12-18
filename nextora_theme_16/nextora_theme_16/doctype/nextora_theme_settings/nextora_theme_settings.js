// Copyright (c) 2026, akshay and contributors
// For license information, please see license.txt

const DOCTYPE = "Nextora Theme Settings";

// Changing any of these previews the theme on the live desk before saving.
const PREVIEW_FIELDS = [
	"enabled",
	"app_logo",
	"app_logo_dark",
	"sidebar_icon",
	"color_preset",
	"primary_color",
	"sidebar_style",
	"sidebar_color",
	"main_style",
	"main_bg_color",
	"page_head_bg_color",
	"card_bg_color",
	"input_style",
	"input_bg_color",
	"readonly_bg_color",
	"label_color",
	"table_header_bg_color",
	"form_sidebar_bg_color",
	"layout_style",
	"background_style",
	"bg_color_1",
	"bg_color_2",
	"bg_color_3",
	"glass_panels",
	"button_shape",
	"show_app_rail",
	"rail_show_labels",
	"rail_icon_style",
	"show_menu_search",
	"border_radius",
	"density",
	"font_family",
	"custom_font_family",
	"load_google_font",
	"font_size",
	"custom_css",
];

let leave_listener_bound = false;

function preset_color(name) {
	const presets = (frappe.boot.nextora_theme && frappe.boot.nextora_theme.presets) || {};
	return presets[name] || null;
}

function same_color(a, b) {
	return (a || "").toLowerCase() === (b || "").toLowerCase();
}

const preview = frappe.utils.debounce((frm) => {
	frappe
		.xcall(
			"nextora_theme_16.nextora_theme_16.doctype.nextora_theme_settings.nextora_theme_settings.get_preview",
			{ doc: frm.doc }
		)
		.then((theme) => {
			nextora.theme.apply(theme);
			frm.dashboard.set_headline(
				__("Previewing unsaved changes. Save to apply them for everyone."),
				"blue"
			);
		});
}, 400);

function bind_leave_listener() {
	if (leave_listener_bound) return;
	leave_listener_bound = true;
	// Drop an unsaved preview when the user navigates away from the settings form.
	frappe.router.on("change", () => {
		const [view, doctype] = frappe.get_route();
		if (view !== "Form" || doctype !== DOCTYPE) nextora.theme.reset();
	});
}

function reset_to_defaults(frm) {
	frappe.confirm(
		__("Reset every theme option to its default? Logos are kept. Nothing is saved until you click Save."),
		() => {
			const keep = new Set(["app_logo", "app_logo_dark", "login_logo", "favicon", "splash_image"]);
			const values = {};
			frm.meta.fields.forEach((df) => {
				if (keep.has(df.fieldname) || frappe.model.no_value_type.includes(df.fieldtype)) return;
				values[df.fieldname] = df.default ?? null;
			});
			frm.set_value(values);
		}
	);
}

const handlers = {
	refresh(frm) {
		bind_leave_listener();
		frm.add_custom_button(__("Reset to Defaults"), () => reset_to_defaults(frm));
		frm.set_intro(
			__(
				"Changes preview right here as you edit. Other users see them after they reload the page."
			)
		);
	},

	color_preset(frm) {
		const color = preset_color(frm.doc.color_preset);
		if (color && !same_color(frm.doc.primary_color, color)) {
			frm.set_value("primary_color", color);
		}
		preview(frm);
	},

	primary_color(frm) {
		// Picking a color by hand means the preset no longer describes it.
		const color = preset_color(frm.doc.color_preset);
		if (color && frm.doc.primary_color && !same_color(frm.doc.primary_color, color)) {
			frm.set_value("color_preset", "Custom");
		}
		preview(frm);
	},

	after_save(frm) {
		frm.dashboard.clear_headline();
		// Boot is refreshed on the next reload; apply the saved theme to this tab right away.
		frappe
			.xcall(
				"nextora_theme_16.nextora_theme_16.doctype.nextora_theme_settings.nextora_theme_settings.get_preview",
				{ doc: frm.doc }
			)
			.then((theme) => {
				frappe.boot.nextora_theme = Object.assign({}, frappe.boot.nextora_theme, theme);
				nextora.theme.reset();
				frappe.show_alert({ message: __("Theme saved"), indicator: "green" });
			});
	},
};

PREVIEW_FIELDS.forEach((fieldname) => {
	if (!handlers[fieldname]) handlers[fieldname] = (frm) => preview(frm);
});

frappe.ui.form.on(DOCTYPE, handlers);
