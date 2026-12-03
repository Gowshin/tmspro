# Copyright (c) 2026, Teampro and contributors
# For license information, please see license.txt

import frappe


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{"fieldname": "vehicle_number", "label": "Vehicle Number", "fieldtype": "Link", "options": "Vehicle", "width": 130},
		{"fieldname": "trip", "label": "Trip", "fieldtype": "Link", "options": "Trip", "width": 110},
		{"fieldname": "delivery_date", "label": "Delivery Date", "fieldtype": "Date", "width": 100},
		{"fieldname": "customer", "label": "Customer", "fieldtype": "Link", "options": "Customer", "width": 180},
		{"fieldname": "driver", "label": "Driver Name", "fieldtype": "Link", "options": "Employee", "width": 140},
		{"fieldname": "trip_amount", "label": "Total Amount", "fieldtype": "Currency", "width": 120},
		{"fieldname": "fuel_qty", "label": "Fuel (Litres)", "fieldtype": "Float", "width": 100},
		{"fieldname": "fuel_amount", "label": "Fuel Cost", "fieldtype": "Currency", "width": 110},
		{"fieldname": "expenses", "label": "Expenses", "fieldtype": "Currency", "width": 110},
		{"fieldname": "charges_paid", "label": "Charges Paid", "fieldtype": "Currency", "width": 110},
		{"fieldname": "charges_unpaid", "label": "Charges Unpaid", "fieldtype": "Currency", "width": 120},
		{"fieldname": "sales_invoice", "label": "Sales Invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 130},
	]


def get_data(filters):
	conditions = ["t.docstatus != 2"]
	values = {}
	if filters.get("vehicle_number"):
		conditions.append("t.vehicle_number = %(vehicle_number)s")
		values["vehicle_number"] = filters["vehicle_number"]
	if filters.get("customer"):
		conditions.append("t.customer = %(customer)s")
		values["customer"] = filters["customer"]
	if filters.get("from_date"):
		conditions.append("t.delivery_date >= %(from_date)s")
		values["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		conditions.append("t.delivery_date <= %(to_date)s")
		values["to_date"] = filters["to_date"]

	trips = frappe.db.sql(
		"""
		SELECT t.name, t.vehicle_number, t.delivery_date, t.customer, t.driver,
			t.total_fuel, t.total_expenses, t.sales_invoice,
			(SELECT IFNULL(SUM(i.amount), 0) FROM `tabTrip Item` i WHERE i.parent = t.name)
				+ IFNULL(t.total_charges, 0) AS trip_amount,
			(SELECT IFNULL(SUM(f.fuel_quantity), 0) FROM `tabTrip Fuel` f WHERE f.parent = t.name) AS fuel_qty,
			(SELECT IFNULL(SUM(c.amount), 0) FROM `tabTrip Charge` c
				WHERE c.parent = t.name AND c.payment_status = 'Paid') AS charges_paid,
			(SELECT IFNULL(SUM(c.amount), 0) FROM `tabTrip Charge` c
				WHERE c.parent = t.name AND c.payment_status = 'Unpaid') AS charges_unpaid
		FROM `tabTrip` t
		WHERE {conditions}
		ORDER BY t.vehicle_number, t.delivery_date
		""".format(conditions=" AND ".join(conditions)),
		values,
		as_dict=True,
	)

	return [
		{
			"vehicle_number": row.vehicle_number,
			"trip": row.name,
			"delivery_date": row.delivery_date,
			"customer": row.customer,
			"driver": row.driver,
			"trip_amount": row.trip_amount,
			"fuel_qty": row.fuel_qty,
			"fuel_amount": row.total_fuel,
			"expenses": row.total_expenses,
			"charges_paid": row.charges_paid,
			"charges_unpaid": row.charges_unpaid,
			"sales_invoice": row.sales_invoice,
		}
		for row in trips
	]
