// Run `fn` once the desk has started (Frappe triggers "app_ready" on document after start_app).
// Safe to call before or after that point.

let desk_ready = false;
const waiting = [];

$(document).on("app_ready", () => {
	desk_ready = true;
	waiting.splice(0).forEach((fn) => fn());
});

export function on_desk_ready(fn) {
	if (desk_ready) fn();
	else waiting.push(fn);
}
