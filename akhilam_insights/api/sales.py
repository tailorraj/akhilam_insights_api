import frappe
from frappe.utils import add_months, get_first_day, getdate, nowdate


@frappe.whitelist()
def get_monthly_revenue():
	"""Revenue (grand_total) per month for the rolling last 12 months."""
	today = getdate(nowdate())
	start_date = get_first_day(add_months(today, -11))

	rows = frappe.db.sql(
		"""
		SELECT
			DATE_FORMAT(posting_date, '%%b \\'%%y') AS name,
			DATE_FORMAT(posting_date, '%%Y-%%m') AS month_key,
			SUM(grand_total) AS revenue
		FROM `tabSales Invoice`
		WHERE docstatus = 1
			AND posting_date >= %(start_date)s
		GROUP BY month_key
		ORDER BY month_key
		""",
		{"start_date": start_date},
		as_dict=True,
	)

	return [{"name": r.name, "revenue": r.revenue or 0} for r in rows]


@frappe.whitelist()
def get_revenue_by_customer(limit=10):
	"""Top customers by revenue for the rolling last 12 months."""
	today = getdate(nowdate())
	start_date = get_first_day(add_months(today, -11))

	rows = frappe.db.sql(
		"""
		SELECT
			customer AS name,
			SUM(grand_total) AS value
		FROM `tabSales Invoice`
		WHERE docstatus = 1
			AND posting_date >= %(start_date)s
		GROUP BY customer
		ORDER BY value DESC
		LIMIT %(limit)s
		""",
		{"start_date": start_date, "limit": int(limit)},
		as_dict=True,
	)

	return [{"name": r.name, "value": r.value or 0} for r in rows]
