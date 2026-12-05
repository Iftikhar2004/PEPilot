"""Nationwide synthetic coverage: district centres across every province, used to generate demo hospitals and
to recognise place names offline. Coordinates are approximate city centres. Hospitals generated from this list
are DEMO DATA, labelled "(synthetic)" everywhere."""

# code, English name, Urdu name, province, lat, lng
DISTRICTS = [
    # Sindh
    ("KHI", "Karachi", "کراچی", "Sindh", 24.861, 67.001),
    ("HYD", "Hyderabad", "حیدرآباد", "Sindh", 25.396, 68.377),
    ("NWB", "Nawabshah", "نوابشاہ", "Sindh", 26.244, 68.410),
    ("MPK", "Mirpurkhas", "میرپورخاص", "Sindh", 25.527, 69.012),
    ("JCB", "Jacobabad", "جیکب آباد", "Sindh", 28.281, 68.437),
    ("KHP", "Khairpur", "خیرپور", "Sindh", 27.529, 68.759),
    ("DDU", "Dadu", "دادو", "Sindh", 26.731, 67.776),
    ("TTA", "Thatta", "ٹھٹھہ", "Sindh", 24.747, 67.924),
    ("BDN", "Badin", "بدین", "Sindh", 24.656, 68.837),
    ("UMK", "Umerkot", "عمرکوٹ", "Sindh", 25.361, 69.736),
    ("GTK", "Ghotki", "گھوٹکی", "Sindh", 28.006, 69.316),
    ("KSM", "Kashmore", "کشمور", "Sindh", 28.433, 69.583),
    # Punjab
    ("LHE", "Lahore", "لاہور", "Punjab", 31.520, 74.359),
    ("FSD", "Faisalabad", "فیصل آباد", "Punjab", 31.450, 73.135),
    ("MUX", "Multan", "ملتان", "Punjab", 30.158, 71.525),
    ("RWP", "Rawalpindi", "راولپنڈی", "Punjab", 33.565, 73.017),
    ("GRW", "Gujranwala", "گوجرانوالہ", "Punjab", 32.188, 74.195),
    ("SKT", "Sialkot", "سیالکوٹ", "Punjab", 32.495, 74.523),
    ("BWP", "Bahawalpur", "بہاولپور", "Punjab", 29.396, 71.684),
    ("SGD", "Sargodha", "سرگودھا", "Punjab", 32.084, 72.671),
    ("SWL", "Sahiwal", "ساہیوال", "Punjab", 30.668, 73.111),
    ("RYK", "Rahim Yar Khan", "رحیم یار خان", "Punjab", 28.420, 70.295),
    ("DGK", "Dera Ghazi Khan", "ڈیرہ غازی خان", "Punjab", 30.056, 70.635),
    ("JHG", "Jhang", "جھنگ", "Punjab", 31.268, 72.318),
    ("SKP", "Sheikhupura", "شیخوپورہ", "Punjab", 31.713, 73.978),
    ("OKR", "Okara", "اوکاڑہ", "Punjab", 30.814, 73.453),
    ("MZG", "Muzaffargarh", "مظفرگڑھ", "Punjab", 30.070, 71.193),
    # Islamabad
    ("ISB", "Islamabad", "اسلام آباد", "Islamabad", 33.684, 73.048),
    # Khyber Pakhtunkhwa
    ("PEW", "Peshawar", "پشاور", "Khyber Pakhtunkhwa", 34.015, 71.525),
    ("MRD", "Mardan", "مردان", "Khyber Pakhtunkhwa", 34.199, 72.023),
    ("SWT", "Swat", "سوات", "Khyber Pakhtunkhwa", 34.772, 72.360),
    ("ABT", "Abbottabad", "ایبٹ آباد", "Khyber Pakhtunkhwa", 34.169, 73.222),
    ("DIK", "Dera Ismail Khan", "ڈیرہ اسماعیل خان", "Khyber Pakhtunkhwa", 31.831, 70.902),
    ("KHT", "Kohat", "کوہاٹ", "Khyber Pakhtunkhwa", 33.587, 71.443),
    ("BNU", "Bannu", "بنوں", "Khyber Pakhtunkhwa", 32.989, 70.606),
    ("SWB", "Swabi", "صوابی", "Khyber Pakhtunkhwa", 34.120, 72.470),
    ("NSR", "Nowshera", "نوشہرہ", "Khyber Pakhtunkhwa", 34.015, 71.975),
    ("CSD", "Charsadda", "چارسدہ", "Khyber Pakhtunkhwa", 34.145, 71.731),
    # Balochistan
    ("UET", "Quetta", "کوئٹہ", "Balochistan", 30.180, 66.975),
    ("TUK", "Turbat", "تربت", "Balochistan", 26.002, 63.044),
    ("KDZ", "Khuzdar", "خضدار", "Balochistan", 27.800, 66.617),
    ("SBI", "Sibi", "سبی", "Balochistan", 29.543, 67.877),
    ("GWD", "Gwadar", "گوادر", "Balochistan", 25.126, 62.323),
    ("ZHB", "Zhob", "ژوب", "Balochistan", 31.342, 69.449),
    # Gilgit-Baltistan and Azad Kashmir
    ("GIL", "Gilgit", "گلگت", "Gilgit-Baltistan", 35.921, 74.308),
    ("MZD", "Muzaffarabad", "مظفرآباد", "Azad Kashmir", 34.370, 73.471),
    ("MPR", "Mirpur", "میرپور", "Azad Kashmir", 33.148, 73.752),
]

# Major referral hospitals with rabies clinics (synthetic stand-ins), one per region.
REFERRAL_CITIES = ["KHI", "LHE", "ISB", "PEW", "UET", "MUX"]
