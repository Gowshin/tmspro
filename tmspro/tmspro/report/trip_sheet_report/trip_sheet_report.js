// Copyright (c) 2026, Teampro and contributors
// For license information, please see license.txt

frappe.query_reports["Trip Sheet Report"] = {
	filters: [
		{
			fieldname: "vehicle_number",
			label: __("Vehicle Number"),
			fieldtype: "Link",
			options: "Vehicle",
		},
		{
			fieldname: "customer",
			label: __("Customer"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
		},
	],
};
