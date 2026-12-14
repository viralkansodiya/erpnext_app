import frappe
import json
from frappe.utils import flt


# PERFORMANCE: every function below used to run one
# frappe.db.get_value("Item", item_code, "additional_service_item") query per
# row, in two or three separate loops. On a quotation with a few hundred rows
# that was over a thousand queries on every save. The flag is now fetched for
# all items of the document in a single query. Results are unchanged.


def _get_service_item_flags(items):
    item_codes = list({row.get("item_code") for row in items if row.get("item_code")})
    flags = {}
    if item_codes:
        for item in frappe.get_all(
            "Item",
            filters={"name": ["in", item_codes]},
            fields=["name", "additional_service_item"],
        ):
            flags[item.name] = item.additional_service_item
    return flags


def _is_service_item(row, flags):
    item_code = row.get("item_code")
    if not item_code:
        # Keep the original behaviour for rows without an item code.
        return frappe.db.get_value("Item", item_code, "additional_service_item")
    return flags.get(item_code)


def before_save(doc, method):
    flags = _get_service_item_flags(doc.items)
    apply_item_tax_template(doc, flags)
    total_amount = 0
    for row in doc.items:
        if _is_service_item(row, flags):
            continue
        total_amount += (row.get("qty") * row.get("price_list_rate")) if row.get("price_list_rate") else (row.get("qty") * row.get("rate"))

    for row in doc.items:
        if _is_service_item(row, flags):
            row.rate = total_amount * flt(row.percentage) / 100
            row.amount = row.rate * row.qty


def apply_item_tax_template(doc, flags=None):
    if flags is None:
        flags = _get_service_item_flags(doc.items)
    max_tax = 0
    max_tax_template = None
    for row in doc.items:
        if not _is_service_item(row, flags) and row.item_tax_template:
            applied_tax = flt(row.igst_rate) + flt(row.cgst_rate) + flt(row.sgst_rate)
            if applied_tax > max_tax:
                max_tax = applied_tax
                max_tax_template = row.item_tax_template

    if not max_tax_template:
        return

    for row in doc.items:
        if _is_service_item(row, flags):
            row.item_tax_template = max_tax_template


@frappe.whitelist()
def get_service_item_rate(doc, percentage, item_code):
    if not frappe.db.get_value("Item", item_code, 'additional_service_item'):
        return
    doc = frappe._dict(json.loads(doc))
    items = doc.get("items") or []
    flags = _get_service_item_flags(items)
    total_amount = 0
    for row in items:
        if _is_service_item(row, flags):
            continue
        total_amount += (row.get("qty") * row.get("price_list_rate")) if row.get("price_list_rate") else (row.get("qty") * row.get("rate"))

    return total_amount * flt(percentage) / 100


def before_insert(doc, method):
    flags = _get_service_item_flags(doc.items)
    max_tax = 0
    max_tax_template = None
    for row in doc.items:
        if not _is_service_item(row, flags) and row.item_tax_template:
            applied_tax = flt(row.igst_rate) + flt(row.cgst_rate) + flt(row.sgst_rate)
            if applied_tax > max_tax:
                max_tax = applied_tax
                max_tax_template = row.item_tax_template
    if not max_tax_template:
        return
    for row in doc.items:
        if _is_service_item(row, flags):
            row.item_tax_template = max_tax_template

    total_amount = 0
    for row in doc.items:
        if _is_service_item(row, flags):
            continue
        total_amount += (row.get("qty") * row.get("price_list_rate")) if row.get("price_list_rate") else (row.get("qty") * row.get("rate"))

    for row in doc.items:
        if _is_service_item(row, flags):
            row.rate = total_amount * flt(row.percentage) / 100
            row.amount = row.rate * row.qty
