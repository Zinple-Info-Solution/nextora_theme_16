// App rail: a narrow column of app icons at the far left of the desk.
//
// It is built from frappe.boot.desktop_icons, the same list the v16 Desktop shows, so it respects
// each user's permissions and hidden icons, and it opens apps the way the awesome bar does.

import { on_desk_ready } from "./ready";

// Tile colors for the "Colorful" style, picked by position so each app keeps its color.
const PALETTE = [
	"#2563EB",
	"#16A34A",
	"#EA580C",
	"#DB2777",
	"#7C3AED",
	"#0891B2",
	"#D97706",
	"#DC2626",
	"#0D9488",
	"#4F46E5",
];

export class NextoraRail {
	constructor() {
		this.enabled = false;
		this.ready = false;
		this.$rail = null;

		on_desk_ready(() => {
			this.ready = true;
			this.sync();
			// The sidebar switches workspace after the route changes; read it once it has.
			frappe.router.on("change", () => setTimeout(() => this.set_active(), 150));
		});
	}

	toggle(enabled, theme) {
		this.enabled = enabled;
		this.theme = theme || {};
		if (this.ready) this.sync();
	}

	sync() {
		if (this.$rail) {
			this.$rail.remove();
			this.$rail = null;
		}
		if (!this.enabled) return;
		this.render();
		this.set_active();
	}

	get_items() {
		const all = (frappe.boot.desktop_icons || []).filter((icon) => !icon.hidden);
		return all
			.filter((icon) => !icon.parent_icon)
			.map((icon) => {
				const children = all.filter((c) => c.parent_icon === icon.label);
				return {
					icon,
					// A folder (e.g. Accounting) opens its first app and is active for all of them.
					labels: [icon.label, ...children.map((c) => c.label)],
					route: this.get_route(icon.icon_type === "Folder" ? children[0] : icon),
				};
			})
			.filter((item) => item.route);
	}

	get_route(icon) {
		if (!icon) return null;
		try {
			const route = frappe.utils.get_route_for_icon(icon);
			if (route) return route;
		} catch (e) {
			// get_route_for_icon reads sidebar state that may not exist yet; fall back below.
		}
		if (icon.link_type === "External") return icon.link || null;
		const target = icon.link_to || icon.label;
		return target ? `/desk/${frappe.router.slug(target)}` : null;
	}

	render() {
		const style = this.theme.rail_icon_style || "Colorful";
		const logo = nextora.theme.get_logo();

		this.$rail = $(`
			<nav class="nx-rail" aria-label="${__("Apps")}">
				<a class="nx-rail-brand" href="/desk" title="${__("Home")}"></a>
				<div class="nx-rail-items"></div>
			</nav>
		`);

		const $brand = this.$rail.find(".nx-rail-brand");
		if (logo) {
			$brand.append($(`<img alt="" data-nx-logo>`).attr("src", logo));
		} else {
			$brand.append(frappe.utils.icon("home", "md"));
		}
		$brand.on("click", (e) => {
			e.preventDefault();
			frappe.set_route("/desk");
		});

		const $items = this.$rail.find(".nx-rail-items");
		this.items = this.get_items();
		this.items.forEach((item, index) => {
			$items.append(this.make_item(item, index, style));
		});

		this.$rail.toggleClass("nx-rail-no-labels", !this.theme.rail_show_labels);
		this.$rail.prependTo("body");
	}

	make_item(item, index, style) {
		const { icon } = item;
		const label = __(icon.label);
		const color =
			style === "Brand"
				? "var(--nx-primary, var(--primary))"
				: style === "Monochrome"
				? "var(--ink-gray-7)"
				: PALETTE[index % PALETTE.length];

		const $item = $(`
			<a class="nx-rail-item" href="#">
				<span class="nx-rail-tile"></span>
				<span class="nx-rail-label"></span>
			</a>
		`);
		$item.attr({ title: label, "data-label": icon.label, href: item.route });
		$item.find(".nx-rail-label").text(label);
		$item.css("--nx-rail-color", color);
		$item.find(".nx-rail-tile").append(this.icon_html(icon));

		$item.on("click", (e) => {
			if (e.metaKey || e.ctrlKey || e.shiftKey) return; // let the browser open a new tab
			e.preventDefault();
			this.open(item);
		});
		return $item;
	}

	icon_html(icon) {
		// Prefer the app's own desktop artwork, then a named icon, then the first letter.
		const image =
			(icon.icon_type !== "Folder" &&
				frappe.utils.get_desktop_icon(icon.label, frappe.boot.desktop_icon_style || "Subtle")) ||
			icon.logo_url ||
			icon.icon_image;
		if (image) {
			return $(`<img alt="">`).attr("src", image);
		}
		if (icon.icon) {
			return $(frappe.utils.icon(icon.icon, "md"));
		}
		return $(`<span class="nx-rail-letter"></span>`).text((icon.label || "?").charAt(0));
	}

	open(item) {
		const route = item.route;
		if (/^https?:\/\//.test(route)) {
			window.open(route, "_blank", "noopener");
			return;
		}
		// Same as the awesome bar: tell the sidebar which workspace to show.
		frappe.route_options = { sidebar: item.icon.label };
		frappe.set_route(route);
	}

	set_active() {
		if (!this.$rail || !this.items) return;
		const sidebar = frappe.app && frappe.app.sidebar;
		const current = (sidebar && sidebar.sidebar_title) || "";
		const route = frappe.get_route() || [];
		const on_desktop = !route.length || ["desktop", "desk"].includes(String(route[0]).toLowerCase());

		this.$rail.find(".nx-rail-item").removeClass("active");
		this.$rail.find(".nx-rail-brand").toggleClass("active", on_desktop);
		if (!current || on_desktop) return;

		const match = this.items.find((item) => item.labels.includes(current));
		if (match) {
			this.$rail
				.find(".nx-rail-item")
				.filter((_, el) => el.dataset.label === match.icon.label)
				.addClass("active");
		}
	}
}
