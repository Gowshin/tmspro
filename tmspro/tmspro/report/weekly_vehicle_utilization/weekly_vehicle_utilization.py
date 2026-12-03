# Copyright (c) 2026, Teampro and contributors
# For license information, please see license.txt

import datetime

import frappe
from frappe.utils import getdate


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"fieldname": "week_range", "label": "Week Range", "fieldtype": "Data", "width": 170},
		{"fieldname": "vehicle_number", "label": "Vehicle Number", "fieldtype": "Link", "options": "Vehicle", "width": 130},
		{"fieldname": "division", "label": "Division", "fieldtype": "Data", "width": 110},
		{"fieldname": "trips", "label": "Trips", "fieldtype": "Int", "width": 80},
		{"fieldname": "km_utilized", "label": "Utilization (km)", "fieldtype": "Float", "width": 130},
		{"fieldname": "fuel_qty", "label": "Fuel (Litres)", "fieldtype": "Float", "width": 110},
		{"fieldname": "revenue", "label": "Revenue", "fieldtype": "Currency", "width": 120},
	]


def week_range(date):
	start = getdate(date) - datetime.timedelta(days=getdate(date).weekday())
	end = start + datetime.timedelta(days=6)
	return start, end, f"{start.strftime('%d %b')} - {end.strftime('%d %b %Y')}"


def get_data(filters):
	conditions = ["t.docstatus != 2", "t.vehicle_number IS NOT NULL", "t.vehicle_number != ''"]
	values = {}
	if filters.get("vehicle_number"):
		conditions.append("t.vehicle_number = %(vehicle_number)s")
		values["vehicle_number"] = filters["vehicle_number"]
	if filters.get("division"):
		conditions.append("v.division = %(division)s")
		values["division"] = filters["division"]
	if filters.get("from_date"):
		conditions.append("t.delivery_date >= %(from_date)s")
		values["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		conditions.append("t.delivery_date <= %(to_date)s")
		values["to_date"] = filters["to_date"]

	trips = frappe.db.sql(
		"""
		SELECT t.name, t.vehicle_number, t.delivery_date, v.division,
			(SELECT IFNULL(SUM(i.amount), 0) FROM `tabTrip Item` i WHERE i.parent = t.name)
				+ IFNULL(t.total_charges, 0) AS revenue,
			(SELECT IFNULL(SUM(f.fuel_quantity), 0) FROM `tabTrip Fuel` f WHERE f.parent = t.name) AS fuel_qty,
			(SELECT MAX(d.odometer) - MIN(d.odometer) FROM `tabTrip Destination` d
				WHERE d.parent = t.name AND d.odometer IS NOT NULL AND d.odometer > 0) AS km
		FROM `tabTrip` t
		LEFT JOIN tabVehicle v ON v.name = t.vehicle_number
		WHERE {conditions}
		""".format(conditions=" AND ".join(conditions)),
		values,
		as_dict=True,
	)

	weeks = {}
	for row in trips:
		if not row.delivery_date:
			continue
		start, end, label = week_range(row.delivery_date)
		key = (start, row.vehicle_number)
		bucket = weeks.setdefault(key, {
			"week_range": label,
			"week_start": start,
			"vehicle_number": row.vehicle_number,
			"division": row.division or "",
			"trips": 0,
			"km_utilized": 0.0,
			"fuel_qty": 0.0,
			"revenue": 0.0,
		})
		bucket["trips"] += 1
		bucket["km_utilized"] += row.km or 0
		bucket["fuel_qty"] += row.fuel_qty or 0
		bucket["revenue"] += row.revenue or 0

	data = sorted(weeks.values(), key=lambda r: (r["week_start"], r["vehicle_number"]))
	for row in data:
		row.pop("week_start", None)
	return data
