# gtfs-trainkos

[![Timetable Validity](https://img.shields.io/badge/Timetable-14.12.2025%20--%2012.12.2026-blue)](https://www.trainkos.com/sherbimet/transporti-i-udhetareve/orari-i-trenave/)
[![License: CC0-1.0](https://img.shields.io/badge/License-CC0_1.0-lightgrey.svg)](https://creativecommons.org/publicdomain/zero/1.0/)

Unofficial community [GTFS](https://gtfs.org) schedule feed for **Trainkos Sh.A.** (Hekurudhat e Kosovës), the passenger railway operator of Kosovo.

📦 **[Download latest GTFS package (`gtfs-trainkos.zip`)](./gtfs-trainkos.zip)**

---

## 🚆 Network & Active Services

**Validity**: 14 December 2025 - 12 December 2026 · **1 route** · **4 trains/day** · **20 stops**

| Route | Trains | Frequency |
|---|---|---|
| **Prishtinë ↔ Pejë** | 4201 TL, 761 IC (to Pejë) · 760 IC, 4200 TL (to Prishtinë) | Daily (2 round trips), all stops served |

Trainkos states that its trains run daily ("operon me këta trena të rregullt ditor").

> **Suspended services (not included in feed):**
> - **Prishtinë ↔ Shkup (Skopje), trains 891/892**: the timetable is still published on trainkos.com, but the service is suspended while Route 10 (Fushë Kosovë – Hani i Elezit) is being rehabilitated by INFRAKOS. Trainkos' 2026 business plan describes the line as interrupted for about six years, and no reopening date has been announced (Trainkos' own [notice](https://www.threads.com/@trainkos/post/DEPHY9OgCdY) states the train is "jashtë operimit" because of INFRAKOS' line rehabilitation) (the rehabilitation was last reported as slipping to 2027). The data is kept in `generate.py`; set `INCLUDE_SHKUP = True` to put it back when the line reopens.
> - Trainkos reportedly added an extra pair Prishtinë (dep. 14:30) → Fushë Kosovë and Fushë Kosovë (dep. 16:00) → Prishtinë on 14 August 2026. It is not in the published timetable and arrival times are unknown, so it is not included.

---

## 📦 GTFS Features & Specifications

- **Stations (`stops.txt`)**: 20 stops, coordinates from OpenStreetMap, names as printed by Trainkos (Albanian).
- **Fares**: official fares in EUR for the 6 stations Trainkos prices on the Pejë axis (15 origin-destination pairs, valid both ways); other stops have no published fare. Published twice: GTFS-Fares **v1** (`fare_attributes.txt`, `fare_rules.txt`) for older consumers, and **v2** (`areas`, `stop_areas`, `fare_media`, `rider_categories`, `fare_products`, `fare_leg_rules`) with the concession categories of Trainkos' [benefits page](https://www.trainkos.com/sherbimet/transporti-i-udhetareve/beneficionet/): adult, journalist (-20 %), pupils / students / over-65s / disabled riders (-50 %), and free travel. Concession amounts are computed from the published percentages and rounded to the cent. Tickets are sold at stations and on board; v1 `payment_method` is set to 0. The 20 % return-ticket (within 24 h) discount is not modelled (its exact calculation is not specified).
- **Multilingual (`translations.txt`)**: English, Macedonian, Serbian (Cyrillic and Latin) names where attested by OSM, Wikidata or Wikipedia (Prishtinë, Fushë Kosovë and Pejë only). The other stops are small halts and villages with no reliable source and stay Albanian-only.
- **Geographic shapes (`shapes.txt`)**: 2 railway alignments (one per direction, about 88.4 km, 1,764 points) map-matched on OpenStreetMap rail with [pfaedle](https://github.com/ad-freiburg/pfaedle), with cumulative distance (`shape_dist_traveled`).
- Timezone is `Europe/Belgrade` (same offset as Kosovo; `Europe/Pristina` is not an IANA identifier).

## 🛠 Rebuilding

```sh
python3 generate.py   # writes gtfs/*.txt and gtfs-trainkos-light.zip (standard library only)
./shapes.sh           # adds shapes.txt with pfaedle + OSM -> gtfs-trainkos.zip
```

`shapes.sh` needs [pfaedle](https://github.com/ad-freiburg/pfaedle) (in `PATH`, or built in `../_tools/pfaedle`). It downloads the rail network from Overpass once (cached in `work/`).

Validate with the [MobilityData GTFS Validator](https://github.com/MobilityData/gtfs-validator) (v8.0.1: 0 errors, 0 warnings).

Timetables are transcribed by hand from the image-only PDFs published by Trainkos (kept locally in `sources_out/`, not committed).

---

## 📚 Sources & Attribution

- **Timetables & fares**: [Trainkos Sh.A.](https://www.trainkos.com/sherbimet/transporti-i-udhetareve/orari-i-trenave/) ([fares](https://www.trainkos.com/sherbimet/transporti-i-udhetareve/cmimet-e-biletave/)). The site is Albanian-only; the `en`/`sr` versions only show "available in Albanian".
- **Validity period & service status**: [EGTRE, Kosovo - General Information](https://www.egtre.info/wiki/Kosovo_-_General_Information) and Trainkos Business Plan 2026
- **Coordinates**: [OpenStreetMap](https://www.openstreetmap.org) contributors (ODbL)
- **Translations**: OpenStreetMap, [Wikidata](https://www.wikidata.org), [Wikipedia](https://www.wikipedia.org)

---

## 📄 License

- GTFS Feed Data: [Creative Commons Zero (CC0 1.0 Universal)](https://creativecommons.org/publicdomain/zero/1.0/)
- Station coordinates: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), licensed under [ODbL](https://opendatacommons.org/licenses/odbl/)
