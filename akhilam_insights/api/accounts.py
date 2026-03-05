import frappe


@frappe.whitelist()
def get_outstanding_by_customer(limit=10):
	"""Total outstanding amount per customer across all unpaid submitted invoices."""
	rows = frappe.db.sql(
		"""
		SELECT
			customer AS name,
			SUM(outstanding_amount) AS outstanding
		FROM `tabSales Invoice`
		WHERE docstatus = 1
			AND outstanding_amount > 0
		GROUP BY customer
		ORDER BY outstanding DESC
		LIMIT %(limit)s
		""",
		{"limit": int(limit)},
		as_dict=True,
	)

	return [{"name": r.name, "outstanding": r.outstanding or 0} for r in rows]


@frappe.whitelist()
def get_remaining_payment_by_project():
	# TODO: implement once Sales Invoice → Project linkage is confirmed
	return []
