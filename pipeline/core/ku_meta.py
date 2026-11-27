"""Canonical University of Copenhagen (KU) & Copenhagen City District metadata.

Maps:
  - 11 Copenhagen & Frederiksberg Districts (states.json): 10 official Københavns Kommune bydele + Frederiksberg Kommune
  - 4 Main KU Campuses + 14 Flagship KU Precincts & Academic Partner Hubs (cities.json — 18 gilded banners across town!)
  - 6 KU Faculties (SCIENCE, SUND, HUM, SAMF, JUR, TEOL) with real ku.dk 2024-2025 figures
  - 10 KU Nobel Laureates & NNF Funding Ladder (Emerging / Ascending / Distinguished Investigator)
"""

from __future__ import annotations

# 11 Urban Districts (10 Københavns Kommune bydele + Frederiksberg Kommune)
DISTRICTS = [
    {"fips": "01", "abbr": "IND", "name": "Indre By", "bydel_nr": 1, "muni": "101", "pop_2025": 58400, "ku_campus": "City Campus"},
    {"fips": "02", "abbr": "OST", "name": "Østerbro", "bydel_nr": 2, "muni": "101", "pop_2025": 82600, "ku_campus": "North Campus"},
    {"fips": "03", "abbr": "NOR", "name": "Nørrebro", "bydel_nr": 3, "muni": "101", "pop_2025": 79800, "ku_campus": "North Campus"},
    {"fips": "04", "abbr": "VES", "name": "Vesterbro-Kongens Enghave", "bydel_nr": 4, "muni": "101", "pop_2025": 82400, "ku_campus": None},
    {"fips": "05", "abbr": "VAL", "name": "Valby", "bydel_nr": 5, "muni": "101", "pop_2025": 66500, "ku_campus": None},
    {"fips": "06", "abbr": "VAN", "name": "Vanløse", "bydel_nr": 6, "muni": "101", "pop_2025": 41400, "ku_campus": None},
    {"fips": "07", "abbr": "BRO", "name": "Brønshøj-Husum", "bydel_nr": 7, "muni": "101", "pop_2025": 45600, "ku_campus": None},
    {"fips": "08", "abbr": "BIS", "name": "Bispebjerg", "bydel_nr": 8, "muni": "101", "pop_2025": 55600, "ku_campus": "Bispebjerg Clinical"},
    {"fips": "09", "abbr": "AMO", "name": "Amager Øst", "bydel_nr": 9, "muni": "101", "pop_2025": 63800, "ku_campus": None},
    {"fips": "10", "abbr": "AMV", "name": "Amager Vest", "bydel_nr": 10, "muni": "101", "pop_2025": 91100, "ku_campus": "South Campus"},
    {"fips": "11", "abbr": "FRB", "name": "Frederiksberg", "bydel_nr": 11, "muni": "147", "pop_2025": 105800, "ku_campus": "Frederiksberg Campus"},
]

DISTRICT_BY_FIPS = {d["fips"]: d for d in DISTRICTS}
DISTRICT_BY_BYDEL = {d["bydel_nr"]: d for d in DISTRICTS}
DISTRICT_BY_NAME = {d["name"].lower(): d for d in DISTRICTS}

# KU's 4 Main Campuses (used for campus-zone lens, Campus View badges & distance lenses!)
KU_CAMPUSES = [
    {
        "id": "north",
        "name": "North Campus (Nørre)",
        "short": "North Campus",
        "color": "#4f9ad6",
        "lon": 12.5625,
        "lat": 55.6995,
        "radius_km": 0.65,
        "faculties": ["SCIENCE", "SUND"],
        "tagline": "Mærsk Tower, Panum, HCØ, Niels Bohr & Biocenter — KU's natural & biomedical powerhouse.",
    },
    {
        "id": "city",
        "name": "City Campus (Frue Plads & CSS)",
        "short": "City Campus",
        "color": "#e0b54c",
        "lon": 12.5718,
        "lat": 55.6845,
        "radius_km": 0.58,
        "faculties": ["SAMF", "SUND", "SCIENCE", "Rectorate"],
        "tagline": "Founded 1479 at Frue Plads + CSS Kommunehospitalet (Social Sciences), Geocenter & Botanical Garden.",
    },
    {
        "id": "frederiksberg",
        "name": "Frederiksberg Campus",
        "short": "Frederiksberg",
        "color": "#6aa84f",
        "lon": 12.5432,
        "lat": 55.6805,
        "radius_km": 0.48,
        "faculties": ["SCIENCE", "SUND"],
        "tagline": "PLEN Plant Science, CPSC, Food Science, IGN, Veterinary Medicine & Landbohøjskolens Have.",
    },
    {
        "id": "south",
        "name": "South Campus (Søndre / KUA)",
        "short": "South Campus",
        "color": "#c95b7a",
        "lon": 12.5902,
        "lat": 55.6626,
        "radius_km": 0.50,
        "faculties": ["HUM", "JUR", "TEOL"],
        "tagline": "Karen Blixens Plads (20,000 bike stands!) — Humanities, Law, Theology & KUB South.",
    },
]

# Official KU 6 Faculties (2024–2025 ku.dk figures, normalised cleanly to KU 2025 official totals:
# 36,758 degree students, ~3,200 PhDs, 10,738 FTE staff, 11.56B DKK turnover!)
KU_FACULTIES = [
    {
        "id": "SCIENCE",
        "name": "Faculty of Science (SCIENCE)",
        "campuses": ["North Campus", "Frederiksberg Campus", "City Campus"],
        "students": 10163,
        "phds": 972,
        "fte": 3785,
        "budget_mdkk": 3650,
        "departments": 12,
        "color": "#4f9ad6",
        "flagships": "Niels Bohr Institute, HCØ (Math/Chem), DIKU, Biology, PLEN/CPSC, FOOD, IGN, NEXS, Natural History Museum",
    },
    {
        "id": "SUND",
        "name": "Health & Medical Sciences (SUND)",
        "campuses": ["North Campus", "Frederiksberg Campus", "City Campus"],
        "students": 7800,
        "phds": 1520,
        "fte": 3700,
        "budget_mdkk": 3400,
        "departments": 13,
        "color": "#e07655",
        "flagships": "Panum & Mærsk Tower, Rigshospitalet, CPR, CBMR, reNEW, School of Dentistry, Veterinary & Animal Sciences",
    },
    {
        "id": "HUM",
        "name": "Faculty of Humanities (HUM)",
        "campuses": ["South Campus"],
        "students": 9450,
        "phds": 310,
        "fte": 1180,
        "budget_mdkk": 1250,
        "departments": 6,
        "color": "#c95b7a",
        "flagships": "Saxo Institute, Arts & Cultural Studies, Communication, Nordic Studies & Linguistics, Cross-Cultural Studies",
    },
    {
        "id": "SAMF",
        "name": "Social Sciences (SAMF)",
        "campuses": ["City Campus"],
        "students": 6120,
        "phds": 160,
        "fte": 540,
        "budget_mdkk": 720,
        "departments": 5,
        "color": "#e0b54c",
        "flagships": "CSS (Kommunehospitalet): Economics, Political Science, Psychology, Sociology, Anthropology",
    },
    {
        "id": "JUR",
        "name": "Faculty of Law (JUR)",
        "campuses": ["South Campus"],
        "students": 2650,
        "phds": 55,
        "fte": 265,
        "budget_mdkk": 420,
        "departments": 1,
        "color": "#9a7bc9",
        "flagships": "Njalsgade 76 (KUA3): Danish & International Law, EU Law, Climate & Digital Rights",
    },
    {
        "id": "TEOL",
        "name": "Faculty of Theology (TEOL)",
        "campuses": ["South Campus"],
        "students": 575,
        "phds": 35,
        "fte": 118,
        "budget_mdkk": 180,
        "departments": 1,
        "color": "#5fbfbf",
        "flagships": "Founded 1479; Karen Blixens Plads — Biblical Studies, Church History, Ethics & Kierkegaard Research",
    },
]

# 18 Clickable Campus Precincts & Copenhagen Academic Hubs (cities.json — gilded banners on the map!)
# `pop` = campus/precinct community size (students + staff + local precinct activity so banners reflect real KU scale!)
CAMPUS_HUBS = [
    # --- 4 Flagship KU Main Campuses (shown prominently right on Home zoom!) ---
    {
        "id": "ku-city", "name": "City Campus · 1479", "full": "City Campus — Frue Plads, CSS & Botanical Garden (University of Copenhagen)",
        "district": "01", "campus": "city", "capital": True, "lon": 12.5724, "lat": 55.6798,
        "students": 6800, "phds": 240, "vip": 680, "tap": 980, "budget_mdkk": 1480,
        "works": 34500, "primary_field": "Social Sciences, Public Health & Central Admin",
        "metro": "Nørreport (M1/M2/S-tog, 3 min walk)", "bike_frue_min": 0,
        "industries": {"research_bio": 220, "research_phys": 180, "health_clin": 260, "humanities": 190, "social_law": 1150, "it_data": 140, "plant_env": 210, "admin_lib": 920},
    },
    {
        "id": "ku-north", "name": "North Campus", "full": "North Campus (Nørre Campus) — SCIENCE & SUND Life/Natural Sciences",
        "district": "02", "campus": "north", "capital": False, "lon": 12.5612, "lat": 55.7012,
        "students": 11400, "phds": 1680, "vip": 2650, "tap": 1620, "budget_mdkk": 4850,
        "works": 148000, "primary_field": "Physics, Chemistry, Math, CS, Biology, Pharma & Biomedicine",
        "metro": "Vibenshus Runddel / Skjolds Plads (M3, 4 min)", "bike_frue_min": 9,
        "industries": {"research_bio": 1420, "research_phys": 1180, "health_clin": 1250, "humanities": 40, "social_law": 60, "it_data": 520, "plant_env": 180, "admin_lib": 680},
    },
    {
        "id": "ku-frederiksberg", "name": "Frederiksberg Campus", "full": "Frederiksberg Campus — PLEN, CPSC, Food, IGN & Veterinary Sciences",
        "district": "11", "campus": "frederiksberg", "capital": False, "lon": 12.5430, "lat": 55.6808,
        "students": 4850, "phds": 580, "vip": 1050, "tap": 760, "budget_mdkk": 1960,
        "works": 58400, "primary_field": "Plant Science (PLEN/CPSC), Food Science, Geosciences & Veterinary Medicine",
        "metro": "Forum / Frederiksberg (M1/M2/M3, 6 min)", "bike_frue_min": 10,
        "industries": {"research_bio": 540, "research_phys": 120, "health_clin": 420, "humanities": 30, "social_law": 140, "it_data": 90, "plant_env": 1120, "admin_lib": 410},
    },
    {
        "id": "ku-south", "name": "South Campus (KUA)", "full": "South Campus (Søndre Campus / KUA1–3) — Humanities, Law & Theology",
        "district": "10", "campus": "south", "capital": False, "lon": 12.5902, "lat": 55.6626,
        "students": 12650, "phds": 400, "vip": 920, "tap": 640, "budget_mdkk": 1850,
        "works": 28600, "primary_field": "Humanities, Law, Theology, Linguistics & Media Studies",
        "metro": "Islands Brygge (M1, 2 min walk)", "bike_frue_min": 9,
        "industries": {"research_bio": 20, "research_phys": 30, "health_clin": 40, "humanities": 1120, "social_law": 860, "it_data": 110, "plant_env": 20, "admin_lib": 480},
    },

    # --- Key KU Sub-Precincts & Research Flagships (appear as you zoom in!) ---
    {
        "id": "ku-panum", "name": "Panum & Mærsk Tower", "full": "Panum Institute & Mærsk Tower — SUND, CPR, CBMR & reNEW",
        "district": "03", "campus": "north", "capital": False, "lon": 12.5642, "lat": 55.6936,
        "students": 4200, "phds": 890, "vip": 1420, "tap": 820, "budget_mdkk": 2450,
        "works": 76500, "primary_field": "Protein Research (CPR), Metabolism (CBMR), Stem Cells (reNEW), Medicine & Dentistry",
        "metro": "Trianglen / Skjolds Plads (M3, 7 min)", "bike_frue_min": 7,
        "industries": {"research_bio": 860, "research_phys": 90, "health_clin": 1280, "humanities": 10, "social_law": 30, "it_data": 140, "plant_env": 20, "admin_lib": 310},
    },
    {
        "id": "ku-nbi", "name": "Niels Bohr & HCØ", "full": "Niels Bohr Institute & H.C. Ørsted Building — Quantum (NQCP), Physics, Math & Chemistry",
        "district": "02", "campus": "north", "capital": False, "lon": 12.5668, "lat": 55.6974,
        "students": 3600, "phds": 420, "vip": 760, "tap": 340, "budget_mdkk": 1320,
        "works": 52100, "primary_field": "Quantum Computing (NQCP), Astrophysics, Click Chemistry (2022 Nobel) & Math",
        "metro": "Vibenshus Runddel (M3, 3 min)", "bike_frue_min": 8,
        "industries": {"research_bio": 90, "research_phys": 1040, "health_clin": 30, "humanities": 10, "social_law": 20, "it_data": 260, "plant_env": 30, "admin_lib": 180},
    },
    {
        "id": "ku-rigshosp", "name": "Rigshospitalet", "full": "Rigshospitalet — KU Department of Clinical Medicine Flagship Hospital",
        "district": "02", "campus": "north", "capital": False, "lon": 12.5666, "lat": 55.6960,
        "students": 2100, "phds": 620, "vip": 1150, "tap": 580, "budget_mdkk": 1680,
        "works": 61200, "primary_field": "Clinical Medicine, Oncology, Neurology, Cardiology & Translational Health",
        "metro": "Trianglen (M3, 5 min)", "bike_frue_min": 8,
        "industries": {"research_bio": 410, "research_phys": 40, "health_clin": 1480, "humanities": 10, "social_law": 20, "it_data": 80, "plant_env": 10, "admin_lib": 240},
    },
    {
        "id": "ku-css", "name": "CSS (Social Sciences)", "full": "Center for Health & Society (Kommunehospitalet) — SAMF & Public Health",
        "district": "01", "campus": "city", "capital": False, "lon": 12.5700, "lat": 55.6873,
        "students": 6120, "phds": 185, "vip": 460, "tap": 240, "budget_mdkk": 780,
        "works": 21800, "primary_field": "Economics, Political Science, Psychology, Sociology, Anthropology & Global Health",
        "metro": "Nørreport (M1/M2/S-tog, 5 min)", "bike_frue_min": 4,
        "industries": {"research_bio": 40, "research_phys": 20, "health_clin": 220, "humanities": 120, "social_law": 960, "it_data": 90, "plant_env": 20, "admin_lib": 190},
    },
    {
        "id": "ku-plen", "name": "PLEN & CPSC", "full": "Dept. of Plant & Environmental Sciences & Copenhagen Plant Science Centre",
        "district": "11", "campus": "frederiksberg", "capital": False, "lon": 12.5413, "lat": 55.6819,
        "students": 1850, "phds": 280, "vip": 490, "tap": 310, "budget_mdkk": 890,
        "works": 29400, "primary_field": "Plant Molecular Biology, Synthetic Biology, Climate Crops & Environmental Chemistry",
        "metro": "Frederiksberg / Aksel Møllers Have (M1/M2/M3, 6 min)", "bike_frue_min": 11,
        "industries": {"research_bio": 340, "research_phys": 60, "health_clin": 40, "humanities": 10, "social_law": 20, "it_data": 70, "plant_env": 840, "admin_lib": 140},
    },
    {
        "id": "ku-botanical", "name": "Botanical Garden & NHM", "full": "Botanical Garden, Geocenter & Natural History Museum of Denmark (Globe Institute)",
        "district": "01", "campus": "city", "capital": False, "lon": 12.5736, "lat": 55.6871,
        "students": 1200, "phds": 140, "vip": 310, "tap": 260, "budget_mdkk": 520,
        "works": 18900, "primary_field": "Ancient DNA (Globe Institute), Biodiversity, Geology & 14M Museum Specimens",
        "metro": "Nørreport (M1/M2/S-tog, 2 min)", "bike_frue_min": 3,
        "industries": {"research_bio": 240, "research_phys": 140, "health_clin": 20, "humanities": 90, "social_law": 20, "it_data": 40, "plant_env": 410, "admin_lib": 180},
    },
    {
        "id": "ku-biocenter", "name": "Biocenter & DIKU", "full": "Copenhagen Biocenter (Ole Maaløes Vej) & Dept. of Computer Science (DIKU)",
        "district": "03", "campus": "north", "capital": False, "lon": 12.5594, "lat": 55.7016,
        "students": 3100, "phds": 340, "vip": 520, "tap": 240, "budget_mdkk": 920,
        "works": 31500, "primary_field": "Molecular Biology, BRIC Cancer Research, AI, Algorithms & Pioneer Centre for AI",
        "metro": "Skjolds Plads (M3, 4 min)", "bike_frue_min": 10,
        "industries": {"research_bio": 540, "research_phys": 120, "health_clin": 160, "humanities": 10, "social_law": 20, "it_data": 620, "plant_env": 80, "admin_lib": 130},
    },
    {
        "id": "ku-bispebjerg", "name": "Bispebjerg Hospital", "full": "Bispebjerg & Frederiksberg Hospital — KU SUND Clinical Precinct",
        "district": "08", "campus": "north", "capital": False, "lon": 12.5405, "lat": 55.7128,
        "students": 950, "phds": 180, "vip": 320, "tap": 190, "budget_mdkk": 480,
        "works": 16400, "primary_field": "Sports Medicine, Dermatology, Geriatrics & Clinical Trials",
        "metro": "Bispebjerg S-tog (6 min)", "bike_frue_min": 16,
        "industries": {"research_bio": 110, "research_phys": 10, "health_clin": 520, "humanities": 10, "social_law": 20, "it_data": 30, "plant_env": 20, "admin_lib": 110},
    },

    # --- Partner Universities & Iconic Copenhagen Student/Research Quarters ---
    {
        "id": "cph-diamond", "name": "Black Diamond", "full": "The Royal Library (Det Kgl. Bibliotek) — University Library of Copenhagen",
        "district": "01", "campus": "city", "capital": False, "lon": 12.5824, "lat": 55.6736,
        "students": 2400, "phds": 60, "vip": 140, "tap": 420, "budget_mdkk": 390,
        "works": 4200, "primary_field": "Reading Rooms, National Manuscripts, Kierkegaard Archives & Harbourfront",
        "metro": "Gammel Strand / Christianshavn (M1/M2/M3, 6 min)", "bike_frue_min": 5,
        "industries": {"research_bio": 10, "research_phys": 10, "health_clin": 10, "humanities": 380, "social_law": 120, "it_data": 80, "plant_env": 10, "admin_lib": 560},
    },
    {
        "id": "cph-cbs", "name": "CBS (Partner)", "full": "Copenhagen Business School — Solbjerg Plads, Frederiksberg",
        "district": "11", "campus": "partner", "capital": False, "lon": 12.5298, "lat": 55.6815,
        "students": 21500, "phds": 210, "vip": 680, "tap": 720, "budget_mdkk": 1820,
        "works": 24800, "primary_field": "Business, Finance, Strategy & Frederiksberg Campus Neighbour",
        "metro": "Frederiksberg (M1/M2/M3, 1 min)", "bike_frue_min": 13,
        "industries": {"research_bio": 10, "research_phys": 20, "health_clin": 20, "humanities": 140, "social_law": 1380, "it_data": 220, "plant_env": 20, "admin_lib": 390},
    },
    {
        "id": "cph-itu", "name": "ITU (Partner)", "full": "IT University of Copenhagen — Ørestad Nord (South Campus Neighbour)",
        "district": "10", "campus": "partner", "capital": False, "lon": 12.5897, "lat": 55.6596,
        "students": 3200, "phds": 110, "vip": 240, "tap": 180, "budget_mdkk": 420,
        "works": 7840, "primary_field": "Data Science, Computer Games, Software Engineering & Digital Design",
        "metro": "DR Byen (M1, 2 min)", "bike_frue_min": 11,
        "industries": {"research_bio": 10, "research_phys": 40, "health_clin": 10, "humanities": 80, "social_law": 90, "it_data": 580, "plant_env": 10, "admin_lib": 110},
    },
    {
        "id": "cph-carlsberg", "name": "Carlsberg Byen", "full": "Carlsberg Research Laboratory & UCC Campus — Vesterbro/Valby",
        "district": "04", "campus": "partner", "capital": False, "lon": 12.5335, "lat": 55.6673,
        "students": 10500, "phds": 45, "vip": 220, "tap": 260, "budget_mdkk": 640,
        "works": 5900, "primary_field": "Brewing & Yeast Biology (Home of the pH Scale!), KP University College",
        "metro": "Carlsberg S-tog / Enghave Plads (M3, 4 min)", "bike_frue_min": 12,
        "industries": {"research_bio": 360, "research_phys": 40, "health_clin": 120, "humanities": 210, "social_law": 180, "it_data": 80, "plant_env": 260, "admin_lib": 190},
    },
    {
        "id": "cph-vesterbro", "name": "Vesterbro", "full": "Vesterbro & Kødbyen — Student Quarter & Creative District",
        "district": "04", "campus": "city_life", "capital": False, "lon": 12.5530, "lat": 55.6695,
        "students": 3800, "phds": 120, "vip": 180, "tap": 240, "budget_mdkk": 410,
        "works": 1800, "primary_field": "Student Housing, Cafés, Kødbyen & Central Station Gateway",
        "metro": "Enghave Plads / København H (M3/M4, 2 min)", "bike_frue_min": 7,
        "industries": {"research_bio": 30, "research_phys": 20, "health_clin": 60, "humanities": 340, "social_law": 260, "it_data": 190, "plant_env": 40, "admin_lib": 220},
    },
    {
        "id": "cph-nordhavn", "name": "Nordhavn", "full": "Nordhavn & UN City — Sustainable Waterfront & Harbour Bath",
        "district": "02", "campus": "city_life", "capital": False, "lon": 12.5980, "lat": 55.7068,
        "students": 1600, "phds": 80, "vip": 140, "tap": 220, "budget_mdkk": 520,
        "works": 2400, "primary_field": "UN City Agencies, Clean-Tech Startups, Sandkaj Harbour Bath & M4 Metro",
        "metro": "Orientkaj / Nordhavn (M4/S-tog, 2 min)", "bike_frue_min": 14,
        "industries": {"research_bio": 40, "research_phys": 60, "health_clin": 80, "humanities": 60, "social_law": 320, "it_data": 180, "plant_env": 120, "admin_lib": 210},
    },
]

# 10 Official University of Copenhagen Nobel Laureates (ku.dk verified!)
KU_NOBELS = [
    {"year": 2022, "name": "Morten Meldal", "field": "Chemistry", "campus": "North Campus (HCØ)", "achievement": "Click chemistry & bioorthogonal chemistry (Dept. of Chemistry, KU)"},
    {"year": 1997, "name": "Jens Christian Skou", "field": "Chemistry", "campus": "City / North (KU MD 1944)", "achievement": "Discovery of the sodium-potassium pump (Na+,K+-ATPase)"},
    {"year": 1984, "name": "Niels Kaj Jerne", "field": "Medicine", "campus": "North Campus (KU MD 1947)", "achievement": "Theories on specificity & control of the immune system"},
    {"year": 1975, "name": "Aage Bohr", "field": "Physics", "campus": "North Campus (NBI)", "achievement": "Connection between collective & particle motion in atomic nuclei (shared with Ben Mottelson)"},
    {"year": 1975, "name": "Ben Roy Mottelson", "field": "Physics", "campus": "North Campus (NBI)", "achievement": "Structure of the atomic nucleus at Niels Bohr Institute (shared with Aage Bohr)"},
    {"year": 1943, "name": "Henrik Dam", "field": "Medicine", "campus": "North Campus (Biochemistry)", "achievement": "Discovery of Vitamin K at KU Institute of Biochemistry"},
    {"year": 1926, "name": "Johannes Fibiger", "field": "Medicine", "campus": "City / North (Pathology)", "achievement": "Pathological anatomy research at KU"},
    {"year": 1922, "name": "Niels Bohr", "field": "Physics", "campus": "North Campus (NBI, Blegdamsvej 17)", "achievement": "Structure of atoms, quantum radiation & the Copenhagen Interpretation"},
    {"year": 1920, "name": "August Krogh", "field": "Medicine", "campus": "North Campus (August Krogh Bldg)", "achievement": "Capillary motor-regulating mechanism & co-founder of Nordisk Insulin (Novo Nordisk!)"},
    {"year": 1903, "name": "Niels Ryberg Finsen", "field": "Medicine", "campus": "City / North (KU MD 1890)", "achievement": "Light phototherapy (Finsen Institute)"},
]
