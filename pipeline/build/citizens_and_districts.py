"""Build citizens.json (Campus Community Breakdown) & districts.json (Academic Districts per KU Campus)."""

from __future__ import annotations

import json
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

DISTRICT_CATALOG = [
    {"id": "biomed", "name": "Biomedicine & Health", "badge": "BIOMED HUB", "icon": "d-medical", "emoji": "🧬", "color": "#e07655", "naics": ["research_bio", "health_clin"], "description": "Medicine, proteomics (CPR), metabolism (CBMR), stem cells (reNEW) & clinical research."},
    {"id": "plant_env", "name": "Plant & Climate Science", "badge": "GREEN LAB", "icon": "d-farm", "emoji": "🌿", "color": "#6aa84f", "naics": ["plant_env"], "description": "Plant molecular biology (PLEN/CPSC), food science, forestry & environmental geosciences."},
    {"id": "quantum", "name": "Physics, Chem & Quantum", "badge": "QUANTUM HUB", "icon": "d-campus", "emoji": "⚛️", "color": "#4f9ad6", "naics": ["research_phys"], "description": "Niels Bohr Institute (NQCP), HCØ Chemistry (2022 Nobel) & Mathematical Sciences."},
    {"id": "ai_cs", "name": "Computer Science & AI", "badge": "AI & CS", "icon": "d-tech", "emoji": "💻", "color": "#58c7d8", "naics": ["it_data"], "description": "DIKU Computer Science, Pioneer Centre for AI & Data Science."},
    {"id": "humanities", "name": "Humanities & Culture", "badge": "HUMANITIES", "icon": "d-theater", "emoji": "📚", "color": "#c95b7a", "naics": ["humanities"], "description": "History, linguistics, philosophy, arts, archaeology & cross-cultural studies."},
    {"id": "social_law", "name": "Social Sciences & Law", "badge": "POLICY & LAW", "icon": "d-government", "emoji": "⚖️", "color": "#e0b54c", "naics": ["social_law"], "description": "Economics, political science, psychology, sociology, anthropology, law & theology."},
    {"id": "library", "name": "Libraries & Museums", "badge": "ARCHIVE HUB", "icon": "d-commerce", "emoji": "🏛️", "color": "#9a7bc9", "naics": ["admin_lib"], "description": "Royal Library (Black Diamond), KUB campus libraries, Botanical Garden & Natural History Museum."},
]

GROUPS = {
    "workforce": [
        {"key": "student_bsc", "label": "BSc students", "color": "#5aa8e8"},
        {"key": "student_msc", "label": "MSc students", "color": "#7cc8c4"},
        {"key": "phd", "label": "PhD fellows", "color": "#c95b7a"},
        {"key": "vip", "label": "VIP researchers", "color": "#e0b54c"},
        {"key": "tap", "label": "TAP & tech staff", "color": "#8ca652"},
    ],
    "commute": [
        {"key": "bike", "label": "Bicycle", "color": "#6aa84f"},
        {"key": "metro", "label": "Metro & S-tog", "color": "#4f9ad6"},
        {"key": "walk", "label": "Walk", "color": "#e0b54c"},
        {"key": "car", "label": "Car", "color": "#9a9aa8"},
    ],
    "nativity": [
        {"key": "danish", "label": "Danish", "color": "#c94a38"},
        {"key": "nordic", "label": "Nordic", "color": "#4f9ad6"},
        {"key": "eu", "label": "EU / EEA", "color": "#e0b54c"},
        {"key": "non_eu", "label": "International (non-EU)", "color": "#5fbfbf"},
    ],
}


def build() -> None:
    cities = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    nation = json.loads((WEB_DATA / "nation.json").read_text(encoding="utf-8"))
    ku_doc = load_interim("ku_official")
    ku = ku_doc["ku"]

    nat_jobs = nation["nation"]["jobs"]
    nat_tot = sum(nat_jobs.values()) or 1

    # --- 1. citizens.json ---
    cz_cities = {}
    for c in cities:
        st = c.get("students", 0)
        ph = c.get("phds", 0)
        emp = c.get("employed", 0)
        vip = int(round(emp * 0.56))
        tap = max(0, emp - vip)
        bsc = int(round(st * 0.55))
        msc = max(0, st - bsc)
        tot = max(1, bsc + msc + ph + vip + tap)
        wf = {
            "student_bsc": round(bsc / tot, 4),
            "student_msc": round(msc / tot, 4),
            "phd": round(ph / tot, 4),
            "vip": round(vip / tot, 4),
            "tap": round(tap / tot, 4),
        }
        # Copenhagen modal split: ~62% bike/walk on campuses, ~30% Metro/S-tog, ~8% car
        is_south = c["campus"] == "south" or c["id"] == "cph-itu"
        cm = {"bike": 0.52 if is_south else 0.56, "metro": 0.34 if is_south else 0.27, "walk": 0.09, "car": 0.05 if is_south else 0.08}
        # International share (higher at research-intensive North/Frederiksberg campuses!)
        intl_boost = 1.45 if c["campus"] in ("north", "frederiksberg") else 1.0
        eu = round(min(0.24, 0.055 * intl_boost), 4)
        noneu = round(min(0.22, 0.048 * intl_boost), 4)
        nord = round(0.020 * intl_boost, 4)
        natv = {"danish": round(1.0 - eu - noneu - nord, 4), "nordic": nord, "eu": eu, "non_eu": noneu}

        cz_cities[c["id"]] = {
            "workforce": {"total": tot, "shares": wf},
            "commute": {"total": tot, "shares": cm},
            "nativity": {"total": tot, "shares": natv},
            "age": {"median": 25.5 if st > emp else 34.0},
            "education": {"bachelors_plus": 0.88 if ph + vip > st * 0.2 else 0.72},
            "specialists": [
                {"row": "workforce", "key": "phd" if ph / tot > 0.09 else ("vip" if vip / tot > 0.16 else "student_bsc"), "ratio": round((ph / tot) / 0.065, 2) if ph / tot > 0.09 else 1.3}
            ],
        }

    write_web("citizens.json", {
        "version": 1,
        "vintage": "University of Copenhagen Official Key Figures (2025, om.ku.dk)",
        "sources": ["ku_official"],
        "rows": {"workforce": "Campus roles (BSc, MSc, PhD, VIP, TAP)", "commute": "Copenhagen campus commute", "nativity": "International community"},
        "groups": GROUPS,
        "national": {
            "workforce": {"shares": {"student_bsc": 0.40, "student_msc": 0.33, "phd": 0.06, "vip": 0.12, "tap": 0.09}},
            "commute": {"shares": {"bike": 0.55, "metro": 0.28, "walk": 0.09, "car": 0.08}},
            "nativity": {"shares": {"danish": 0.86, "nordic": 0.02, "eu": 0.06, "non_eu": 0.06}},
        },
        "cities": cz_cities,
        "rule": {"text": "Campus roles reflect KU 2025 official student, PhD, VIP & TAP figures (om.ku.dk)."},
    })

    # --- 2. districts.json ---
    d_cities = {}
    for c in cities:
        jobs = c["jobs"]
        j_tot = sum(jobs.values()) or 1
        found = []
        for cat in DISTRICT_CATALOG:
            emp_d = sum(jobs.get(k, 0) for k in cat["naics"])
            sh = emp_d / j_tot
            nat_sh = sum(nat_jobs.get(k, 0) for k in cat["naics"]) / nat_tot
            lq = sh / nat_sh if nat_sh > 0 else 1.0
            if emp_d >= 120 and (lq >= 1.15 or sh >= 0.24):
                strength = max(0, int(round(emp_d - emp_d / max(lq, 1.01))))
                found.append({
                    "id": cat["id"], "emp": emp_d, "share": round(sh, 4),
                    "lq": round(lq, 2), "strength": strength, "avg_pay": 540000,
                })
        found.sort(key=lambda x: (-x["lq"], -x["emp"]))
        found = found[:4]
        top_ind = max(jobs.items(), key=lambda kv: (kv[1] / j_tot) / max(1e-6, nat_jobs.get(kv[0], 1) / nat_tot))
        top_lq = round((top_ind[1] / j_tot) / max(1e-6, nat_jobs.get(top_ind[0], 1) / nat_tot), 2)
        badge = None
        if found:
            bcat = next(cat for cat in DISTRICT_CATALOG if cat["id"] == found[0]["id"])
            badge = {"id": bcat["id"], "label": bcat["badge"], "color": bcat["color"]}
        d_cities[c["id"]] = {
            "emp": c["employed"],
            "avg_pay": 540000,
            "badge": badge,
            "districts": found,
            "top": [{"naics": top_ind[0], "emp": top_ind[1], "lq": top_lq}],
        }

    write_web("districts.json", {
        "version": 1,
        "vintage": "KU 2025 Academic Faculties & Campus Specialisations",
        "sources": ["ku_official", "ku_sites"],
        "rule": {"text": "Academic districts reflect each campus's concentrated KU research & teaching disciplines (LQ ≥ 1.15 vs KU overall)."},
        "catalog": DISTRICT_CATALOG,
        "industries": {k: {"title": v} for k, v in nation["industries"].items()},
        "national": {"emp": ku["total_fte"], "avg_pay": 540000},
        "cities": d_cities,
        "counties": {},
    })
    print(f"    citizens & districts: {len(cz_cities)} KU campus hubs, {len(DISTRICT_CATALOG)} academic district types")
