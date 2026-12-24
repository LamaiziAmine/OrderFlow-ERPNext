import frappe


def execute(filters=None):
    filters = filters or {}
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")

    columns = [
        {"label": "Ingrédient", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 180},
        {"label": "Nom", "fieldname": "item_name", "fieldtype": "Data", "width": 200},
        {"label": "Entrepôt", "fieldname": "s_warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 150},
        {"label": "Unité", "fieldname": "uom", "fieldtype": "Link", "options": "UOM", "width": 90},
        {"label": "Quantité consommée", "fieldname": "total_qty", "fieldtype": "Float", "width": 150},
        {"label": "Coût total", "fieldname": "total_amount", "fieldtype": "Currency", "width": 140},
    ]

    data = frappe.db.sql(
        """
        SELECT
            sed.item_code,
            sed.item_name,
            sed.s_warehouse,
            sed.uom,
            SUM(sed.qty) AS total_qty,
            SUM(sed.amount) AS total_amount
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Material Issue'
          AND se.posting_date BETWEEN %(from_date)s AND %(to_date)s
        GROUP BY sed.item_code, sed.item_name, sed.s_warehouse, sed.uom
        ORDER BY total_qty DESC
        """,
        {"from_date": from_date, "to_date": to_date},
        as_dict=True,
    )

    chart = {
        "data": {
            "labels": [d.item_name or d.item_code for d in data[:10]],
            "datasets": [{"name": "Quantité consommée", "values": [d.total_qty for d in data[:10]]}],
        },
        "type": "bar",
    }

    return columns, data, None, chart
