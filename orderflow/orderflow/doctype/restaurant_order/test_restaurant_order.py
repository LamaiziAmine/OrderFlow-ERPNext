import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt


class TestRestaurantOrder(FrappeTestCase):
    def setUp(self):
        self.company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
            "Global Defaults", "default_company"
        )
        self.abbr = frappe.db.get_value("Company", self.company, "abbr")
        self.warehouse = self._ensure_warehouse("Test Kitchen")
        self.customer = self._ensure_customer("Test Customer OrderFlow")
        self.pain = self._ensure_item("Test Pain Burger", is_stock=1, group="Ingrédients")
        self.viande = self._ensure_item("Test Viande", is_stock=1, group="Ingrédients")
        self.burger = self._ensure_item("Test Burger Classic", is_stock=0, group="Menu", rate=30)
        self._ensure_recipe(self.burger, [(self.pain, 1), (self.viande, 150)])
        self._set_stock(self.pain, 10)
        self._set_stock(self.viande, 1000)

    def _ensure_warehouse(self, name):
        wh_name = f"{name} - {self.abbr}"
        if not frappe.db.exists("Warehouse", wh_name):
            wh = frappe.get_doc({
                "doctype": "Warehouse",
                "warehouse_name": name,
                "company": self.company,
            }).insert(ignore_permissions=True)
            return wh.name
        return wh_name

    def _ensure_customer(self, name):
        if not frappe.db.exists("Customer", name):
            customer_group = frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
            territory = frappe.db.get_value("Territory", {"is_group": 0}, "name")
            frappe.get_doc({
                "doctype": "Customer",
                "customer_name": name,
                "customer_type": "Individual",
                "customer_group": customer_group,
                "territory": territory,
            }).insert(ignore_permissions=True)
        return name

    def _ensure_item(self, code, is_stock, group, rate=0):
        if not frappe.db.exists("Item Group", group):
            frappe.get_doc({
                "doctype": "Item Group",
                "item_group_name": group,
                "parent_item_group": "All Item Groups",
            }).insert(ignore_permissions=True)
        if not frappe.db.exists("Item", code):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": code,
                "item_name": code,
                "item_group": group,
                "stock_uom": "Unit",
                "is_stock_item": is_stock,
                "standard_rate": rate,
            }).insert(ignore_permissions=True)
        return code

    def _ensure_recipe(self, menu_item, ingredients):
        if not frappe.db.exists("Menu Recipe", menu_item):
            doc = frappe.new_doc("Menu Recipe")
            doc.menu_item = menu_item
            doc.is_active = 1
            for ing, qty in ingredients:
                doc.append("ingredients", {"ingredient": ing, "qty": qty})
            doc.insert(ignore_permissions=True)

    def _get_qty(self, item_code):
        return flt(
            frappe.db.get_value(
                "Bin", {"item_code": item_code, "warehouse": self.warehouse}, "actual_qty"
            )
        )

    def _set_stock(self, item_code, target_qty):
        current = self._get_qty(item_code)
        diff = target_qty - current
        if diff > 0:
            se = frappe.new_doc("Stock Entry")
            se.stock_entry_type = "Material Receipt"
            se.company = self.company
            se.append("items", {
                "item_code": item_code,
                "t_warehouse": self.warehouse,
                "qty": diff,
                "basic_rate": 1,
            })
            se.insert(ignore_permissions=True)
            se.submit()

    def test_stock_deduction_and_cancel(self):
        initial_pain = self._get_qty(self.pain)
        initial_viande = self._get_qty(self.viande)

        order = frappe.new_doc("Restaurant Order")
        order.customer = self.customer
        order.warehouse = self.warehouse
        order.append("items", {"item_code": self.burger, "qty": 2, "rate": 30})
        order.insert(ignore_permissions=True)
        self.assertEqual(order.total_amount, 60)

        order.submit()
        self.assertTrue(order.stock_entry)
        self.assertEqual(self._get_qty(self.pain), initial_pain - 2)
        self.assertEqual(self._get_qty(self.viande), initial_viande - 300)

        order.cancel()
        self.assertEqual(self._get_qty(self.pain), initial_pain)
        self.assertEqual(self._get_qty(self.viande), initial_viande)

    def test_insufficient_stock_blocks_submit(self):
        order = frappe.new_doc("Restaurant Order")
        order.customer = self.customer
        order.warehouse = self.warehouse
        order.append("items", {"item_code": self.burger, "qty": 500, "rate": 30})
        order.insert(ignore_permissions=True)

        with self.assertRaises(frappe.ValidationError):
            order.submit()
