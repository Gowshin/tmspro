import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from tmspro.custom_fields import get_custom_fields


def create_fields():
	print("Creating TMSPro custom fields ...")
	create_custom_fields(get_custom_fields(), update=True)
	ensure_charge_item()
	sync_trip_field_order()
	frappe.db.commit()


def ensure_charge_item():
	"""Service item used to bill trip charges on Sales Invoices."""
	if frappe.db.exists("Item", "Transport Charges"):
		return
	item_group = (
		frappe.db.exists("Item Group", "Services")
		or frappe.db.exists("Item Group", "All Item Groups")
		or frappe.db.get_value("Item Group", {}, "name")
	)
	item = frappe.get_doc(
		dict(
			doctype="Item",
			item_code="Transport Charges",
			item_name="Transport Charges",
			item_group=item_group,
			stock_uom="Nos",
			is_stock_item=0,
			include_item_in_manufacturing=0,
			is_sales_item=1,
			is_purchase_item=0,
			gst_hsn_code="996511",
		)
	)
	item.insert(ignore_mandatory=True)
	print("Created Item: Transport Charges")

def sync_trip_field_order():
	"""Frappe's doctype sync can mis-order fields (new fields get appended at the
	end). Enforce the canonical order from trip.json after every migrate."""
	import json
	import os

	path = frappe.get_app_path("tmspro", "tmspro/doctype/trip/trip.json")
	if not os.path.exists(path):
		return
	file_fields = [f["fieldname"] for f in json.load(open(path))["fields"]]
	db_fields = {
		row.fieldname
		for row in frappe.db.sql(
			"SELECT fieldname FROM `tabDocField` WHERE parent='Trip'", as_dict=True
		)
	}
	# drop rows that no longer exist in the file
	stale = db_fields - set(file_fields)
	for name in stale:
		frappe.db.sql(
			"DELETE FROM `tabDocField` WHERE parent='Trip' AND fieldname=%s", name
		)
	for i, name in enumerate(file_fields, 1):
		frappe.db.sql(
			"UPDATE `tabDocField` SET idx=%s WHERE parent='Trip' AND fieldname=%s",
			(i, name),
		)
	frappe.clear_cache(doctype="Trip")

