// Nextora Theme: desk runtime.
//
// All styling is compiled on the server (nextora_theme_16/theme.py) and arrives in
// frappe.boot.nextora_theme. This file only puts it on the page and handles the few things CSS
// cannot do: the sidebar logo and swapping logos when the user toggles dark mode.

import { NextoraRail } from "./nextora/rail";
import { MenuSearch } from "./nextora/menu_search";

frappe.provide("nextora.theme");

const STYLE_ID = "nextora-theme";
const FONT_ID = "nextora-theme-font";

Object.assign(nextora.theme, {
	current: null,

	/** Apply a compiled theme (from boot, or a preview from the settings form). */
	apply(theme) {
		this.current = theme || null;
		const root = document.documentElement;
		const enabled = !!(theme && theme.enabled);

		set_head_node(STYLE_ID, enabled && theme.css, () => document.createElement("style"), (el) => {
			el.textContent = theme.css;
		});
		set_head_node(
			FONT_ID,
			enabled && theme.font_url,
			() => Object.assign(document.createElement("link"), { rel: "stylesheet" }),
			(el) => {
				if (el.getAttribute("href") !== theme.font_url) el.setAttribute("href", theme.font_url);
			}
		);

		// Structural switches read by the static stylesheet (public/scss).
		set_attr(root, "data-nx-theme", enabled ? "" : null);
		set_attr(root, "data-nx-sidebar-logo", enabled ? sidebar_logo_mode(theme) : null);
		set_attr(root, "data-nx-layout", enabled ? (theme.layout_style || "Studio").toLowerCase() : null);
		set_attr(root, "data-nx-glass", enabled && theme.glass_panels ? "1" : null);
		set_attr(root, "data-nx-rail", enabled && theme.show_app_rail ? "1" : null);

		this.refresh_logos();
		this.rail.toggle(enabled && !!theme.show_app_rail, theme);
		this.menu_search.toggle(enabled && !!theme.show_menu_search);
	},

	/** Re-apply what the server sent at login (e.g. to drop an unsaved preview). */
	reset() {
		this.apply(frappe.boot.nextora_theme);
	},

	is_dark() {
		return document.documentElement.getAttribute("data-theme") === "dark";
	},

	/** The App Logo for the current light/dark mode, or null. */
	get_logo() {
		const t = this.current;
		if (!t || !t.enabled) return null;
		return (this.is_dark() && t.app_logo_dark) || t.app_logo || null;
	},

	uses_sidebar_logo() {
		const t = this.current;
		return sidebar_logo_mode(t) !== "0" && !!this.get_logo();
	},

	/** Point logos we rendered at the right file for the current mode. */
	refresh_logos() {
		const logo = this.get_logo();
		document.querySelectorAll("img[data-nx-logo]").forEach((img) => {
			if (logo && img.getAttribute("src") !== logo) img.setAttribute("src", logo);
		});
	},
});

function set_attr(el, name, value) {
	if (value === null || value === undefined) el.removeAttribute(name);
	else if (el.getAttribute(name) !== value) el.setAttribute(name, value);
}

// "0": workspace icon, "1": logo in the icon square, "wide": logo across the header.
function sidebar_logo_mode(theme) {
	if (!theme || !theme.enabled) return "0";
	if (theme.sidebar_icon === "App Logo (Wide)") return "wide";
	if (theme.sidebar_icon === "App Logo") return "1";
	return "0";
}

function set_head_node(id, wanted, create, update) {
	let el = document.getElementById(id);
	if (!wanted) {
		if (el) el.remove();
		return;
	}
	if (!el) {
		el = create();
		el.id = id;
	}
	update(el);
	// Keep our node last in <head> so it is loaded after Frappe's bundles.
	if (el !== document.head.lastElementChild) document.head.appendChild(el);
}

function logo_img(src) {
	const safe = frappe.utils.escape_html(src);
	return `<img src="${safe}" alt="" data-nx-logo class="nx-sidebar-logo">`;
}

// v16 sidebar header: show the App Logo instead of the workspace icon when chosen in settings.
// Wraps Frappe's own method rather than replacing it, so upstream changes keep working.
function patch_sidebar_header() {
	const proto = frappe.ui.SidebarHeader && frappe.ui.SidebarHeader.prototype;
	if (!proto || proto.__nextora_patched) return;
	proto.__nextora_patched = true;

	const set_header_icon = proto.set_header_icon;
	if (typeof set_header_icon === "function") {
		proto.set_header_icon = function (...args) {
			const result = set_header_icon.apply(this, args);
			if (nextora.theme.uses_sidebar_logo()) {
				this.header_icon = logo_img(nextora.theme.get_logo());
			}
			return result;
		};
	}

	const get_default_icon = proto.get_default_icon;
	if (typeof get_default_icon === "function") {
		proto.get_default_icon = function (...args) {
			return nextora.theme.get_logo() || get_default_icon.apply(this, args);
		};
	}
}

// Swap light/dark logos when the user changes the desk theme.
function watch_color_mode() {
	new MutationObserver(() => nextora.theme.refresh_logos()).observe(document.documentElement, {
		attributes: true,
		attributeFilter: ["data-theme"],
	});
}

nextora.theme.rail = new NextoraRail();
nextora.theme.menu_search = new MenuSearch();

// Runs while the desk is still the splash screen: boot is already on the page, the UI is not.
// The rail and menu search wait for the desk (app_ready) before they touch the page.
nextora.theme.apply(frappe.boot && frappe.boot.nextora_theme);
patch_sidebar_header();
watch_color_mode();
