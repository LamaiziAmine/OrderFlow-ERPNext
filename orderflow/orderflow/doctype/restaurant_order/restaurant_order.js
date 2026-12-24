frappe.ui.form.on("Restaurant Order", {
    setup(frm) {
        // Filter menu items: only active sales items (exclude raw ingredients)
        frm.set_query("item_code", "items", () => ({
            filters: {
                is_sales_item: 1,
                disabled: 0,
            },
        }));
    },

    refresh(frm) {
        frm.toggle_display("table_number", frm.doc.order_type === "Dine-in");

        if (frm.doc.docstatus === 1) {
              if (frm.doc.sales_invoice) {
                frm.add_custom_button(__("Voir Facture"), () => {
                    frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice);
                }, __("Facturation"));
            } else if (frm.doc.status !== "Cancelled") {
                frm.add_custom_button(__("Créer Facture"), () => {
                    frappe.call({
                        method: "orderflow.orderflow.doctype.restaurant_order.restaurant_order.make_sales_invoice",
                        args: { order_name: frm.doc.name },
                        callback(r) {
                            if (r.message) {
                                frm.reload_doc();
                                frappe.set_route("Form", "Sales Invoice", r.message);
                            }
                        },
                    });
                }, __("Facturation"));
            }
            const next_actions = {
                Confirmed: { label: __("Démarrer Préparation"), next: "In Preparation" },
                "In Preparation": { label: __("Marquer Prêt"), next: "Ready" },
                Ready: { label: __("Marquer Servi"), next: "Served" },
            };

            const action = next_actions[frm.doc.status];
            if (action) {
                frm.add_custom_button(action.label, () => {
                    frappe.call({
                        method: "orderflow.orderflow.doctype.restaurant_order.restaurant_order.update_order_status",
                        args: {
                            order_name: frm.doc.name,
                            new_status: action.next,
                        },
                        callback() {
                            frm.reload_doc();
                        },
                    });
                }).addClass("btn-primary");
            }
        }
    },

    order_type(frm) {
        frm.toggle_display("table_number", frm.doc.order_type === "Dine-in");
        if (frm.doc.order_type !== "Dine-in") {
            frm.set_value("table_number", "");
        }
    },
});

frappe.ui.form.on("Restaurant Order Item", {
    item_code(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (!row.item_code) return;

        frappe.db.get_value("Item", row.item_code, "standard_rate").then((r) => {
            if (r && r.message) {
                frappe.model.set_value(cdt, cdn, "rate", flt(r.message.standard_rate));
            }
        });
    },

    qty(frm, cdt, cdn) {
        calculate_row_and_totals(frm, cdt, cdn);
    },

    rate(frm, cdt, cdn) {
        calculate_row_and_totals(frm, cdt, cdn);
    },

    items_remove(frm) {
        recalculate_order_totals(frm);
    },
});

function calculate_row_and_totals(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    const amount = flt(row.qty) * flt(row.rate);
    frappe.model.set_value(cdt, cdn, "amount", amount);
    recalculate_order_totals(frm);
}

function recalculate_order_totals(frm) {
    let subtotal = 0;
    (frm.doc.items || []).forEach((row) => {
        subtotal += flt(row.qty) * flt(row.rate);
    });
    const tax = flt(subtotal * 0.10, 2);
    frm.set_value("total_amount", subtotal);
    frm.set_value("tax_amount", tax);
    frm.set_value("grand_total", flt(subtotal + tax, 2));
}
