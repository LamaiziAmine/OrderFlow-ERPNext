from collections import defaultdict
import frappe
from frappe.model.document import Document
from frappe.utils import flt


class RestaurantOrder(Document):
    def validate(self):
        self.calculate_totals()

    def calculate_totals(self):
        total = 0.0
        for row in self.items:
            if not flt(row.rate) and row.item_code:
                price = frappe.db.get_value(
                    "Item Price",
                    {"item_code": row.item_code, "selling": 1},
                    "price_list_rate",
                ) or frappe.db.get_value("Item", row.item_code, "standard_rate")
                row.rate = flt(price)
            row.amount = flt(row.qty) * flt(row.rate)
            total += row.amount
        self.total_amount = total
        self.tax_amount = flt(total * 0.10, 2)
        self.grand_total = flt(total + self.tax_amount, 2)

    def on_submit(self):
        self.db_set("status", "Confirmed")
        self.deduct_ingredients_from_stock()

    def on_cancel(self):
        if self.stock_entry:
            se = frappe.get_doc("Stock Entry", self.stock_entry)
            if se.docstatus == 1:
                se.cancel()
        self.db_set("status", "Cancelled")

    def deduct_ingredients_from_stock(self):
        if self.stock_entry:
            return

        if not self.warehouse:
            frappe.throw("Veuillez sélectionner un entrepôt (ex. Cuisine) avant de confirmer la commande.")

        required_ingredients = defaultdict(float)

        for row in self.items:
            recipe_name = frappe.db.get_value(
                "Menu Recipe",
                {"menu_item": row.item_code, "is_active": 1},
                "name",
            )
            if not recipe_name:
                continue

            recipe = frappe.get_doc("Menu Recipe", recipe_name)
            for ing in recipe.ingredients:
                required_ingredients[ing.ingredient] += flt(row.qty) * flt(ing.qty)

        if not required_ingredients:
            return

        missing = []
        for item_code, qty_needed in required_ingredients.items():
            available_qty = flt(
                frappe.db.get_value(
                    "Bin",
                    {"item_code": item_code, "warehouse": self.warehouse},
                    "actual_qty",
                )
            )
            if available_qty < qty_needed:
                missing.append(
                    f"<b>{item_code}</b> (disponible : {available_qty}, requis : {qty_needed})"
                )

        if missing:
            frappe.throw(
                "Stock insuffisant dans l'entrepôt <b>{0}</b> :<br>{1}".format(
                    self.warehouse, "<br>".join(missing)
                )
            )

        company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
            "Global Defaults", "default_company"
        )

        se = frappe.new_doc("Stock Entry")
        se.stock_entry_type = "Material Issue"
        se.company = company
        se.remarks = f"Déduction automatique pour la commande {self.name}"

        for item_code, qty_needed in required_ingredients.items():
            se.append(
                "items",
                {
                    "item_code": item_code,
                    "s_warehouse": self.warehouse,
                    "qty": qty_needed,
                },
            )

        se.insert(ignore_permissions=True)
        se.submit()
        self.db_set("stock_entry", se.name)

        self.check_low_stock_alerts(required_ingredients.keys())

    def check_low_stock_alerts(self, item_codes):
        warnings = []
        for item_code in item_codes:
            reorder_level = frappe.db.get_value(
                "Item Reorder",
                {"parent": item_code, "warehouse": self.warehouse},
                "warehouse_reorder_level",
            )
            if not reorder_level:
                continue

            remaining_qty = flt(
                frappe.db.get_value(
                    "Bin",
                    {"item_code": item_code, "warehouse": self.warehouse},
                    "actual_qty",
                )
            )
            if remaining_qty <= flt(reorder_level):
                warnings.append(
                    f"⚠️ <b>{item_code}</b> : stock restant <b>{remaining_qty}</b> (seuil : {reorder_level})"
                )

        if warnings:
            frappe.msgprint(
                "<br>".join(warnings),
                title="Alerte Stock Bas",
                indicator="orange",
            )


@frappe.whitelist() 
def update_order_status(order_name, new_status): 
    """Transition a submitted Restaurant Order through kitchen/serving statuses.""" 
    allowed_transitions = { 
      "Confirmed": ["In Preparation"],  
      "In Preparation": ["Ready"], 
      "Ready": ["Served"], 
    }
    doc = frappe.get_doc("Restaurant Order", order_name) 
    if doc.docstatus != 1: 
      frappe.throw("La commande doit être confirmée (soumise) avant de changer son statut.")

    allowed = allowed_transitions.get(doc.status, [])
    if new_status not in allowed:
      frappe.throw(f"Transition invalide de '{doc.status}' vers '{new_status}'.")

    doc.db_set("status", new_status)
    return new_status

@frappe.whitelist()
def make_sales_invoice(order_name):
    """Create a Sales Invoice from a submitted Restaurant Order (one-click billing)."""
    order = frappe.get_doc("Restaurant Order", order_name)
    if order.docstatus != 1:
        frappe.throw("La commande doit être confirmée avant de générer une facture.")
    if not order.customer:
        frappe.throw("Veuillez sélectionner un client sur la commande avant de facturer.")
    if order.sales_invoice and frappe.db.exists("Sales Invoice", order.sales_invoice):
        return order.sales_invoice

    company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
        "Global Defaults", "default_company"
    )

    si = frappe.new_doc("Sales Invoice")
    si.customer = order.customer
    si.company = company
    si.remarks = f"Facture générée depuis la commande {order.name}"

    for row in order.items:
        si.append(
            "items",
            {
                "item_code": row.item_code,
                "qty": row.qty,
                "rate": row.rate,
            },
        )

    default_tax_template = frappe.db.get_value(
        "Sales Taxes and Charges Template",
        {"company": company, "is_default": 1, "disabled": 0},
        "name",
    )
    if default_tax_template:
        si.taxes_and_charges = default_tax_template

    si.set_missing_values()
    si.calculate_taxes_and_totals()
    si.insert(ignore_permissions=True)

    order.db_set("sales_invoice", si.name)
    return si.name
