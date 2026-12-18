// Menu search: a filter box at the top of the v16 sidebar.
//
// It only hides and shows Frappe's own sidebar items (.sidebar-item-container); nothing is
// re-rendered, so links, permissions and sidebar editing keep working as before.

import { on_desk_ready } from "./ready";

const HIDDEN = "nx-search-hidden";

export class MenuSearch {
	constructor() {
		this.enabled = false;
		this.ready = false;
		this.query = "";

		on_desk_ready(() => {
			this.ready = true;
			this.sync();
			// The sidebar rebuilds its items when the workspace changes: start over with an empty box.
			frappe.router.on("change", () => setTimeout(() => this.ensure(), 150));
		});
	}

	toggle(enabled) {
		this.enabled = enabled;
		if (this.ready) this.sync();
	}

	sync() {
		if (!this.enabled) {
			this.remove();
			return;
		}
		this.ensure();
	}

	remove() {
		this.query = "";
		this.apply_filter();
		$(".nx-menu-search").remove();
		if (this.observer) this.observer.disconnect();
		this.observer = null;
	}

	ensure() {
		if (!this.enabled) return;
		const $top = $(".body-sidebar .body-sidebar-top").first();
		if (!$top.length) return;

		if (!$top.find(".nx-menu-search").length) {
			this.make($top);
		}
		this.watch($top.find(".sidebar-items").get(0));
	}

	make($top) {
		const $box = $(`
			<label class="nx-menu-search">
				<span class="nx-menu-search-icon">${frappe.utils.icon("search", "sm")}</span>
				<input type="search" autocomplete="off" spellcheck="false">
				<kbd class="nx-menu-search-clear hidden" title="${__("Clear")}">Esc</kbd>
			</label>
		`);
		const $input = $box.find("input").attr({
			placeholder: __("Search menu..."),
			"aria-label": __("Search menu"),
		});

		$input.on("input", () => {
			this.query = $input.val().trim().toLowerCase();
			$box.find(".nx-menu-search-clear").toggleClass("hidden", !this.query);
			this.apply_filter();
		});
		$input.on("keydown", (e) => {
			if (e.key === "Escape") {
				$input.val("").trigger("input");
			} else if (e.key === "Enter") {
				// Open the first visible match.
				const first = $(".body-sidebar .sidebar-items .item-anchor[href]")
					.filter((_, el) => !$(el).closest(`.${HIDDEN}`).length && !$(el).hasClass("section-break"))
					.get(0);
				if (first) first.click();
			}
		});
		$box.find(".nx-menu-search-clear").on("click", (e) => {
			e.preventDefault();
			$input.val("").trigger("input").trigger("focus");
		});

		$top.prepend($box);
	}

	// Re-apply the filter when Frappe re-renders the items (e.g. after switching workspace).
	watch(list) {
		if (!list || this.watched === list) return;
		if (this.observer) this.observer.disconnect();
		this.watched = list;
		this.query = "";
		$(".nx-menu-search input").val("");
		$(".nx-menu-search-clear").addClass("hidden");
		this.observer = new MutationObserver(() => {
			if (this.query) this.apply_filter();
		});
		this.observer.observe(list, { childList: true });
	}

	apply_filter() {
		const $sidebar = $(".body-sidebar");
		const $items = $sidebar.find(".sidebar-items .sidebar-item-container");
		$items.removeClass(HIDDEN);
		$sidebar.toggleClass("nx-menu-searching", !!this.query);
		if (!this.query) return;

		const matches = (el) => own_label(el).includes(this.query);

		// Walk bottom-up: an item stays visible if it matches, or if any item nested in it does.
		$items.get().reverse().forEach((el) => {
			const nested_match = $(el)
				.find(".nested-container .sidebar-item-container")
				.toArray()
				.some((child) => !child.classList.contains(HIDDEN));
			if (!matches(el) && !nested_match) {
				el.classList.add(HIDDEN);
			}
		});

		// A matching section ("Invoicing") shows everything in it.
		$items.filter((_, el) => matches(el)).find(".sidebar-item-container").removeClass(HIDDEN);
	}
}

function own_label(el) {
	return ($(el).children(".standard-sidebar-item").find(".sidebar-item-label").first().text() || "")
		.trim()
		.toLowerCase();
}
