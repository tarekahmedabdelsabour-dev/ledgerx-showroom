"""Demo data for the Showroom app: showrooms in three Egyptian branches, car makes and models, cars with chassis numbers (new and used,
in every stage from draft to sold), financing companies and plans, customers, bookings, a test drive or three, a confirmed sale with
showroom installments (booking deposit applied, down payment received, delivered) and a cash sale.

    bench --site mysite.localhost execute ledgerx_showroom.demo.run

Run ledgerx.demo.foundation first (company, branches, cost centers, employees). Take a backup first.
Idempotent: every record is looked up by its natural key (chassis number, booking car + customer, sale car) before it is created, and
every stage of a car (purchase, costs, ready, transfer) runs only when the car is still in the stage before it. Every step commits on its
own and reports its result; failures are logged in Error Log under titles starting 'Demo showroom'. Run as Administrator.
Showroom Settings are filled only where empty. They hold one company: the demo uses the company already in the settings (LedgerX Egypt when
empty) and needs the cost centers 'Cairo - <abbr>', 'Alexandria - <abbr>' and 'Giza - <abbr>' of that company. Missing accounts (cars
inventory, cost of cars sold, sales, extras, financing income, VAT, financier fees) are created in that company under the matching group
accounts; accounts you already chose in the settings are kept.
Cars are bought from cash at the account the settings name (or the company's cash account), 10 to 80 days back, so the days in stock vary.
No credit note is issued: the sold cars stay sold.
"""
import frappe
from frappe.utils import add_days, add_to_date, flt, get_datetime, nowdate

from ledgerx.shared import run_each

EGYPT = "LedgerX Egypt"
CITIES = ["Cairo", "Alexandria", "Giza"]
PHONES = {"Cairo": "+20 2 2795 4400", "Alexandria": "+20 3 545 8800", "Giza": "+20 2 3337 2200"}
ADDRESSES = {"Cairo": "Road 9, Maadi, Cairo", "Alexandria": "Corniche Road, Smouha, Alexandria", "Giza": "Mossadak Street, Dokki, Giza"}

MAKES = ["Toyota", "Hyundai", "Kia", "Nissan", "Mercedes-Benz"]
# make, model, body
MODELS = [
	("Toyota", "Corolla", "Sedan"), ("Toyota", "Camry", "Sedan"), ("Toyota", "Land Cruiser", "SUV"), ("Toyota", "Hilux", "Pickup"),
	("Hyundai", "Elantra", "Sedan"), ("Hyundai", "Tucson", "SUV"), ("Hyundai", "Accent", "Sedan"),
	("Kia", "Sportage", "SUV"), ("Kia", "Cerato", "Sedan"), ("Nissan", "Sunny", "Sedan"), ("Nissan", "Patrol", "SUV"),
	("Mercedes-Benz", "C-Class", "Sedan"), ("Mercedes-Benz", "GLC", "SUV"),
]

# vin, make, model, year, condition, city, color, km, fuel, gearbox, engine cc, purchase price, asking, lowest, days since purchase,
# seller (name, id, phone), plate, state, costs [(type, amount, text)], transfer to
CARS = [
	("JTDBR32E720057314", "Toyota", "Corolla", 2022, "Used", "Cairo", "Silver", 48000, "Petrol", "Automatic", 1600, 690000, 760000, 735000, 62,
		("Hesham Fathy Lotfy", "28105121201437", "+20 100 478 2210"), "ع ب ج 4821", "ready", [("Cleaning", 1500, "Deep cleaning and polish"), ("Paint", 6500, "Rear bumper respray")], None),
	("JTNBE40K903185522", "Toyota", "Camry", 2023, "Used", "Cairo", "White", 22000, "Petrol", "Automatic", 2500, 1350000, 1460000, 1420000, 48,
		("Wael Salah Eldin", "27911032104518", "+20 111 903 5514"), "د ر س 7310", "ready", [("Cleaning", 2000, "Detailing"), ("Papers and Licensing", 3500, "License transfer fees")], None),
	("KMHD35LH6NU204871", "Hyundai", "Elantra", 2021, "Used", "Alexandria", "Black", 61000, "Petrol", "Automatic", 1600, 520000, 575000, 555000, 55,
		("Sherif Ramadan Atteya", "28403151502761", "+20 122 640 1187"), "ن ص ط 2284", "ready", [("Repair", 4200, "Front suspension arms")], None),
	("KM8J3CA46PU571390", "Hyundai", "Tucson", 2024, "New", "Cairo", "Grey", 12, "Petrol", "Automatic", 1600, 1420000, 1520000, 1490000, 30,
		("Hyundai Egypt Official Distributor", "", "+20 2 2402 6000"), "", "ready", [("Transport", 3000, "Delivery from the distributor")], None),
	("KNAPN81ABP7102246", "Kia", "Sportage", 2022, "Used", "Alexandria", "Red", 55000, "Petrol", "Automatic", 1600, 880000, 960000, 930000, 40,
		("Ayman Gaber Hegazy", "28207201503942", "+20 100 722 9045"), "ك م ل 6153", "ready", [("Cleaning", 1500, "Detailing"), ("Parts", 2800, "New front tires")], "Giza"),
	("KNAFK4A6XL5384617", "Kia", "Cerato", 2020, "Used", "Alexandria", "Blue", 92000, "Petrol", "Automatic", 1600, 380000, 430000, 410000, 20,
		("Gamal Abdelaziz Fouda", "27608091502216", "+20 101 335 8870"), "ح ه ر 3907", "prep", [("Repair", 8000, "Engine mounts and cooling pump")], None),
	("MNTBBAC17M0316092", "Nissan", "Sunny", 2021, "Used", "Giza", "White", 70000, "Petrol", "Manual", 1500, 330000, 375000, 355000, 36,
		("Mostafa Anwar Shehata", "28509101201158", "+20 112 540 3921"), "ي ط س 8842", "ready", [("Cleaning", 1000, "Cleaning")], None),
	("JN1TBNT30Z0058834", "Nissan", "Patrol", 2023, "Used", "Cairo", "Black", 30000, "Petrol", "Automatic", 4000, 3300000, 3550000, 3450000, 70,
		("Tamer Zaki Abdelhamid", "27807171201764", "+20 100 981 6602"), "ق ف ب 1175", "ready", [("Cleaning", 3000, "Detailing and ceramic coat")], None),
	("WDD2050461F892341", "Mercedes-Benz", "C-Class", 2022, "Used", "Cairo", "White", 40000, "Petrol", "Automatic", 2000, 1900000, 2050000, 1990000, 45,
		("Ihab Samir Louka", "28004011201893", "+20 122 874 7743"), "ص د ل 5521", "ready", [("Cleaning", 2500, "Detailing"), ("Papers and Licensing", 4000, "Licensing")], None),
	("WDC2539461V204518", "Mercedes-Benz", "GLC", 2021, "Used", "Alexandria", "Grey", 58000, "Petrol", "Automatic", 2000, 2200000, 2380000, 2300000, 80,
		("Magdy Hanna Wassef", "27705301502077", "+20 100 266 3190"), "ر ع ن 9036", "ready", [("Repair", 6500, "Air suspension service")], None),
	("MR0FB3CD204718365", "Toyota", "Hilux", 2022, "Used", "Giza", "Silver", 85000, "Diesel", "Manual", 2400, 1050000, 1140000, 1100000, 14,
		("Essam Naguib Shokry", "27412111201325", "+20 111 408 5527"), "هـ م ن 2468", "prep", [("Repair", 5200, "Clutch and gearbox oil")], None),
	("MHFAB4C21R5001128", "Hyundai", "Accent", 2023, "New", "Alexandria", "Silver", 8, "Petrol", "Automatic", 1600, 640000, 700000, 675000, 25,
		("Hyundai Egypt Official Distributor", "", "+20 2 2402 6000"), "", "ready", [("Transport", 2500, "Delivery from the distributor")], None),
	("JTMHV05J804119276", "Toyota", "Land Cruiser", 2024, "New", "Cairo", "White", 5, "Petrol", "Automatic", 4600, 5600000, 5900000, 5800000, 5,
		("Abdel Latif Jameel Egypt", "", "+20 2 2406 3000"), "", "draft", [], None),
]
INSPECTION_NOTES = {"Paint": "Respray on one panel, matching the original shade", "Tires": "About 60 percent tread left", "Brakes": "Front pads replaced at purchase"}

FINANCIERS = [("Banque Misr Auto Finance", "Karim El-Sayed", "+20 2 2391 0000", 1.5), ("NBE Auto Loans", "Dina Fahmy", "+20 2 2625 7000", 1.25)]
# plan, type, financier, months, min down %, markup % on the financed part
PLANS = [("Showroom 12 Months", "Showroom Installments", None, 12, 20, 8), ("Showroom 24 Months", "Showroom Installments", None, 24, 30, 16),
	("Bank 36 Months", "Bank Financing", "Banque Misr Auto Finance", 36, 20, 0)]

CUSTOMERS = [("Karim Adel Mostafa", "Cairo"), ("Yasmin Tarek Hosny", "Alexandria"), ("Mahmoud Saad El-Din", "Giza"), ("Omar Hany Zaki", "Cairo"), ("Tarek Naguib", "Cairo")]
# car, customer, deposit, agreed price, valid for days
BOOKINGS = [("KMHD35LH6NU204871", "Yasmin Tarek Hosny", 25000, 565000, 4), ("JTNBE40K903185522", "Karim Adel Mostafa", 50000, 1445000, 7)]
# car, customer, booking?, discount, extras, plan, deliver
SALES = [
	("JTNBE40K903185522", "Karim Adel Mostafa", True, 20000, [("Window tint and ceramic coating", 8500), ("Plates and licensing fees", 12000)], "Showroom 12 Months", True),
	("MNTBBAC17M0316092", "Mahmoud Saad El-Din", False, 5000, [("Plates and licensing fees", 6000)], None, True),
]
# car, customer, lead name, phone, days ago (negative = ahead), hour, outcome, notes
TEST_DRIVES = [
	("KM8J3CA46PU571390", "Omar Hany Zaki", None, None, 2, 16, "Interested", "Liked the cabin and the screen. Asked about 24-month installments."),
	("JTDBR32E720057314", None, "Ahmed Sherif", "+20 100 482 9931", -1, 11, "Scheduled", "Walk-in lead, comes with his brother."),
	("JN1TBNT30Z0058834", "Tarek Naguib", None, None, 6, 13, "Not Interested", "Found the price above his budget."),
]


class _T(tuple):
	"""A data row that prints short (the item is part of the Error Log title)."""
	def __str__(self):
		return " ".join(str(x) for x in self[:3])[:50]


def _say(msg):
	print(msg)


def _insert(doc):
	return frappe.get_doc(doc).insert(ignore_permissions=True)


def _day(ago):
	return add_days(nowdate(), -ago)


def _company():
	return frappe.db.get_single_value("Showroom Settings", "company") or EGYPT


def _abbr():
	return frappe.db.get_value("Company", _company(), "abbr")


def _cc(city):
	return f"{city} - {_abbr()}"


def _showroom(city):
	return f"{city} Showroom"


def _car_name(vin):
	return frappe.db.get_value("Car", {"vin": vin}, "name")


def _employee(city, designation):
	return frappe.db.get_value("Employee", {"company": _company(), "branch": f"{city} ({_abbr()})", "designation": designation, "status": "Active"}, "name", order_by="name")


def _mode():
	"""'Cash' when it has an account for the company, else a demo mode created with the company's default cash account."""
	company = _company()
	if frappe.db.exists("Mode of Payment Account", {"parent": "Cash", "company": company}):
		return "Cash"
	acct = frappe.db.get_value("Company", company, "default_cash_account")
	if not acct:
		frappe.throw(f"Company {company} has no default cash account")
	if not frappe.db.exists("Mode of Payment", "Demo Cash"):
		_insert({"doctype": "Mode of Payment", "mode_of_payment": "Demo Cash", "type": "Cash", "enabled": 1})
	mode = frappe.get_doc("Mode of Payment", "Demo Cash")
	if not any(r.company == company for r in mode.accounts):
		mode.append("accounts", {"company": company, "default_account": acct})
		mode.save(ignore_permissions=True)
	return "Demo Cash"


# ------------------------------------------------------------------ accounts and settings
def _group(root_type, names):
	company = _company()
	for n in names:
		a = frappe.db.get_value("Account", {"company": company, "account_name": n, "is_group": 1, "root_type": root_type}, "name")
		if a:
			return a
	a = frappe.db.get_value("Account", {"company": company, "root_type": root_type, "is_group": 1, "parent_account": ["is", "set"]}, "name", order_by="lft")
	return a or frappe.db.get_value("Account", {"company": company, "root_type": root_type, "is_group": 1}, "name", order_by="lft")


def _account(name, root_type, parents, account_type=None):
	found = frappe.db.get_value("Account", {"company": _company(), "account_name": name, "is_group": 0}, "name")
	if found:
		return found
	doc = {"doctype": "Account", "account_name": name, "company": _company(), "parent_account": _group(root_type, parents), "is_group": 0}
	if account_type:
		doc["account_type"] = account_type
	return _insert(doc).name


def _settings(_x):
	"""Showroom Settings: only the empty fields; the accounts come from the company's chart (created when missing)."""
	s = frappe.get_doc("Showroom Settings")
	if not s.company:
		frappe.db.set_single_value("Showroom Settings", "company", EGYPT)
	wanted = {
		"inventory_account": ("Cars Inventory", "Asset", ["Current Assets"], None),
		"cogs_account": ("Cost of Cars Sold", "Expense", ["Direct Expenses", "Cost of Goods Sold"], "Cost of Goods Sold"),
		"sales_income_account": ("Car Sales", "Income", ["Direct Income", "Sales"], None),
		"extras_income_account": ("Car Extras Income", "Income", ["Direct Income", "Sales"], None),
		"financing_income_account": ("Car Financing Income", "Income", ["Indirect Income"], None),
		"vat_account": ("Car Sales VAT", "Liability", ["Duties and Taxes", "Current Liabilities"], "Tax"),
		"bank_fee_account": ("Financier Fees", "Expense", ["Indirect Expenses"], None),
	}
	for field, (name, root, parents, atype) in wanted.items():
		if not s.get(field):
			frappe.db.set_single_value("Showroom Settings", field, _account(name, root, parents, atype))
	if not s.default_paid_from:
		cash = frappe.db.get_value("Company", _company(), "default_cash_account") or frappe.db.get_value("Account", {"company": _company(), "account_type": "Cash", "is_group": 0}, "name")
		if cash:
			frappe.db.set_single_value("Showroom Settings", "default_paid_from", cash)
	for field, value in (("vat_rate", 14), ("default_markup_pct", 8), ("commission_pct", 1.5)):
		if not flt(s.get(field)):
			frappe.db.set_single_value("Showroom Settings", field, value)
	if not s.default_months:
		frappe.db.set_single_value("Showroom Settings", "default_months", 12)
	frappe.clear_document_cache("Showroom Settings", "Showroom Settings")
	frappe.clear_cache(doctype="Showroom Settings")


# ------------------------------------------------------------------ masters
def _showroom_doc(city):
	name = _showroom(city)
	if frappe.db.exists("Showroom", name):
		return
	if not frappe.db.exists("Cost Center", _cc(city)):
		frappe.throw(f"Cost center {_cc(city)} is missing. Run ledgerx.demo.foundation first.")
	_insert({"doctype": "Showroom", "showroom_name": name, "company": _company(), "cost_center": _cc(city), "active": 1, "city": city, "phone": PHONES[city],
		"address": ADDRESSES[city], "manager": _employee(city, "Branch Manager")})


def _make(name):
	if not frappe.db.exists("Car Make", name):
		_insert({"doctype": "Car Make", "make_name": name})


def _model(row):
	make, model, body = row
	if not frappe.db.exists("Car Model", f"{make}-{model}"):
		_insert({"doctype": "Car Model", "make": make, "model_name": model, "body_type": body})


def _financier(row):
	name, contact, phone, fee = row
	if not frappe.db.exists("Financing Company", name):
		_insert({"doctype": "Financing Company", "company_name": name, "contact": contact, "phone": phone, "fee_pct": fee})


def _plan(row):
	name, ftype, financier, months, down, markup = row
	if not frappe.db.exists("Financing Plan", name):
		_insert({"doctype": "Financing Plan", "plan_name": name, "financing_type": ftype, "financier": financier, "months": months, "min_down_pct": down,
			"markup_pct": markup, "active": 1})


def _customer(row):
	name, _city = row
	if not frappe.db.exists("Customer", name):
		group = "Individual" if frappe.db.exists("Customer Group", "Individual") else frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
		territory = "Egypt" if frappe.db.exists("Territory", "Egypt") else frappe.db.get_value("Territory", {"is_group": 0}, "name")
		_insert({"doctype": "Customer", "customer_name": name, "customer_type": "Individual", "customer_group": group, "territory": territory})


# ------------------------------------------------------------------ cars
def _car(row):
	"""Create the car, then move it through the stages its state asks for, each only from the stage before it."""
	from ledgerx_showroom.showroom.doctype.car.car import INSPECTION

	(vin, make, model, year, cond, city, color, km, fuel, gearbox, cc, buy, ask, lowest, ago, seller, plate, state, costs, move_to) = row
	name = _car_name(vin)
	if not name:
		doc = {"doctype": "Car", "vin": vin, "plate_no": plate or None, "condition": cond, "showroom": _showroom(city), "make": make, "model": f"{make}-{model}", "year": year,
			"color": color, "mileage": km, "fuel": fuel, "transmission": gearbox, "engine_cc": cc, "purchase_date": _day(ago), "purchase_price": buy,
			"seller_name": seller[0], "seller_id": seller[1] or None, "seller_phone": seller[2], "asking_price": ask, "minimum_price": lowest,
			"license_expiry": add_days(nowdate(), 180 + year % 50) if plate else None, "insurance_expiry": add_days(nowdate(), 120 + km % 90) if plate else None,
			"notes": "Demo car"}
		if cond == "Used":
			doc["inspection"] = [{"item": i, "result": "Needs Work" if i in INSPECTION_NOTES else "OK", "notes": INSPECTION_NOTES.get(i)} for i in INSPECTION]
		name = _insert(doc).name
	if state == "draft":
		return
	car = frappe.get_doc("Car", name)
	if car.status == "Draft":
		car.acquire()
		car.reload()
	for ctype, amount, text in costs:
		if car.status in ("In Preparation", "Ready for Sale", "Reserved") and not any(c.description == text for c in car.costs):
			car.add_cost(ctype, amount, text)
			car.reload()
	if state in ("ready", "transfer") and car.status == "In Preparation":
		car.mark_ready()
		car.reload()
	if move_to and car.status in ("In Preparation", "Ready for Sale") and not car.transfers:
		car.transfer(_showroom(move_to), "Demo: moved to the branch with more demand")


# ------------------------------------------------------------------ bookings, sales, test drives
def _booking(row):
	vin, customer, deposit, agreed, days = row
	car = _car_name(vin)
	if frappe.db.exists("Car Booking", {"car": car, "customer": customer}):
		return
	_insert({"doctype": "Car Booking", "car": car, "customer": customer, "agreed_price": agreed, "deposit": deposit, "mode_of_payment": _mode(),
		"valid_until": add_days(nowdate(), days), "notes": "Customer will return with the rest after the bank visit"})


def _sale(row):
	vin, customer, with_booking, discount, extras, plan, deliver = row
	car_name = _car_name(vin)
	car = frappe.get_doc("Car", car_name)
	name = frappe.db.get_value("Car Sale", {"car": car_name, "status": ["!=", "Cancelled"]}, "name")
	booking = frappe.db.get_value("Car Booking", {"car": car_name, "customer": customer}, "name") if with_booking else None
	if not name:
		vals = {"doctype": "Car Sale", "customer": customer, "car": car_name, "sale_date": nowdate(), "price": car.asking_price, "discount": discount,
			"salesman": _employee(car.showroom.split(" ")[0], "Sales Executive"), "booking": booking,
			"extras": [{"description": d, "amount": a} for d, a in extras], "financing_type": "Cash"}
		if plan:
			vals.update({"financing_plan": plan, "financing_type": "Showroom Installments", "first_due_date": add_days(nowdate(), 30)})
		name = _insert(vals).name
	sale = frappe.get_doc("Car Sale", name)
	if sale.status == "Draft":
		sale.confirm()
		sale.reload()
	if sale.status in ("Confirmed", "Delivered") and not frappe.db.exists("Payment Entry Reference", {"reference_doctype": "Sales Invoice", "reference_name": sale.sales_invoice, "parenttype": "Payment Entry"}):
		out = flt(frappe.db.get_value("Sales Invoice", sale.sales_invoice, "outstanding_amount"))
		deposit = flt(frappe.db.get_value("Car Booking", booking, "deposit")) if booking else 0
		pay = min(out, max(flt(sale.down_payment) - deposit, 0)) if sale.financing_type != "Cash" else out
		if pay > 0:
			sale.receive_payment(_mode(), pay, "Demo down payment" if sale.financing_type != "Cash" else "Demo full payment")
	if deliver and sale.status == "Confirmed":
		sale.deliver()


def _test_drive(row):
	vin, customer, lead, phone, ago, hour, outcome, notes = row
	car = _car_name(vin)
	when = add_to_date(get_datetime(_day(ago)), hours=hour)
	if frappe.db.exists("Test Drive", {"car": car, "drive_date": when}):
		return
	_insert({"doctype": "Test Drive", "car": car, "customer": customer, "lead_name": lead, "phone": phone, "drive_date": when,
		"salesman": _employee(frappe.db.get_value("Car", car, "showroom").split(" ")[0], "Sales Executive"), "outcome": outcome, "notes": notes})


def _steps():
	return [
		("Settings and accounts", _settings, [1]), ("Showrooms", _showroom_doc, CITIES), ("Makes", _make, MAKES), ("Models", _model, [_T(r) for r in MODELS]),
		("Financing companies", _financier, [_T(r) for r in FINANCIERS]), ("Financing plans", _plan, [_T(r) for r in PLANS]), ("Customers", _customer, [_T(r) for r in CUSTOMERS]),
		("Cars (purchase, costs, ready, transfer)", _car, [_T(r) for r in CARS]),
		("Bookings", _booking, [_T(r) for r in BOOKINGS[:1]]), ("Test drives", _test_drive, [_T(r) for r in TEST_DRIVES]),
		("Booking for the installment sale", _booking, [_T(r) for r in BOOKINGS[1:]]), ("Sales (confirm, payments, delivery)", _sale, [_T(r) for r in SALES]),
	]


def run():
	_say("Showroom demo data")
	failed_any = False
	for label, fn, items in _steps():
		done, failed = run_each(items, fn, f"Demo showroom: {label}")
		failed_any = failed_any or bool(failed)
		_say(f"  {label}: {len(done)} ok, {len(failed)} failed")
	if failed_any:
		_say("Some steps failed. Open Error Log (titles start with 'Demo showroom') and send me the errors.")
	else:
		_say("Done. Open the Showroom workspace: cars by stage and branch, days in stock, bookings, the installment sale and the test drives are filled.")
