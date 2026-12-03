# Copyright (c) 2026, Teampro and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class Trip(Document):
	def validate(self):
		self.calculate_amounts()

	def calculate_amounts(self):
		for row in self.items:
			row.amount = (row.qty or 0) * (row.rate or 0)
		for row in self.fuel:
			row.amount = (row.fuel_quantity or 0) * (row.fuel_rate or 0)
		self.total_charges = sum(row.amount or 0 for row in self.charges)
		self.total_fuel = sum(row.amount or 0 for row in self.fuel)
		self.total_expenses = sum(row.amount or 0 for row in self.expenses)

	def get_destination_row(self, row_name):
		for row in self.destinations:
			if row.name == row_name:
				return row
		frappe.throw(_("Destination row {0} not found in Trip {1}").format(row_name, self.name))

	def start_timer(self, row_name, odometer=None):
		"""Record From Time on a destination row. Resuming is a no-op if already started."""
		row = self.get_destination_row(row_name)
		if row.to_time:
			frappe.throw(_("Point {0} is already completed").format(row.idx))
		if not row.from_time:
			row.from_time = frappe.utils.now_datetime()
		if odometer:
			row.odometer = frappe.utils.flt(odometer)

	def complete_timer(self, row_name, odometer=None):
		"""Record To Time on a destination row started earlier."""
		row = self.get_destination_row(row_name)
		if not row.from_time:
			frappe.throw(_("Point {0} has not been started yet").format(row.idx))
		if row.to_time:
			frappe.throw(_("Point {0} is already completed").format(row.idx))
		row.to_time = frappe.utils.now_datetime()
		if odometer:
			row.odometer = frappe.utils.flt(odometer)

	def has_active_timer(self):
		return any(row.from_time and not row.to_time for row in self.destinations)


@frappe.whitelist()
def start_timer(trip, destination, odometer=None):
	doc = frappe.get_doc("Trip", trip)
	if doc.docstatus == 2:
		frappe.throw(_("Cannot start a timer on a cancelled Trip"))
	doc.start_timer(destination, odometer)
	doc.save()
	return doc.name


@frappe.whitelist()
def complete_timer(trip, destination, odometer=None):
	doc = frappe.get_doc("Trip", trip)
	if doc.docstatus == 2:
		frappe.throw(_("Cannot complete a timer on a cancelled Trip"))
	doc.complete_timer(destination, odometer)
	doc.save()
	return doc.name


def get_route(so):
	"""First Pickup is the trip origin, last Drop the destination."""
	pickups, drops = [], []
	for row in so.get("destinations") or []:
		if row.point_type == "Pickup":
			pickups.append(row.location)
		elif row.point_type == "Drop":
			drops.append(row.location)
	return (pickups[0] if pickups else ""), (drops[-1] if drops else "")


def count_trips(sales_order):
	return frappe.db.count("Trip", {"sales_order": sales_order, "docstatus": ["!=", 2]})


def make_trip(so):
	trip = frappe.new_doc("Trip")
	trip.sales_order = so.name
	trip.customer = so.customer
	trip.company = so.company
	trip.billing_type = so.get("billing_type")
	trip.rate_per_trip = so.get("rate_per_trip")
	trip.from_location, trip.to_location = get_route(so)
	for dest in so.get("destinations") or []:
		trip.append("destinations", {
			"point_type": dest.point_type,
			"location": dest.location,
			"latitude": dest.get("latitude"),
			"longitude": dest.get("longitude"),
			"contact_person": dest.get("contact_person"),
			"contact_number": dest.get("contact_number"),
		})
	for item in so.items:
		trip.append("items", {
			"item": item.item_code,
			"qty": item.qty,
			"rate": item.rate,
			"amount": item.amount,
			"uom": item.get("uom"),
			"warehouse": item.get("warehouse"),
			"sales_order_item": item.name,
		})
	trip.insert()
	return trip


def check_trip_limit(so, additional=1):
	total_trips = frappe.utils.cint(so.get("total_trips"))
	if total_trips and count_trips(so.name) + additional > total_trips:
		frappe.throw(
			_("Cannot create more than {0} trips for Sales Order {1}").format(total_trips, so.name)
		)


@frappe.whitelist()
def get_single_trip(sales_order):
	"""Create one Trip from a submitted Sales Order."""
	so = frappe.get_doc("Sales Order", sales_order)
	if so.docstatus != 1:
		frappe.throw(_("Sales Order {0} must be submitted before creating trips").format(sales_order))
	check_trip_limit(so)
	trip = make_trip(so)
	return trip.name


CHARGE_ITEM = "Transport Charges"


@frappe.whitelist()
def get_si_doc(trip):
	"""Create a draft Sales Invoice for a submitted Trip.

	Trip items are copied with their uom/warehouse. Trip charges are billed
	as additional lines against the Transport Charges service item.
	"""
	doc = frappe.get_doc("Trip", trip)
	if doc.docstatus != 1:
		frappe.throw(_("Trip {0} must be submitted before creating a Sales Invoice").format(trip))
	if doc.sales_invoice:
		frappe.throw(_("Sales Invoice {0} already exists for Trip {1}").format(doc.sales_invoice, trip))
	if not doc.items and not doc.charges:
		frappe.throw(
			_("Trip {0} has no items or charges to bill. Add rows to the Items or Charges tables before creating a Sales Invoice.").format(trip)
		)

	si = frappe.new_doc("Sales Invoice")
	si.customer = doc.customer
	si.company = doc.company
	si.trip = doc.name
	si.posting_date = doc.delivery_date or frappe.utils.nowdate()
	if frappe.get_meta("Sales Order").has_field("gst_category"):
		so_gst_category = frappe.db.get_value("Sales Order", doc.sales_order, "gst_category")
		if so_gst_category:
			si.gst_category = so_gst_category
	for row in doc.items:
		si.append("items", {
			"item_code": row.item,
			"qty": row.qty,
			"rate": row.rate,
			"uom": row.uom,
			"warehouse": row.warehouse,
		})
	for charge in doc.charges:
		si.append("items", {
			"item_code": CHARGE_ITEM,
			"item_name": charge.charge_type,
			"description": charge.remarks or charge.charge_type,
			"qty": 1,
			"rate": charge.amount,
			"uom": "Nos",
		})
	si.insert()
	doc.db_set("sales_invoice", si.name)
	return si.name


@frappe.whitelist()
def create_multi(sales_order):
	"""Create all remaining trips for a Sales Order, up to Total Trips."""
	so = frappe.get_doc("Sales Order", sales_order)
	if so.docstatus != 1:
		frappe.throw(_("Sales Order {0} must be submitted before creating trips").format(sales_order))
	total_trips = frappe.utils.cint(so.get("total_trips"))
	remaining = total_trips - count_trips(so.name) if total_trips else 0
	if not remaining:
		frappe.throw(_("Set Total Trips on the Sales Order, or all trips are already created"))
	created = []
	for _i in range(remaining):
		check_trip_limit(so)
		created.append(make_trip(so).name)
	return created
