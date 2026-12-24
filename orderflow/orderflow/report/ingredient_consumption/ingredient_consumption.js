frappe.query_reports["Ingredient Consumption"] = {
    filters: [
        {
            fieldname: "from_date",
            label: __("Date début"),
            fieldtype: "Date",
            default: frappe.datetime.month_start(),
            reqd: 1,
        },
        {
            fieldname: "to_date",
            label: __("Date fin"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 1,
        },
    ],
};
