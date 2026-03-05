import datetime

import frappe
from frappe.utils import add_months, get_first_day, get_last_day, getdate, nowdate


def _month_dates():
	today = getdate(nowdate())
	c_start = get_first_day(today)
	c_end = get_last_day(today)
	prev = add_months(today, -1)
	p_start = get_first_day(prev)
	p_end = get_last_day(prev)
	return c_start, c_end, p_start, p_end


def _quarter_start(date):
	d = getdate(date)
	q_month = ((d.month - 1) // 3) * 3 + 1
	return d.replace(month=q_month, day=1)


def _pct_change(current, previous):
	if not previous:
		return 0
	return round(((current - previous) / previous) * 100, 1)


@frappe.whitelist()
def get_metrics():
	c_start, c_end, p_start, p_end = _month_dates()

	today = getdate(nowdate())
	q_c_start = _quarter_start(today)
	q_p_start = _quarter_start(q_c_start - datetime.timedelta(days=1))

	# --- Total Orders (submitted Sales Orders) ---
	current_orders = frappe.db.count(
		"Sales Order",
		{"docstatus": 1, "transaction_date": ["between", [c_start, c_end]]},
	)
	prev_orders = frappe.db.count(
		"Sales Order",
		{"docstatus": 1, "transaction_date": ["between", [p_start, p_end]]},
	)

	# --- Total Revenue (grand_total of submitted Sales Orders) ---
	current_revenue = (
		frappe.db.get_value(
			"Sales Order",
			{"docstatus": 1, "transaction_date": ["between", [c_start, c_end]]},
			"sum(grand_total)",
		)
		or 0
	)
	prev_revenue = (
		frappe.db.get_value(
			"Sales Order",
			{"docstatus": 1, "transaction_date": ["between", [p_start, p_end]]},
			"sum(grand_total)",
		)
		or 0
	)

	# --- Outstanding Amount (submitted Sales Invoices) ---
	current_outstanding = (
		frappe.db.get_value(
			"Sales Invoice",
			{"docstatus": 1, "posting_date": ["between", [c_start, c_end]]},
			"sum(outstanding_amount)",
		)
		or 0
	)
	prev_outstanding = (
		frappe.db.get_value(
			"Sales Invoice",
			{"docstatus": 1, "posting_date": ["between", [p_start, p_end]]},
			"sum(outstanding_amount)",
		)
		or 0
	)

	# --- Active Projects (Open, non-AMC) ---
	# Current = all Open non-AMC projects; prev = those created before this quarter (last quarter's base)
	active_projects = frappe.db.count(
		"Project",
		{"status": "Open", "project_type": ["!=", "Support AMC"]},
	)
	prev_active_projects = frappe.db.count(
		"Project",
		{"status": "Open", "project_type": ["!=", "Support AMC"], "creation": ["<", q_c_start]},
	)

	# --- Active AMC (Open Projects with project_type = "Support AMC") ---
	active_amc = frappe.db.count(
		"Project",
		{"status": "Open", "project_type": "Support AMC"},
	)
	prev_active_amc = frappe.db.count(
		"Project",
		{"status": "Open", "project_type": "Support AMC", "creation": ["<", q_c_start]},
	)

	return {
		"total_orders": current_orders,
		"total_orders_change": _pct_change(current_orders, prev_orders),
		"total_orders_period": "vs last month",
		"total_revenue": current_revenue,
		"total_revenue_change": _pct_change(current_revenue, prev_revenue),
		"total_revenue_period": "vs last month",
		"outstanding_amount": current_outstanding,
		"outstanding_amount_change": _pct_change(current_outstanding, prev_outstanding),
		"outstanding_amount_period": "vs last month",
		"active_projects": active_projects,
		"active_projects_change": _pct_change(active_projects, prev_active_projects),
		"active_projects_period": "vs last quarter",
		"active_amc": active_amc,
		"active_amc_change": _pct_change(active_amc, prev_active_amc),
		"active_amc_period": "vs last quarter",
	}
