frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1) return;

		frm.add_custom_button(__("Trip"), () => {
			frappe.call({
				method: "tmspro.tmspro.doctype.trip.trip.get_single_trip",
				args: { sales_order: frm.doc.name },
				freeze: true,
				callback: (r) => {
					if (r.message) {
						frappe.msgprint(__("Trip {0} created", [r.message]));
						frappe.set_route("Form", "Trip", r.message);
					}
				},
			});
		}, __("Create"));

		frm.add_custom_button(__("Multi Trip"), () => {
			frappe.call({
				method: "tmspro.tmspro.doctype.trip.trip.create_multi",
				args: { sales_order: frm.doc.name },
				freeze: true,
				callback: (r) => {
					if (r.message) {
						frappe.msgprint(__("{0} trip(s) created: {1}", [r.message.length, r.message.join(", ")]));
						frappe.set_route("List", "Trip", { sales_order: frm.doc.name });
					}
				},
			});
		}, __("Create"));
	},
});
