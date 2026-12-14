frappe.ui.form.on("Quotation Item", {
    percentage:(frm, cdt, cdn)=>{
        calculate_service_item_rate(frm, cdt , cdn)
    },
    rate:(frm, cdt, cdn)=>{
        // PERFORMANCE: when the rate was just set by this script from the
        // server response, don't ask the server again - the answer is the
        // same (the service row itself is not part of the total).
        if (frm.__service_rate_setting && frm.__service_rate_setting[cdn]) return;
        calculate_service_item_rate(frm, cdt , cdn)
    },
    qty:(frm, cdt, cdn)=>{
        calculate_service_item_rate(frm, cdt , cdn)
    },
    discount_percentage:(frm, cdt, cdn)=>{
        calculate_service_item_rate(frm, cdt , cdn)
    },
    discount_amount:(frm, cdt, cdn)=>{
        calculate_service_item_rate(frm, cdt , cdn)
    },

})

function calculate_service_item_rate(frm, cdt, cdn){
    let d = locals[cdt][cdn]
    if(!d.percentage) return;
    frappe.call({
        method: "custom_app.doc_events.quotation.get_service_item_rate",
        args : {
            // PERFORMANCE: the server only needs these four fields per row.
            // Sending the whole Quotation (every field of every row) on each
            // change made large quotations slow.
            doc : {
                items: (frm.doc.items || []).map(row => ({
                    item_code: row.item_code,
                    qty: row.qty,
                    price_list_rate: row.price_list_rate,
                    rate: row.rate,
                })),
            },
            percentage : d.percentage,
            item_code : d.item_code
        },
        callback:(r)=>{
            if(r.message){
                frm.__service_rate_setting = frm.__service_rate_setting || {};
                frm.__service_rate_setting[cdn] = true;
                Promise.resolve(frappe.model.set_value(cdt, cdn, "rate", r.message))
                    .finally(() => { delete frm.__service_rate_setting[cdn]; });
                frm.refresh_field("items")
            }
        }
    })
}
