"""
Seed script for PakkaSamadhan (~1,500 realistic municipal/utility complaints).
Plants hidden recurring patterns, Hinglish/English phrasing variation,
shallow closure remarks, repeat citizen filings, and a recent rising trend
for early-warning alert detection.

Usage:
    python scripts/seed_data.py
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
TOTAL_COMPLAINTS = 1500
END_DATE = datetime(2026, 12, 1)
START_DATE = END_DATE - timedelta(days=364)

WARD_METADATA = {
    "Ward 01": "North Zone",
    "Ward 02": "North Zone",
    "Ward 03": "East Zone",
    "Ward 04": "West Zone",
    "Ward 05": "Central Zone",
    "Ward 06": "South Zone",
    "Ward 07": "West Zone",
    "Ward 08": "Central Zone",
    "Ward 09": "North Zone",
    "Ward 10": "South Zone",
    "Ward 11": "East Zone",
    "Ward 12": "East Zone",
}

SHALLOW_REMARKS = [
    "issue resolved",
    "resolved",
    "action taken",
    "matter closed",
    "done",
    "checked and ok",
    "attended by field staff",
    "rectified temporarily",
    "forwarded to department",
]

THOROUGH_REMARKS = [
    "Replaced faulty submersible starter relay and pressure-tested feeder line",
    "Deployed backup compactor truck and updated Monday/Thursday beat roster",
    "Sealed underground junction box with waterproof resin and replaced MCB",
    "Completed biometric verification and pushed batch to treasury clearance",
    "Milled damaged asphalt layer and laid hot-mix bitumen with side drain slope",
    "Desilted 120m main sewer trunk with suction jetting unit and removed debris",
    "Balanced 3-phase transformer load and replaced burnt LT feeder fuse",
    "Installed new LED luminaire driver and tightened overhead neutral clamp",
]

PATTERNS = [
    {
        "key": "water_pressure",
        "count": 265,
        "category": "Water Supply",
        "department": "Water Works",
        "wards": ["Ward 04", "Ward 07"],
        "secondary_wards": ["Ward 08"],
        "shallow_prob": 0.78,
        "reopen_prob": 0.42,
        "open_prob": 0.14,
        "repeat_citizen_prob": 0.45,
        "templates": [
            "Very low water pressure in taps for the last {days} days, water not reaching first floor.",
            "Paani bilkul nahi aa raha subah se, sirf boond boond tapak raha hai {landmark} ke paas.",
            "Booster pump failed again in {ward}; supply stops after 10 minutes every three weeks.",
            "Aging main pipeline leaking near {landmark}, causing severe drop in household water pressure.",
            "Subah 6 baje wala paani ka pressure bahut kam hai, motor chalane par bhi tanki nahi bharti.",
            "Recurring low water flow in {ward} block B — third time this quarter after temporary repair.",
            "Water supply pressure drops sharply every 3 weeks whenever the {ward} booster station trips.",
            "Nalkon mein hawa aa rahi hai aur pressure zero hai, pipeline repair sirf upar se kiya gaya.",
        ],
    },
    {
        "key": "garbage_weekdays",
        "count": 225,
        "category": "Solid Waste",
        "department": "Sanitation",
        "wards": ["Ward 02", "Ward 05", "Ward 09"],
        "secondary_wards": ["Ward 01"],
        "shallow_prob": 0.74,
        "reopen_prob": 0.36,
        "open_prob": 0.12,
        "repeat_citizen_prob": 0.40,
        "weekdays": [0, 3],  # Monday, Thursday
        "templates": [
            "Garbage collection van did not arrive today on {weekday} in {ward}, waste piling up on street.",
            "Kachra gadi Monday aur Thursday ko nahi aati {landmark} gali mein, badboo fail rahi hai.",
            "Door-to-door waste pickup skipped again this {weekday}; bins overflowing near {landmark}.",
            "Sanitation truck missed {ward} beat on {weekday} morning, stray cattle scattering garbage.",
            "Har {weekday} ko kachra uthane wali gadi gayab rehti hai, complaint close kar dete hain bina safai ke.",
            "Overflowing community dustbin at {landmark}, scheduled {weekday} clearance not done.",
            "Waste collection missed twice this week on {weekday} in {ward} residential lane.",
            "Safai karamchari aur tipper vehicle {weekday} ko route skip kar rahe hain {ward} mein.",
        ],
    },
    {
        "key": "streetlight_rain",
        "count": 190,
        "category": "Streetlights",
        "department": "Electrical Maintenance",
        "wards": ["Ward 06", "Ward 10"],
        "secondary_wards": ["Ward 05"],
        "shallow_prob": 0.65,
        "reopen_prob": 0.34,
        "open_prob": 0.16,
        "repeat_citizen_prob": 0.35,
        "templates": [
            "All streetlights on {landmark} stretch went off right after last night's rain.",
            "Barish ke baad {ward} ki saari street lights band ho gayi hain, raat mein pura andhera hai.",
            "Pole junction box sparking whenever it rains near {landmark}; feeder trips repeatedly.",
            "Street lighting along {landmark} main road fails after every drizzle due to water seepage.",
            "Halki barish hote hi pole lights trip kar jaati hain {ward} South Zone mein.",
            "Dark road near {landmark} school after rain shower; lights were fixed last month and failed again.",
            "Moisture entering underground streetlight cable in {ward}, causing frequent post-rain blackouts.",
            "Raat ko chalna mushkil hai {landmark} road par, barish ke baad 12 poles band pade hain.",
        ],
    },
    {
        "key": "pension_bottleneck",
        "count": 175,
        "category": "Welfare & Pension",
        "department": "Social Welfare",
        "wards": ["Ward 01", "Ward 03", "Ward 05", "Ward 09", "Ward 11"],
        "secondary_wards": ["Ward 04", "Ward 07"],
        "shallow_prob": 0.82,
        "reopen_prob": 0.46,
        "open_prob": 0.24,
        "repeat_citizen_prob": 0.55,
        "templates": [
            "Old age pension delayed for {days} days; portal shows pending at document verification desk.",
            "Widow pension ruki hui hai 3 mahine se, ward office mein verification clear nahi ho rahi.",
            "Submitted Aadhaar and bank passbook twice for pension KYC, still stuck in verification queue.",
            "Buddha pension ka paisa nahi aaya, har baar bolte hain document verification pending hai.",
            "Disability pension application marked resolved without disbursement; verification officer absent.",
            "Senior citizen pension stuck at stage-2 document verification in {ward} welfare counter.",
            "Pension renewal papers verified locally yet file pending approval at central verification desk.",
            "Kagaz jama karne ke baad bhi pension status pending dikha raha hai, pichli complaint band kar di.",
        ],
    },
    {
        "key": "sewer_surge",
        "count": 210,
        "category": "Drainage & Sewerage",
        "department": "Sanitation",
        "wards": ["Ward 03", "Ward 12"],
        "secondary_wards": ["Ward 11"],
        "shallow_prob": 0.72,
        "reopen_prob": 0.39,
        "open_prob": 0.25,
        "repeat_citizen_prob": 0.42,
        "recent_surge": True,  # Sharp rising trend in last 3-4 weeks
        "templates": [
            "Sewer manhole overflowing onto {landmark} lane, foul sewage water entering ground floors.",
            "Naali aur main sewer line jam ho gayi hai {ward} mein, ganda paani sadak par beh raha hai.",
            "Backflow from blocked drainage trunk near {landmark} since metro/road digging started.",
            "Sewage backup in {ward} block C; temporary rod cleaning failed within 48 hours.",
            "Ganda naala block hai construction mitti girne se, {landmark} par chalna mushkil ho gaya.",
            "Heavy drain overflow near {landmark} market; stagnant sewage causing mosquito menace.",
            "Main sewer chamber choked in {ward}, dirty water mixing near drinking line.",
            "Bar-bar sewer jam ho raha hai {landmark} chowk par, jetting machine ki zaroorat hai.",
        ],
    },
    {
        "key": "road_potholes",
        "count": 165,
        "category": "Roads & Footpaths",
        "department": "Public Works",
        "wards": ["Ward 01", "Ward 08", "Ward 11"],
        "secondary_wards": ["Ward 02"],
        "shallow_prob": 0.62,
        "reopen_prob": 0.28,
        "open_prob": 0.20,
        "repeat_citizen_prob": 0.30,
        "templates": [
            "Deep potholes on {landmark} stretch causing two-wheeler accidents; cold-mix patch washed away.",
            "Sadak par bade gaddhe ho gaye hain {landmark} ke paas, pichle mahine bharai ki thi fir toot gayi.",
            "Broken road surface and sunken manhole cover near {landmark} creating traffic bottleneck.",
            "Patchwork done two weeks ago peeled off completely in {ward}; heavy dust and craters remain.",
            "Gaddhon ki wajah se school bus aur auto nikalna mushkil hai {ward} main road par.",
            "Damaged footpath slabs and uneven road edge near {landmark} bus stop.",
        ],
    },
    {
        "key": "voltage_tripping",
        "count": 155,
        "category": "Electricity",
        "department": "Power Distribution",
        "wards": ["Ward 08", "Ward 11"],
        "secondary_wards": ["Ward 03", "Ward 12"],
        "shallow_prob": 0.40,
        "reopen_prob": 0.18,
        "open_prob": 0.12,
        "repeat_citizen_prob": 0.22,
        "moderate_surge": True,
        "templates": [
            "Frequent voltage fluctuation between 160V and 260V during evening hours near {landmark}.",
            "Shaam 7 se 10 baje tak bijli baar-baar trip hoti hai {ward} transformer se.",
            "Distribution transformer overheating and tripping every night in {ward} residential sector.",
            "High voltage surge damaged appliances on {landmark} lane; phase imbalance not fixed.",
            "Bijli ka voltage bahut kam aa raha hai {landmark} area mein, AC aur fridge nahi chal rahe.",
            "Loose LT overhead cable sparking near {landmark} transformer pole.",
        ],
    },
    {
        "key": "civic_encroachment",
        "count": 115,
        "category": "Civic Amenities",
        "department": "Enforcement & Parks",
        "wards": ["Ward 02", "Ward 05", "Ward 09", "Ward 10"],
        "secondary_wards": ["Ward 06"],
        "shallow_prob": 0.55,
        "reopen_prob": 0.20,
        "open_prob": 0.22,
        "repeat_citizen_prob": 0.18,
        "templates": [
            "Illegal parking and vendor encroachment blocking footpath near {landmark} market.",
            "Public park swings broken and boundary gate damaged in {ward} sector park.",
            "Park mein light nahi hai aur safai nahi hoti {landmark} ke paas.",
            "Unauthorized construction debris dumped on public lane in {ward}, blocking ambulance access.",
            "Stray dog menace increasing around {landmark} residential blocks during night hours.",
            "Loudspeaker noise nuisance late night near {landmark} banquet area.",
        ],
    },
]

LANDMARKS = [
    "Gandhi Chowk",
    "Station Road",
    "Subhash Nagar",
    "Ambedkar Park",
    "Shastri Market",
    "Nehru Colony",
    "Azad Nagar",
    "Model Town",
    "Hospital Crossing",
    "Old Bus Stand",
    "Temple Lane",
    "Kisan Mandi",
]


def _pick_date_for_pattern(rng: random.Random, pattern: dict) -> datetime:
    key = pattern["key"]
    total_days = (END_DATE - START_DATE).days

    if pattern.get("recent_surge"):
        # 42% of complaints concentrated in the last 24 days to trigger a strong early-warning alert
        if rng.random() < 0.42:
            offset = rng.randint(total_days - 24, total_days)
        else:
            offset = rng.randint(0, total_days - 25)
        return START_DATE + timedelta(days=offset)

    if pattern.get("moderate_surge"):
        if rng.random() < 0.26:
            offset = rng.randint(total_days - 21, total_days)
        else:
            offset = rng.randint(0, total_days - 22)
        return START_DATE + timedelta(days=offset)

    if key == "water_pressure":
        # Cluster around 21-day pump failure cycles (+/- 2 days)
        cycle = rng.randint(0, 16)
        center = min(total_days - 2, cycle * 21 + 5)
        offset = max(0, min(total_days, center + rng.randint(-2, 2)))
        return START_DATE + timedelta(days=offset)

    if key == "garbage_weekdays":
        # 82% on Mondays (0) or Thursdays (3)
        offset = rng.randint(0, total_days)
        dt = START_DATE + timedelta(days=offset)
        if rng.random() < 0.82:
            target_wd = rng.choice(pattern["weekdays"])
            delta = (target_wd - dt.weekday()) % 7
            cand = dt + timedelta(days=delta)
            if cand <= END_DATE:
                dt = cand
            else:
                dt = dt - timedelta(days=(dt.weekday() - target_wd) % 7)
        return dt

    if key == "streetlight_rain":
        # Simulate ~18 rainy episodes across the year (more during monsoon months Jun-Sep)
        rain_days = [
            38, 64, 92, 145, 178, 192, 204, 211, 219, 226,
            234, 241, 249, 258, 267, 279, 298, 322,
        ]
        if rng.random() < 0.85:
            base = rng.choice(rain_days)
            offset = max(0, min(total_days, base + rng.randint(0, 2)))
        else:
            offset = rng.randint(0, total_days)
        return START_DATE + timedelta(days=offset)

    offset = rng.randint(0, total_days)
    return START_DATE + timedelta(days=offset)


def generate_dataset(output_path: Path, count: int = TOTAL_COMPLAINTS) -> int:
    rng = random.Random(SEED)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create pool of citizens per ward so repeat filings are realistic
    ward_citizens = {
        ward: [f"CIT-{idx:04d}" for idx in range(w_i * 60 + 1, (w_i + 1) * 60 + 1)]
        for w_i, ward in enumerate(WARD_METADATA.keys())
    }
    repeat_citizens_by_pattern = {
        p["key"]: [f"CIT-R{i:03d}" for i in range(p_i * 25 + 1, (p_i + 1) * 25 + 1)]
        for p_i, p in enumerate(PATTERNS)
    }

    rows = []
    # Track how many times each citizen filed in same pattern for repeat_count
    citizen_pattern_counts = {}

    raw_items = []
    for p in PATTERNS:
        for _ in range(p["count"]):
            dt = _pick_date_for_pattern(rng, p)
            raw_items.append((dt, p))

    # Adjust exact count if needed
    while len(raw_items) < count:
        p = rng.choice(PATTERNS)
        raw_items.append((_pick_date_for_pattern(rng, p), p))
    raw_items = raw_items[:count]

    # Sort chronologically so IDs and repeat_counts are ordered naturally
    raw_items.sort(key=lambda x: x[0])

    for idx, (dt_filed, p) in enumerate(raw_items, start=1):
        if rng.random() < 0.88:
            ward = rng.choice(p["wards"])
        else:
            ward = rng.choice(p["secondary_wards"])

        if rng.random() < p["repeat_citizen_prob"]:
            citizen_id = rng.choice(repeat_citizens_by_pattern[p["key"]])
        else:
            citizen_id = rng.choice(ward_citizens[ward])

        cp_key = (citizen_id, p["key"])
        prev_count = citizen_pattern_counts.get(cp_key, 0)
        citizen_pattern_counts[cp_key] = prev_count + 1

        weekday_name = dt_filed.strftime("%A")
        landmark = rng.choice(LANDMARKS)
        days_waiting = rng.randint(4, 18) if p["key"] != "pension_bottleneck" else rng.randint(35, 130)

        template = rng.choice(p["templates"])
        text = template.format(
            ward=ward,
            landmark=landmark,
            weekday=weekday_name,
            days=days_waiting,
        )

        # Determine status & dates
        days_since_filed = (END_DATE - dt_filed).days
        r_status = rng.random()
        if days_since_filed <= 4 and rng.random() < 0.55:
            status = "open"
        elif r_status < p["open_prob"]:
            status = "open"
        elif r_status < p["open_prob"] + p["reopen_prob"]:
            status = "reopened"
        else:
            status = "closed"

        if status == "open":
            date_closed = ""
            resolution_remark = rng.choice(["", "assigned to junior engineer", "inspection scheduled"])
        else:
            resolve_days = rng.randint(1, min(14, max(1, days_since_filed)))
            dt_closed = min(END_DATE, dt_filed + timedelta(days=resolve_days))
            date_closed = dt_closed.strftime("%Y-%m-%d")
            if status == "reopened" or rng.random() < p["shallow_prob"]:
                resolution_remark = rng.choice(SHALLOW_REMARKS)
            else:
                resolution_remark = rng.choice(THOROUGH_REMARKS)

        repeat_count = prev_count + (1 if status == "reopened" and prev_count == 0 else 0)

        rows.append(
            {
                "id": f"GRV-{idx:05d}",
                "complaint_text": text,
                "category": p["category"],
                "ward": ward,
                "department": p["department"],
                "date_filed": dt_filed.strftime("%Y-%m-%d"),
                "date_closed": date_closed,
                "status": status,
                "resolution_remark": resolution_remark,
                "citizen_id": citizen_id,
                "repeat_count": repeat_count,
            }
        )

    fieldnames = [
        "id",
        "complaint_text",
        "category",
        "ward",
        "department",
        "date_filed",
        "date_closed",
        "status",
        "resolution_remark",
        "citizen_id",
        "repeat_count",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return len(rows)


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parent.parent / "data" / "complaints_seed.csv"
    n = generate_dataset(default_out)
    print(f"Generated {n} complaints at {default_out}")

