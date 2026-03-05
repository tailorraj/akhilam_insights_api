import datetime

import frappe
from frappe.utils import get_first_day, get_last_day, getdate, nowdate


def _period_dates(period):
	today = getdate(nowdate())
	if period == "week":
		start = today - datetime.timedelta(days=today.weekday())
		end = start + datetime.timedelta(days=6)
	elif period == "quarter":
		q_month = ((today.month - 1) // 3) * 3 + 1
		start = today.replace(month=q_month, day=1)
		end = get_last_day(today.replace(month=q_month + 2, day=1))
	elif period == "year":
		start = today.replace(month=1, day=1)
		end = today.replace(month=12, day=31)
	else:  # month (default)
		start = get_first_day(today)
		end = get_last_day(today)
	return start, end


@frappe.whitelist()
def get_time_data(period="month"):
	"""Time breakdown by project and employee for the given period (week/month/quarter/year)."""
	start, end = _period_dates(period)
	params = {"start": start, "end": end}

	# Hours per project
	project_rows = frappe.db.sql(
		"""
		SELECT
			tsd.project AS name,
			SUM(tsd.hours) AS hours
		FROM `tabTimesheet Detail` tsd
		INNER JOIN `tabTimesheet` ts ON ts.name = tsd.parent
		WHERE ts.docstatus = 1
			AND tsd.project IS NOT NULL AND tsd.project != ''
			AND DATE(tsd.from_time) BETWEEN %(start)s AND %(end)s
		GROUP BY tsd.project
		ORDER BY hours DESC
		""",
		params,
		as_dict=True,
	)

	# Hours per employee
	employee_rows = frappe.db.sql(
		"""
		SELECT
			ts.employee_name AS name,
			SUM(tsd.hours) AS hours
		FROM `tabTimesheet Detail` tsd
		INNER JOIN `tabTimesheet` ts ON ts.name = tsd.parent
		WHERE ts.docstatus = 1
			AND DATE(tsd.from_time) BETWEEN %(start)s AND %(end)s
		GROUP BY ts.employee
		ORDER BY hours DESC
		""",
		params,
		as_dict=True,
	)

	# Hours per project per employee — pivot into dynamic keys
	pe_rows = frappe.db.sql(
		"""
		SELECT
			tsd.project,
			ts.employee_name,
			SUM(tsd.hours) AS hours
		FROM `tabTimesheet Detail` tsd
		INNER JOIN `tabTimesheet` ts ON ts.name = tsd.parent
		WHERE ts.docstatus = 1
			AND tsd.project IS NOT NULL AND tsd.project != ''
			AND DATE(tsd.from_time) BETWEEN %(start)s AND %(end)s
		GROUP BY tsd.project, ts.employee
		ORDER BY tsd.project, hours DESC
		""",
		params,
		as_dict=True,
	)

	project_employee_map = {}
	for row in pe_rows:
		if row.project not in project_employee_map:
			project_employee_map[row.project] = {"name": row.project}
		project_employee_map[row.project][row.employee_name] = round(row.hours or 0, 2)

	return {
		"time_spent_by_project": [
			{"name": r.name, "hours": round(r.hours or 0, 2)} for r in project_rows
		],
		"time_logged_by_employee": [
			{"name": r.name, "hours": round(r.hours or 0, 2)} for r in employee_rows
		],
		"time_logged_by_project_employee": list(project_employee_map.values()),
	}
