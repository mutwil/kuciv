# kuciv — University of Copenhagen as a 4X Strategy Game

**[Play live → https://mutwil.github.io/kuciv/](https://mutwil.github.io/kuciv/)**

Zoom into Greater Copenhagen and Frederiksberg at **92 m hex resolution** (`82 × 91 = 7,462` hexes, ~184 m corner-to-corner) and explore the **University of Copenhagen (Københavns Universitet · est. 1479)** as a 4X strategy map powered by real public data.

![kuciv Home View](screenshots/kuciv-home.png)

## Highlights
- **All 4 main KU campuses** visible at Home zoom — **★ City Campus · 1479** (Frue Plads), **North Campus** (Nørrebro / Østerbro), **Frederiksberg Campus** (SCIENCE / SUND), and **South Campus (KUA)** (Amager) — plus **14 sub-precincts & Copenhagen academic hubs** (Panum & Mærsk Tower, Niels Bohr & HCØ, PLEN & CPSC, CSS, Biocenter & DIKU, Rigshospitalet, Botanical Garden & NHM, Black Diamond, CBS, ITU, Carlsberg Byen, and more) revealed as you zoom in.
- **Science & NNF Advisor**: KU's **6 Faculties** (`36,758` degree students, `10,738` FTE, `11.56B kr.` 2025 turnover, `4.19B kr.` external grants), the **8-tier Novo Nordisk Foundation (NNF) Funding Ladder**, and **OpenAlex** research output across 40 Greater Copenhagen institutions (`325K` KU works, `12.93M` citations, `h = 993`).
- **21 interactive map lenses**: KU Campus Zones, Bike to KU campus, Walk to Metro/S-tog, NNF & Grant Density, Student Density, Small flats (`<60 m²`), Tree Canopy (2024), Bike to Harbour Bath, Living Space (`m²/person`), Elevation, and more.
- **33 KU, NNF & Copenhagen Wonders** (Mærsk Tower, Vor Frue Plads, Rundetaarn, Botanical Garden, Black Diamond, NNF Research Centres, and Copenhagen Harbour Baths), Cycle Superhighways, Metro M1–M4 & S-tog, and 10 KU Nobel Laureates.
- **Campus View**: Click any campus banner for its full Civ-style dashboard — colored Campus Roles (BSc/MSc/PhD/VIP/TAP), Copenhagen Commute (Bike/Metro/Walk/Car), International Mix, Academic Districts, Budget (`kr.`), and surrounding neighbourhood stats.

## Real Public Data Sources
- **University of Copenhagen (`om.ku.dk` 2025)**: Official student counts, PhD fellows, VIP/TAP FTE, annual accounts (`11.56B kr.`), and external grant breakdown (`4.19B kr.`).
- **OpenAlex API**: Live research publication, citation, and h-index metrics for KU and 40 Greater Copenhagen institutions.
- **Københavns Kommune GIS (`KBHKort WFS`) & DAGI**: Live WFS layers for Copenhagen's 10 bydele, 67 neighbourhoods (kvarterer), 396 socioeconomic roder, Frederiksberg (`0147`), 81 Metro/S-tog stations, 18 harbour baths, Lakes (Søerne), and 2024 tree canopy.
- **Copernicus GLO-30 DEM** & **ESA WorldCover 10m**: Street-scale elevation and land cover.

## Rebuilding Locally
```bash
python3 -m pipeline run          # Fetch, process, build all web/data/*.json, and validate
python3 -m pipeline serve        # Serve locally at http://127.0.0.1:8767
```
