frappe.ui.form.on("Customer", {
    refresh(frm) {
        if (frm.is_new()) return;

        frappe.call({
            method: "orderflow.overrides.customer.get_customer_order_stats",
            args: { customer: frm.doc.name },
            callback(r) {
                if (!r.message) return;
                const { order_count, total_revenue } = r.message;
                const formatted = format_currency(
                    total_revenue,
                    frappe.defaults.get_default("currency")
                );
                frm.dashboard.add_indicator(
                    __("Commandes Restaurant : {0}", [order_count]),
                    order_count > 0 ? "blue" : "gray"
                );
                frm.dashboard.add_indicator(
                    __("CA Restaurant : {0}", [formatted]),
                    total_revenue > 0 ? "green" : "gray"
                );
            },
        });
    },
});
