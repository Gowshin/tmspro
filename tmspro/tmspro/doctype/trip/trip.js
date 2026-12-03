frappe.ui.form.on("Trip Fuel", {
	fuel_quantity(frm, cdt, cdn) {
		calculate_fuel_amount(frm, cdt, cdn);
	},
	fuel_rate(frm, cdt, cdn) {
		calculate_fuel_amount(frm, cdt, cdn);
	},
});

function calculate_fuel_amount(frm, cdt, cdn) {
	const row = frappe.get_doc(cdt, cdn);
	frappe.model.set_value(cdt, cdn, "amount", (row.fuel_quantity || 0) * (row.fuel_rate || 0));
}

frappe.ui.form.on("Trip", {
	refresh(frm) {
		add_geo_buttons(frm);
		if (frm.doc.docstatus === 2) return;

		if (frm.doc.docstatus === 1 && !frm.doc.sales_invoice) {
			frm.add_custom_button(__("Sales Invoice"), () => {
				frappe.call({
					method: "tmspro.tmspro.doctype.trip.trip.get_si_doc",
					args: { trip: frm.doc.name },
					freeze: true,
					callback: (r) => {
						if (r.message) {
							frappe.msgprint(__("Sales Invoice {0} created", [r.message]));
							frappe.set_route("Form", "Sales Invoice", r.message);
						}
					},
				});
			}, __("Create"));
		}

		const rows = frm.doc.destinations || [];
		const startable = rows.filter((r) => !r.to_time);
		const active = rows.filter((r) => r.from_time && !r.to_time);

		if (startable.length) {
			frm.add_custom_button(__("Start/Resume Timer"), () => open_timer_dialog(frm, startable, "start"));
		}
		if (active.length) {
			frm.add_custom_button(__("Complete Timer"), () => open_timer_dialog(frm, active, "complete"))
				.addClass("btn-primary");
		}
	},
});

function add_geo_buttons(frm) {
	[
		["from_location", "from"],
		["to_location", "to"],
	].forEach(([fieldname, prefix]) => {
		const field = frm.fields_dict[fieldname];
		if (!field || field.$wrapper.find(".geo-pin-btn").length) return;
		const $btn = $(
			`<button type="button" class="btn btn-xs btn-default geo-pin-btn" title="${__("Pick on map")}">
				${frappe.utils.icon("map-pin", "sm")}
			</button>`
		);
		field.$wrapper.find(".control-input").css("position", "relative").append($btn);
		$btn.css({
			position: "absolute",
			right: "4px",
			top: "50%",
			transform: "translateY(-50%)",
			"z-index": 2,
		});
		$btn.on("click", (e) => {
			e.preventDefault();
			open_map_picker(frm, prefix);
		});
	});
}

function open_map_picker(frm, prefix) {
	const lat_field = `${prefix}_latitude`;
	const lng_field = `${prefix}_longitude`;
	const has_fix = flt(frm.doc[lat_field]) && flt(frm.doc[lng_field]);
	const start_lat = flt(frm.doc[lat_field]) || 13.0827;
	const start_lng = flt(frm.doc[lng_field]) || 80.2707;

	const dialog = new frappe.ui.Dialog({
		title: __("Pinpoint Location"),
		fields: [{ fieldname: "map_html", fieldtype: "HTML" }],
		primary_action_label: __("Set Coordinates"),
		primary_action() {
			const ll = dialog._marker.getLatLng();
			frm.set_value(lat_field, Number(ll.lat.toFixed(6)));
			frm.set_value(lng_field, Number(ll.lng.toFixed(6)));
			dialog.hide();
		},
	});
	dialog.show();

	frappe.require(["leaflet.bundle.js", "leaflet.bundle.css"], () => {
		const $area = dialog.fields_dict.map_html.$wrapper;
		$area.css({ height: "400px" });
		const map = L.map($area[0]).setView([start_lat, start_lng], has_fix ? 15 : 11);
		L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
			attribution: "&copy; OpenStreetMap contributors",
			maxZoom: 19,
		}).addTo(map);
		dialog._marker = L.marker([start_lat, start_lng], { draggable: true }).addTo(map);
		map.on("click", (e) => dialog._marker.setLatLng(e.latlng));
		setTimeout(() => map.invalidateSize(), 200);
	});
}

function row_label(row) {
	return `${row.idx}. ${row.point_type} — ${row.location}`;
}

function open_timer_dialog(frm, rows, action) {
	const method =
		action === "start"
			? "tmspro.tmspro.doctype.trip.trip.start_timer"
			: "tmspro.tmspro.doctype.trip.trip.complete_timer";

	const dialog = new frappe.ui.Dialog({
		title: action === "start" ? __("Start Timer") : __("Complete Timer"),
		fields: [
			{
				fieldname: "destination",
				fieldtype: "Select",
				label: __("Destination"),
				options: rows.map((r) => ({ value: r.name, label: row_label(r) })),
				default: rows[0].name,
				reqd: 1,
			},
			{
				fieldname: "odometer",
				fieldtype: "Float",
				label: __("Odometer"),
			},
		],
		primary_action_label: action === "start" ? __("Start") : __("Complete"),
		primary_action(values) {
			frappe.call({
				method,
				args: {
					trip: frm.doc.name,
					destination: values.destination,
					odometer: values.odometer,
				},
				freeze: true,
				callback() {
					dialog.hide();
					frm.reload_doc();
				},
			});
		},
	});
	dialog.show();
}
