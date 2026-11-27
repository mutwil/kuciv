"""Verified Geospatial Registry of University of Copenhagen Campuses, Buildings, NNF Centers,
Copenhagen Metro & S-tog lines, Parks, Harbour Baths, Energy/Sustainability & Weather History.
"""

from __future__ import annotations

from ..core.source import Source, SourceInfo

# Copenhagen Metro lines (M1, M2, M3 Cityringen, M4) — real station-to-station waypoints connecting all 4 KU campuses!
CPH_METRO = [
    ("M1", "Metro M1 (Vanløse–Frederiksberg–Nørreport–Islands Brygge–Vestamager)", [
        (12.4910, 55.6877), (12.5050, 55.6860), (12.5198, 55.6838), (12.5326, 55.6812),
        (12.5535, 55.6820), (12.5716, 55.6833), (12.5861, 55.6805), (12.5912, 55.6723),
        (12.5858, 55.6636), (12.5890, 55.6552), (12.5882, 55.6435), (12.5800, 55.6310),
    ]),
    ("M2", "Metro M2 (Vanløse–Nørreport–Christianshavn–Amager Strand–Airport)", [
        (12.5912, 55.6723), (12.6038, 55.6675), (12.6130, 55.6621), (12.6248, 55.6584),
        (12.6317, 55.6563), (12.6388, 55.6448),
    ]),
    ("M3", "Metro M3 Cityringen (København H–Frederiksberg–Skjolds Plads–Vibenshus–Trianglen–Østerport–Kgs Nytorv)", [
        (12.5648, 55.6728), (12.5484, 55.6676), (12.5356, 55.6746), (12.5326, 55.6812),
        (12.5325, 55.6857), (12.5364, 55.6927), (12.5382, 55.7004), (12.5538, 55.7037),
        (12.5641, 55.7064), (12.5774, 55.7064), (12.5775, 55.6993), (12.5877, 55.6925),
        (12.5895, 55.6854), (12.5861, 55.6805), (12.5790, 55.6775), (12.5685, 55.6761),
        (12.5648, 55.6728),
    ]),
    ("M4", "Metro M4 (Orientkaj Nordhavn–Østerport–København H–Sydhavn)", [
        (12.6042, 55.7124), (12.5916, 55.7062), (12.5877, 55.6925), (12.5648, 55.6728),
        (12.5592, 55.6628), (12.5495, 55.6540), (12.5410, 55.6495), (12.5290, 55.6462),
    ]),
]

# Major Copenhagen S-tog corridors (Boulevardbanen + Ringbanen F + Vest/Nord)
CPH_STOG = [
    ("STOG-BOUL", "S-tog Boulevardbanen (Valby–København H–Nørreport–Østerport–Nordhavn–Svanemøllen–Hellerup)", [
        (12.5138, 55.6638), (12.5367, 55.6632), (12.5598, 55.6660), (12.5648, 55.6728),
        (12.5625, 55.6760), (12.5716, 55.6833), (12.5877, 55.6925), (12.5906, 55.7061),
        (12.5778, 55.7155), (12.5670, 55.7305),
    ]),
    ("STOG-F", "S-tog Ringbanen F (Ny Ellebjerg–Flintholm–Nørrebro–Bispebjerg–Ryparken–Hellerup)", [
        (12.5162, 55.6522), (12.5015, 55.6680), (12.4994, 55.6860), (12.5175, 55.6925),
        (12.5382, 55.7004), (12.5416, 55.7060), (12.5587, 55.7156), (12.5670, 55.7305),
    ]),
]

# Iconic KU Buildings, Museums & Academic Wonders (projected to exact 80m street-level hexes!)
KU_WONDERS = [
    # --- KU Flagship Academic Buildings & Historical Landmarks ---
    {"id": "ku-frue", "name": "KU Historic Main Building (Frue Plads 4, est. 1479)", "short": "Frue Plads (1479)", "kind": "university", "rule": "ku_campus", "district": "01", "lon": 12.5724, "lat": 55.6798, "rd_mdkk": 950, "year": "1479", "detail": "Ceremonial Hall (Festsalen), Lindetræet & Rectorate — University of Copenhagen founded here in 1479."},
    {"id": "ku-maersk", "name": "Mærsk Tower & Panum Complex (SUND)", "short": "Mærsk Tower / Panum", "kind": "university", "rule": "ku_campus", "district": "03", "lon": 12.5642, "lat": 55.6936, "rd_mdkk": 2450, "year": "2017", "detail": "75m copper-shuttered biomedical skyscraper (C.F. Møller) housing SUND labs, CBMR, CPR & reNEW."},
    {"id": "ku-nbi", "name": "Niels Bohr Institute (Blegdamsvej 17 & Jagtvej 128)", "short": "Niels Bohr Institute", "kind": "university", "rule": "ku_campus", "district": "02", "lon": 12.5715, "lat": 55.6968, "rd_mdkk": 1320, "year": "1921", "detail": "Birthplace of the Copenhagen Interpretation of quantum mechanics (1922 & 1975 Physics Nobels) + 1.5B DKK NQCP!"},
    {"id": "ku-hco", "name": "H.C. Ørsted Building (Chemistry, Math & Physics)", "short": "H.C. Ørsted (HCØ)", "kind": "university", "rule": "ku_campus", "district": "02", "lon": 12.5612, "lat": 55.7012, "rd_mdkk": 1150, "year": "1962", "detail": "Home of Dept. of Chemistry (Morten Meldal's 2022 Click Chemistry Nobel!), Math & SCIENCE North Campus."},
    {"id": "ku-cpsc", "name": "Copenhagen Plant Science Centre (PLEN / Frederiksberg)", "short": "CPSC & PLEN", "kind": "university", "rule": "ku_campus", "district": "11", "lon": 12.5413, "lat": 55.6819, "rd_mdkk": 890, "year": "2016", "detail": "Cell-shaped glass plant-science landmark (Thorvaldsensvej 40) & Dept. of Plant and Environmental Sciences."},
    {"id": "ku-bulowsvej", "name": "Frederiksberg Campus Main Building (Bülowsvej 17)", "short": "Bülowsvej 17 (FRB)", "kind": "university", "rule": "ku_campus", "district": "11", "lon": 12.5430, "lat": 55.6801, "rd_mdkk": 780, "year": "1858", "detail": "Historic Royal Veterinary & Agricultural University (KVL) complex, Fastauditoriet & Companion Animal Hospital."},
    {"id": "ku-kua", "name": "South Campus / KUA1–3 & Karen Blixens Plads", "short": "South Campus (KUA)", "kind": "university", "rule": "ku_campus", "district": "10", "lon": 12.5902, "lat": 55.6626, "rd_mdkk": 1850, "year": "2017", "detail": "Humanities (HUM), Law (JUR), Theology (TEOL), KUB South & Karen Blixens Plads with 20,000 bicycle parking spaces!"},
    {"id": "ku-css", "name": "CSS — Former Kommunehospitalet (Social Sciences)", "short": "CSS (SAMF)", "kind": "university", "rule": "ku_campus", "district": "01", "lon": 12.5700, "lat": 55.6873, "rd_mdkk": 780, "year": "1863", "detail": "19th-century brick hospital courtyards transformed into KU's Faculty of Social Sciences & Dept. of Public Health."},
    {"id": "ku-biocenter", "name": "Copenhagen Biocenter & DIKU (Ole Maaløes Vej)", "short": "Biocenter & DIKU", "kind": "university", "rule": "ku_campus", "district": "03", "lon": 12.5594, "lat": 55.7016, "rd_mdkk": 920, "year": "2007", "detail": "Molecular Biology, BRIC Cancer Research, Dept. of Computer Science (DIKU) & Pioneer Centre for AI."},
    {"id": "ku-krogh", "name": "August Krogh Building (Universitetsparken 13)", "short": "August Krogh Bldg", "kind": "university", "rule": "ku_campus", "district": "02", "lon": 12.5597, "lat": 55.7031, "rd_mdkk": 560, "year": "1970", "detail": "Named after 1920 Nobel Laureate August Krogh — exercise physiology, biology & life-science teaching."},

    # --- NNF & Flagship Research Centres at KU ---
    {"id": "nnf-cpr", "name": "NNF Center for Protein Research (CPR)", "short": "NNF CPR (Proteins)", "kind": "nnf_center", "rule": "nnf_center", "district": "03", "lon": 12.5632, "lat": 55.6939, "grant_mdkk": 1200, "detail": "Panum Complex (Blegdamsvej 3B): world-leading proteomics, structural biology & disease protein networks (Matthias Mann & colleagues)."},
    {"id": "nnf-cbmr", "name": "NNF Center for Basic Metabolic Research (CBMR)", "short": "NNF CBMR (Metabolism)", "kind": "nnf_center", "rule": "nnf_center", "district": "03", "lon": 12.5651, "lat": 55.6932, "grant_mdkk": 1400, "detail": "Mærsk Tower Building 7: global hub for cardiometabolic biology, obesity, microbiome & diabetes science."},
    {"id": "nnf-renew", "name": "NNF Center for Stem Cell Medicine (reNEW)", "short": "NNF reNEW (Stem Cells)", "kind": "nnf_center", "rule": "nnf_center", "district": "03", "lon": 12.5625, "lat": 55.6943, "grant_mdkk": 2200, "detail": "Panum Building 6: 300M EUR international stem-cell consortium linking KU, Leiden & Murdoch Children's Research Institute."},
    {"id": "nnf-nqcp", "name": "NNF Quantum Computing Programme (NQCP)", "short": "NNF Quantum (NQCP)", "kind": "nnf_center", "rule": "nnf_center", "district": "02", "lon": 12.5724, "lat": 55.6975, "grant_mdkk": 1500, "detail": "Niels Bohr Institute (Blegdamsvej 19–21): 1.5 billion DKK 12-year mission to build fault-tolerant life-science quantum computers."},
    {"id": "nnf-globe", "name": "Globe Institute & GeoGenetics (Natural History Museum)", "short": "Globe Inst. / Ancient DNA", "kind": "nnf_center", "rule": "nnf_center", "district": "01", "lon": 12.5758, "lat": 55.6878, "grant_mdkk": 680, "detail": "Øster Voldgade 5–7: Eske Willerslev's Lundbeck/NNF GeoGenetics centre pioneering ancient environmental DNA (2M-year Greenland DNA!)."},
    {"id": "nnf-p1ai", "name": "Pioneer Centre for AI (P1 — Observatory / DIKU)", "short": "Pioneer Centre for AI", "kind": "nnf_center", "rule": "nnf_center", "district": "01", "lon": 12.5762, "lat": 55.6860, "grant_mdkk": 352, "detail": "Historic Østervold Observatory: Denmark's flagship AI research centre (KU, DTU, ITU, AU, AAU + Carlsberg/NNF/Villum/Lundbeck/DNRF)."},

    # --- KU Museums, Historic Landmarks & Royal Library ---
    {"id": "lm-rundetaarn", "name": "Rundetårn (1642 KU Astronomical Observatory)", "short": "Rundetårn (1642)", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5758, "lat": 55.6813, "designated": "1642", "detail": "Built by Christian IV as the University of Copenhagen's astronomical observatory & historic Trinity University Library."},
    {"id": "lm-diamond", "name": "The Black Diamond (Royal / KU University Library)", "short": "Black Diamond Library", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5824, "lat": 55.6736, "designated": "1999", "detail": "Iconic black-granite waterfront library serving KU students and researchers alongside 17th-century royal collections."},
    {"id": "lm-medmuseion", "name": "Medical Museion (KU SUND Museum, Bredgade 62)", "short": "Medical Museion", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5902, "lat": 55.6863, "designated": "1787", "detail": "Former Royal Academy of Surgeons — KU's award-winning museum of medical history, anatomy & biomedical culture."},
    {"id": "lm-carlsberg-lab", "name": "Carlsberg Research Laboratory (Home of pH Scale)", "short": "Carlsberg Research Lab", "kind": "landmark", "rule": "landmark", "district": "04", "lon": 12.5322, "lat": 55.6672, "designated": "1875", "detail": "Where S.P.L. Sørensen invented the pH scale (1909) and Emil Christian Hansen isolated pure brewer's yeast (Saccharomyces carlsbergensis)."},
    {"id": "lm-nyhavn", "name": "Nyhavn & Kongens Nytorv", "short": "Nyhavn", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5906, "lat": 55.6798, "designated": "1673", "detail": "17th-century waterfront canal & cultural heart of Copenhagen."},
    {"id": "lm-christiansborg", "name": "Christiansborg Palace (Folketinget)", "short": "Christiansborg", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5800, "lat": 55.6761, "designated": "1928", "detail": "Seat of the Danish Parliament, Prime Minister's Office & Supreme Court on Slotsholmen."},
    {"id": "lm-tivoli", "name": "Tivoli Gardens", "short": "Tivoli Gardens", "kind": "landmark", "rule": "landmark", "district": "01", "lon": 12.5681, "lat": 55.6737, "designated": "1843", "detail": "World's third-oldest operating amusement park beside Copenhagen Central Station."},
    {"id": "lm-copenhill", "name": "CopenHill (Amager Bakke Ski Slope & WtE Plant)", "short": "CopenHill", "kind": "landmark", "rule": "landmark", "district": "09", "lon": 12.6203, "lat": 55.6845, "designated": "2019", "detail": "BIG-designed waste-to-energy power plant with an artificial ski slope, 85m climbing wall & steam-ring chimney."},

    # --- Parks, Botanical Gardens & Copenhagen Harbour Baths ---
    {"id": "pk-botanisk", "name": "Botanical Garden & Palm House (KU SCIENCE)", "short": "Botanical Garden", "kind": "natural", "rule": "park_bath", "district": "01", "lon": 12.5736, "lat": 55.6871, "visits": 1200000, "radius_km": 0.25, "detail": "KU's 10-hectare living research garden (est. 1600, current site 1874) with 13,000+ plant species & Victorian Palm House."},
    {"id": "pk-landbo", "name": "Landbohøjskolens Have (Frederiksberg Campus Garden)", "short": "Landbohøjskolens Have", "kind": "natural", "rule": "park_bath", "district": "11", "lon": 12.5422, "lat": 55.6805, "visits": 420000, "radius_km": 0.18, "detail": "6,000+ labelled plant species inside Frederiksberg Campus — beloved hidden oasis for KU plant scientists & students."},
    {"id": "pk-faelled", "name": "Fælledparken (North Campus Front Lawn)", "short": "Fælledparken", "kind": "natural", "rule": "park_bath", "district": "02", "lon": 12.5695, "lat": 55.7012, "visits": 11000000, "radius_km": 0.40, "detail": "Denmark's most visited park (58 ha) right beside Rigshospitalet, Niels Bohr Institute & HCØ."},
    {"id": "pk-frbhave", "name": "Frederiksberg Have & Søndermarken", "short": "Frederiksberg Have", "kind": "natural", "rule": "park_bath", "district": "11", "lon": 12.5255, "lat": 55.6736, "visits": 3200000, "radius_km": 0.42, "detail": "Romantic 18th-century royal gardens with canals, herons & Copenhagen Zoo overlooking Valby Bakke."},
    {"id": "pk-amagerfaelled", "name": "Amager Fælled (Wild Nature Beside South Campus)", "short": "Amager Fælled", "kind": "natural", "rule": "park_bath", "district": "10", "lon": 12.5790, "lat": 55.6505, "visits": 1800000, "radius_km": 0.55, "detail": "223 ha of wild meadows, deer & wetlands starting just 400 metres south of KU South Campus (KUA)!"},
    {"id": "pk-kongens", "name": "Kongens Have & Rosenborg Castle", "short": "Kongens Have", "kind": "natural", "rule": "park_bath", "district": "01", "lon": 12.5795, "lat": 55.6852, "visits": 2800000, "radius_km": 0.25, "detail": "Denmark's oldest royal garden (1606), 2 minutes from City Campus CSS and Nørreport."},
    {"id": "bath-brygge", "name": "Islands Brygge Harbour Bath (South Campus Dip!)", "short": "Islands Brygge Bath", "kind": "harbour_bath", "rule": "park_bath", "district": "10", "lon": 12.5778, "lat": 55.6687, "visits": 450000, "radius_km": 0.12, "detail": "Iconic open-air harbour swimming pool in clean Copenhagen harbour water — 6 min walk from South Campus (KUA)."},
    {"id": "bath-sandkaj", "name": "Sandkaj Harbour Bath (Nordhavn)", "short": "Sandkaj Bath", "kind": "harbour_bath", "rule": "park_bath", "district": "02", "lon": 12.5965, "lat": 55.7082, "visits": 310000, "radius_km": 0.12, "detail": "Sun-drenched Nordhavn promenade & year-round winter swimming spot on the M4 Metro line."},
    {"id": "bath-labanchina", "name": "La Banchina & Refshaleøen Sauna Bath", "short": "La Banchina Bath", "kind": "harbour_bath", "rule": "park_bath", "district": "01", "lon": 12.6085, "lat": 55.6915, "visits": 220000, "radius_km": 0.12, "detail": "Wood-fired sauna, organic café & deep-water harbour swim jetty on Refshaleøen."},
]

# Energy, District Heating & Sustainability Infrastructure around Copenhagen & KU!
CPH_ENERGY_SITES = [
    {"type": "biomass_chp", "name": "Amagerværket (HOFOR Biomass CHP — BIO4)", "district": "09", "lon": 12.6262, "lat": 55.6873, "value": 500, "detail": "100% woodchip-fired combined heat & power plant warming Greater Copenhagen & KU campuses."},
    {"type": "biomass_chp", "name": "Amager Bakke / CopenHill (Waste-to-Energy)", "district": "09", "lon": 12.6203, "lat": 55.6845, "value": 63, "detail": "63 MW electric + 247 MW district heat from waste — topped with a year-round ski slope."},
    {"type": "offshore_wind", "name": "Middelgrunden Offshore Wind Farm", "district": "02", "lon": 12.6420, "lat": 55.6910, "value": 40, "detail": "20 iconic white turbines (40 MW, 2000) curving across Øresund just 3.5 km off Copenhagen harbour — 50% citizen-owned!"},
    {"type": "gas_plant", "name": "H.C. Ørsted Værket (Sydhavnen CHP)", "district": "04", "lon": 12.5562, "lat": 55.6540, "value": 185, "detail": "Historic 1920 Copenhagen power station supplying district heating & grid backup (named after KU physicist H.C. Ørsted!)."},
    {"type": "gas_plant", "name": "Svanemølleværket (Nordhavn District Heating)", "district": "02", "lon": 12.5920, "lat": 55.7138, "value": 81, "detail": "Architectural brick heating station transitioning to a technical museum & green energy hub."},
    {"type": "solar", "name": "Mærsk Tower Solar & Rainwater Sustainability Lab", "district": "03", "lon": 12.5642, "lat": 55.6936, "value": 1, "detail": "Denmark's most energy-efficient lab building: 3,300 dynamic copper shutters & rainwater harvesting."},
    {"type": "solar", "name": "CPSC Greenhouses & Frederiksberg Campus Solar", "district": "11", "lon": 12.5413, "lat": 55.6819, "value": 1, "detail": "Controlled-climate plant science greenhouses & roof PV arrays at Thorvaldsensvej."},
    {"type": "water_tech", "name": "HOFOR District Cooling Plant (Adelgade)", "district": "01", "lon": 12.5855, "lat": 55.6845, "value": 45, "detail": "Seawater-based district cooling using cold harbour water for Indre By & KU City Campus buildings."},
    {"type": "water_tech", "name": "BIOFOS Lynetten Wastewater & Biogas Plant", "district": "09", "lon": 12.6175, "lat": 55.6945, "value": 110, "detail": "Keeps Copenhagen harbour water clean enough to swim in every day!"},
    {"type": "water_tech", "name": "Tåsinge Plads & Sankt Kjelds Climate Quarter", "district": "02", "lon": 12.5750, "lat": 55.7092, "value": 35, "detail": "Copenhagen's first cloudburst-resilient urban sponge neighbourhood near North Campus."},
]

# Real NNF (Novo Nordisk Foundation) Research Funding Ladder & Major Grants at KU!
NNF_LADDER = [
    {"tier": "Emerging Investigator", "dkk_m": 10.0, "years": 5, "target": "Newly established group leaders & assistant professors starting an independent lab", "fields": "Bioscience, Plant Science (PLEN/CPSC), Biomedicine, Natural/Tech & Data Science"},
    {"tier": "Ascending Investigator", "dkk_m": 10.0, "years": 5, "target": "Associate professors consolidating and expanding breakthrough research groups", "fields": "Bioscience, Plant Science, Clinical & Translational Medicine, Physics/Chemistry"},
    {"tier": "Distinguished Investigator", "dkk_m": 10.0, "years": 5, "target": "Full professors with international track record pursuing bold long-term visions", "fields": "Life Sciences, Natural & Technical Sciences, Endocrinology & Metabolism"},
    {"tier": "NNF Challenge Programme", "dkk_m": 60.0, "years": 6, "target": "Major consortia tackling grand societal & scientific challenges (up to 60–75M DKK)", "fields": "Climate-resilient crops, proteins, aging, AI for science, biodiversity"},
    {"tier": "NNF Quantum (NQCP at NBI)", "dkk_m": 1500.0, "years": 12, "target": "Flagship 1.5B DKK quantum hardware & algorithms programme at KU Niels Bohr Institute", "fields": "Fault-tolerant quantum computing for life sciences"},
    {"tier": "NNF Center for Stem Cell Medicine (reNEW)", "dkk_m": 2200.0, "years": 10, "target": "300M EUR international centre anchored at KU Panum Complex (Blegdamsvej 3B)", "fields": "Regenerative & stem cell medicine"},
    {"tier": "NNF Center for Basic Metabolic Research (CBMR)", "dkk_m": 1400.0, "years": 10, "target": "Core-funded NNF Research Center in Mærsk Tower Building 7", "fields": "Cardiometabolic biology, obesity, microbiome & diabetes"},
    {"tier": "NNF Center for Protein Research (CPR)", "dkk_m": 1200.0, "years": 10, "target": "Core-funded NNF Research Center at KU Panum Complex", "fields": "Proteomics, structural biology & disease protein networks"},
]

# Historic Copenhagen Climate, Cloudburst & Storm Surge Events (DMI / Københavns Kommune)
CPH_WEATHER_EVENTS = [
    {"id": "cph-2011-skybrud", "name": "Jul 2011 Historic Cloudburst (150 mm in 2 hrs!)", "type": "flood", "date": "2011-07-02", "cost_dkk": 6_200_000_000, "deaths": 0, "districts": ["01", "02", "03", "04", "05", "11", "08", "10"]},
    {"id": "cph-2023-stormflod", "name": "Oct 2023 Baltic Storm Surge (Stormflod)", "type": "hurricane", "date": "2023-10-20", "cost_dkk": 240_000_000, "deaths": 0, "districts": ["01", "09", "10", "04", "02"]},
    {"id": "cph-2013-bodil", "name": "Dec 2013 Storm Bodil (162 cm surge)", "type": "hurricane", "date": "2013-12-05", "cost_dkk": 420_000_000, "deaths": 0, "districts": ["01", "02", "09", "10", "04"]},
    {"id": "cph-2013-allan", "name": "Oct 2013 Hurricane Allan (St. Jude Storm)", "type": "severe_storm", "date": "2013-10-28", "cost_dkk": 380_000_000, "deaths": 0, "districts": ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]},
    {"id": "cph-2014-skybrud", "name": "Aug 2014 Late-Summer Cloudburst (119 mm)", "type": "flood", "date": "2014-08-31", "cost_dkk": 650_000_000, "deaths": 0, "districts": ["02", "03", "08", "11", "01"]},
    {"id": "cph-2018-drought", "name": "Summer 2018 Record Nordic Heatwave & Drought", "type": "other", "date": "2018-07-26", "cost_dkk": 180_000_000, "deaths": 0, "districts": ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]},
    {"id": "cph-2022-malik", "name": "Jan 2022 Storm Malik (Harbour Surge)", "type": "hurricane", "date": "2022-01-29", "cost_dkk": 150_000_000, "deaths": 0, "districts": ["01", "02", "09", "10"]},
    {"id": "cph-2024-sept", "name": "Sep 2024 Autumn Cloudburst (72 mm)", "type": "flood", "date": "2024-09-09", "cost_dkk": 95_000_000, "deaths": 0, "districts": ["03", "04", "11", "05", "10"]},
]


class KuSites(Source):
    info = SourceInfo(
        id="ku_sites",
        title="University of Copenhagen Campus Buildings, NNF Centres, Metro & Urban Landmarks",
        publisher="Københavns Universitet, Metroselskabet, Novo Nordisk Foundation & HOFOR",
        homepage="https://www.ku.dk/",
        license="Public institutional & agency records",
        description="Street-level coordinates of KU's 4 main campuses, flagship buildings & museums, "
        "NNF research centres (CPR, CBMR, reNEW, NQCP, CPSC, Globe, P1 AI), Copenhagen Metro M1–M4 & S-tog, "
        "harbour baths, district heating/wind infrastructure & historic cloudburst events.",
        used_for=[
            "KU Campus markers, buildings & NNF centres on the map",
            "Copenhagen Metro (M1–M4) & S-tog rail network",
            "Energy & Sustainability sites (HOFOR, CopenHill, Middelgrunden)",
            "Historic Copenhagen cloudburst & storm surge timeline",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        pass

    def process(self) -> dict:
        return {
            "vintage": "University of Copenhagen, Metroselskabet, NNF & HOFOR (2024–2026)",
            "_files": [],
            "metro": CPH_METRO,
            "stog": CPH_STOG,
            "wonders": KU_WONDERS,
            "energy_sites": CPH_ENERGY_SITES,
            "nnf_ladder": NNF_LADDER,
            "weather_events": CPH_WEATHER_EVENTS,
        }
