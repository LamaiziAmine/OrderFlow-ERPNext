import frappe


def get_customer_dashboard_data(data):
    """Add Restaurant Order to Customer's Connections dashboard."""
    data.setdefault("non_standard_fieldnames", {})
    data["non_standard_fieldnames"]["Restaurant Order"] = "customer"

    data.setdefault("transactions", [])
    data["transactions"].append(
        {
            "label": "OrderFlow",
            "items": ["Restaurant Order"],
        }
    )
    return data


@frappe.whitelist()
def get_customer_order_stats(customer):
    """Return total submitted Restaurant Orders and total revenue for a customer."""
    if not customer:
        return {"order_count": 0, "total_revenue": 0.0}

    stats = frappe.db.sql(
        """
        SELECT
            COUNT(name) AS order_count,
            COALESCE(SUM(total_amount), 0) AS total_revenue
        FROM `tabRestaurant Order`
        WHERE customer = %s AND docstatus = 1
        """,
        (customer,),
        as_dict=True,
    )[0]

    return {
        "order_count": stats.order_count or 0,
        "total_revenue": float(stats.total_revenue or 0),
    }
