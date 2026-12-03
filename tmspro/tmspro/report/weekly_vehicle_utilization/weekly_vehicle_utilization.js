// Copyright (c) 2026, Teampro and contributors
// For license information, please see license.txt

frappe.query_reports["Weekly Vehicle Utilization"] = {
	filters: [
		{
			fieldname: "vehicle_number",
			label: __("Vehicle Number"),
			fieldtype: "Link",
			options: "Vehicle",
		},
		{
			fieldname: "division",
			label: __("Division"),
			fieldtype: "Data",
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
