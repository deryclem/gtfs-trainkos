#!/usr/bin/env python3
"""Build the Trainkos (Kosovo) GTFS feed from trainkos.com.

    python3 generate.py   # gtfs/ and gtfs-trainkos-light.zip
    ./shapes.sh           # gtfs-trainkos.zip, with shapes
"""
import csv
import datetime
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "gtfs")
RAW = os.path.join(HERE, "sources_out")
BASE = "https://www.trainkos.com"
USER_AGENT = "gtfs-trainkos/2.0"
FARES_URL = BASE + "/sherbimet/transporti-i-udhtarve#section-15"
BENEFITS_URL = BASE + "/sherbimet/transporti-i-udhtarve#section-16"

# Trainkos publishes no validity period
VALIDITY_DAYS = 90

PUBLISHER_NAME = "gtfs-trainkos"
PUBLISHER_URL = "https://github.com/deryclem/gtfs-trainkos"
CONTACT_EMAIL = "hello@clementdesouche.fr"

# route_id, timetable page, name, English name, color, sort order
LINES = [
    ("PEJ", 1, "Prishtinë – Pejë", "Pristina – Peja", "1F2A44", 1),
    ("IC1", 2, "Prishtinë – Shkup", "Pristina – Skopje", "A52A2A", 2),
]

# stop_id, name, lat, lon
STOPS = [
    ("PRI", "Prishtinë",         42.65893, 21.15107),
    ("SHE", "Shkolla Ekonomike", 42.65123, 21.14132),
    ("FKO", "Fushë Kosovë",      42.63481, 21.08098),
    ("MIR", "Miradi",            42.61088, 21.08092),
    ("LIP", "Lipjan",            42.52212, 21.12415),
    ("FUS", "Fushlot",           42.48122, 21.14914),
    ("BAB", "Bablak",            42.44652, 21.15467),
    ("KOD", "Kodrinë",           42.41719, 21.13485),
    ("FER", "Ferizaj",           42.36874, 21.15363),
    ("GUR", "Gurëz",             42.31150, 21.21190),
    ("KAV", "Kaçanik i Vjetër",  42.30102, 21.22979),
    ("STA", "Stagovë",           42.27540, 21.24562),
    ("KAC", "Kaçanik",           42.23313, 21.25545),
    ("HAN", "Hani i Elezit",     42.14943, 21.29412),
    ("SKP", "Shkup",             41.99105, 21.44569),
    # Pejë line
    ("BAR", "Bardh",             42.62999, 21.02327),
    ("MJE", "Mjekaj",            42.67473, 20.96975),
    ("DRI", "Dritan",            42.66781, 20.94315),
    ("DRE", "Drenas",            42.62437, 20.89796),
    ("DAM", "Damanek",           42.61757, 20.85534),
    ("LUG", "Lugdren",           42.63086, 20.82581),
    ("GRY", "Grykas",            42.61720, 20.78674),
    ("QAR", "Qarrat",            42.60466, 20.74847),
    ("AQA", "Aqarevë",           42.62922, 20.71671),
    ("UJM", "Ujëmir",            42.61444, 20.69917),
    ("GTK", "Gurkat",            42.62873, 20.64018),
    ("KLI", "Klinë",             42.62365, 20.58381),
    ("SGJ", "Shëngjergj",        42.63793, 20.53387),
    ("BUD", "Budisalc",          42.66796, 20.49386),
    ("ARB", "Arbanë",            42.66020, 20.42013),
    ("SEP", "Seperant",          42.65825, 20.38732),
    ("PEJ", "Pejë",              42.66049, 20.30495),
]
# From the Serbian station directory (72 = RS), MK tariff list for Skopje.
# None published for SHE, QAR, AQA; MIR only has a code for the freight yard.
UIC = {
    "PRI": "7211207", "FKO": "7211550", "LIP": "7211503", "FUS": "7211504", "BAB": "7211505",
    "KOD": "7211506", "FER": "7211507", "GUR": "7211508", "KAV": "7211513", "STA": "7211509",
    "KAC": "7211510", "HAN": "7211511", "SKP": "6561101",
    "BAR": "7211301", "MJE": "7211302", "DRI": "7211303", "DRE": "7211304", "DAM": "7211316",
    "LUG": "7211305", "GRY": "7211315", "UJM": "7211307", "GTK": "7211308", "KLI": "7211309",
    "SGJ": "7211310", "BUD": "7211311", "ARB": "7211312", "SEP": "7211313", "PEJ": "7211314",
}

# Only names attested by OSM, Wikidata, Wikipedia or trainkos.com
TRANSLATIONS = {
    "PRI": {"en": "Pristina", "mk": "Приштина", "sr": "Приштина", "sr-Latn": "Priština"},
    "FKO": {"en": "Kosovo Polje", "mk": "Косово Поле", "sr": "Косово Поље", "sr-Latn": "Kosovo Polje"},
    "LIP": {"mk": "Липљан", "sr": "Липљан", "sr-Latn": "Lipljan"},
    "FER": {"mk": "Урошевац", "sr": "Урошевац", "sr-Latn": "Uroševac"},
    "KAV": {"sr": "Стари Качаник", "sr-Latn": "Stari Kačanik"},
    "STA": {"sr": "Стагово", "sr-Latn": "Stagovo"},
    "KAC": {"mk": "Качаник", "sr": "Качаник", "sr-Latn": "Kačanik"},
    "HAN": {"en": "Elez Han", "mk": "Генерал Јанковиќ", "sr": "Ђенерал Јанковић", "sr-Latn": "Đeneral Janković"},
    "SKP": {"en": "Skopje", "mk": "Скопје", "sr": "Скопље", "sr-Latn": "Skoplje"},
}
TRANSLATIONS.update({
    "KLI": {"sr": "Клина", "sr-Latn": "Klina"},
    "PEJ": {"en": "Peja", "mk": "Пеќ", "sr": "Пећ", "sr-Latn": "Peć"},
})

# Other spellings used on the site
ALIASES = {"Sh. Ekonomike": "SHE", "Kacanik": "KAC", "Kacanik i vjeter": "KAV", "Kodrion": "KOD"}
IDS = {name: sid for sid, name, _, _ in STOPS} | ALIASES


def stop_id(name):
    name = name.strip()
    if name not in IDS:
        raise SystemExit(f"Unknown station : {name!r} (add it to STOPS or ALIASES)")
    return IDS[name]


def fetch(path, cache_name=None):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                text = r.read().decode("utf-8")
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    if cache_name:
        os.makedirs(RAW, exist_ok=True)
        with open(os.path.join(RAW, cache_name), "w", encoding="utf-8") as f:
            f.write(text)
    return text


def clean(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def parse_timetable(page):
    """Return (trips, consecutive station pairs), both empty if the line is out of service."""
    cards = page.split('class="sched-card"')[1:]
    if not cards:
        if "Jasht\u00eb Sh\u00ebrbimit" not in html.unescape(page):
            raise SystemExit("No timetable and no out-of-service notice: layout changed?")
        return [], set()
    if len(cards) != 2:
        raise SystemExit(f"{len(cards)} timetable cards instead of 2")
    trips, pairs = [], set()
    for direction, card in enumerate(cards):
        calls, order, parsed = {}, [], 0
        for row in card.split('class="sched-row"')[1:]:
            sid = stop_id(clean(re.search(r'class="sched-station">(.*?)</span>', row, re.S)[1]))
            order.append(sid)
            for hhmm, label in re.findall(r"<b>\s*(\d\d:\d\d)\s*</b>\s*<small>(.*?)</small>", row, re.S):
                num, cat = (x.strip() for x in clean(label).split("\u00b7"))
                calls.setdefault((num, cat), []).append((sid, hhmm))
                parsed += 1
        chips = len(re.findall(r'class="sched-chip\b', card))
        if not parsed or parsed != chips:
            raise SystemExit(f"{parsed} times parsed out of {chips}")
        pairs |= set(zip(order, order[1:]))
        for (num, cat), seq in calls.items():
            times = [t for _, t in seq]
            if len(seq) < 2 or times != sorted(times) or len({s for s, _ in seq}) != len(seq):
                raise SystemExit(f"Inconsistent train {num}: {seq}")
            trips.append((direction, num, cat, seq))
    return trips, pairs


def check_with_api(trips, pairs):
    """The search API must return the same trains and times for every station pair."""
    api_ids = {stop_id(s["name"]): s["id"] for s in json.loads(fetch("/Timetable/Stations", "stations.json"))}
    for a, b in sorted(pairs):
        time.sleep(0.3)
        q = urllib.parse.urlencode({"fromStationId": api_ids[a], "toStationId": api_ids[b], "date": ""})
        api = {x["train"].split("/")[0].strip(): (x["from"], x["to"])
               for x in json.loads(fetch("/Timetable/Search?" + q))["results"]
               if not x["isOutOfService"] and x["stops"] == 0}
        page = {num: (dep[1], arr[1]) for _, num, _, seq in trips
                for dep, arr in zip(seq, seq[1:]) if (dep[0], arr[0]) == (a, b)}
        if api != page:
            raise SystemExit(f"{a}-{b}: pages {page}, API {api}")


def parse_fares(page):
    """Return {(stop_a, stop_b): price} from the fare tables."""
    section = page.split('id="section-15"', 1)[1].split('id="section-16"', 1)[0]
    tables = re.findall(r"<table.*?</table>", section, re.S)
    if len(tables) != 2:
        raise SystemExit(f"{len(tables)} fare tables instead of 2")
    fares = {}
    for table in tables:
        cols = [stop_id(clean(c)) for c in re.findall(r"<th\b[^>]*>(.*?)</th>", table, re.S)[1:]]
        rows = 0
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S):
            cells = [clean(c) for c in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)]
            if not cells:
                continue
            origin = stop_id(cells[0])
            rows += 1
            if len(cells) != len(cols) + 1:
                raise SystemExit(f"Fare table: incomplete row {origin}")
            for dest, cell in zip(cols, cells[1:]):
                if cell == "\u2014":
                    continue
                m = re.fullmatch(r"(\d+[.,]\d\d)\s*\u20ac", cell)
                if not m:
                    raise SystemExit(f"Unreadable fare {origin}-{dest} : {cell!r}")
                price = float(m[1].replace(",", "."))
                if fares.setdefault((origin, dest), price) != price:
                    raise SystemExit(f"Two prices for {origin}-{dest}")
        if rows != len(cols):
            raise SystemExit(f"Fare table: {rows} rows for {len(cols)} columns")
    return fares


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    today = datetime.date.today()
    start = today.strftime("%Y%m%d")
    end = (today + datetime.timedelta(days=VALIDITY_DAYS - 1)).strftime("%Y%m%d")

    trips, pairs, axes = [], set(), {}  # axes: route_id -> served stops
    for route_id, page_id, *_ in LINES:
        found, found_pairs = parse_timetable(fetch(f"/orari/detajet/{page_id}", f"timetable-{page_id}.html"))
        pairs |= found_pairs
        if not found:
            print(f"{route_id}: no timetable published (line suspended), skipped")
            continue
        for direction, num, cat, seq in found:
            trips.append((f"T{num}", route_id, num, cat, direction, seq))
            axes.setdefault(route_id, set()).update(s for s, _ in seq)
    if not trips:
        raise SystemExit("No trains found")
    if "PEJ" not in axes or len({t[0] for t in trips}) != len(trips):
        raise SystemExit("Pejë line missing or duplicate train numbers")
    check_with_api([(t[4], t[2], t[3], t[5]) for t in trips], pairs)

    names = {s[0]: s[1] for s in STOPS}
    used = {s for t in trips for s, _ in t[5]}
    all_fares = parse_fares(fetch("/sherbimet/transporti-i-udhtarve", "passengers.html"))
    fares = {k: v for k, v in all_fares.items() if any(set(k) <= a for a in axes.values())}
    zones = sorted({x for pair in fares for x in pair})

    write("agency.txt",
          ["agency_id", "agency_name", "agency_url", "agency_timezone",
           "agency_lang", "agency_phone", "agency_fare_url", "agency_email"],
          [["TRAINKOS", "Trainkos Sh.A.", "https://www.trainkos.com",
            "Europe/Belgrade", "sq", "+383 38 606 839",
            FARES_URL,
            "marketing@trainkos.com"]])

    write("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "zone_id", "uic_code"],
          [[s[0], s[1], f"{s[2]:.5f}", f"{s[3]:.5f}", s[0] if s[0] in zones else "", UIC.get(s[0], "")]
           for s in STOPS if s[0] in used])

    write("routes.txt",
          ["route_id", "agency_id", "route_short_name", "route_long_name",
           "route_type", "route_color", "route_text_color", "route_url", "route_sort_order"],
          [[r, "TRAINKOS", "", long, 2, color, "FFFFFF", f"{BASE}/orari/detajet/{page}", order]
           for r, page, long, _, color, order in LINES if r in axes])

    write("calendar.txt",
          ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
           "saturday", "sunday", "start_date", "end_date"],
          [["daily", 1, 1, 1, 1, 1, 1, 1, start, end]])

    write("trips.txt",
          ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id"],
          [[r, "daily", tid, names[seq[-1][0]], f"{cat} {num}", d]
           for tid, r, num, cat, d, seq in trips])

    write("stop_times.txt",
          ["trip_id", "arrival_time", "departure_time", "stop_id",
           "stop_sequence", "pickup_type", "drop_off_type", "timepoint"],
          [[t[0], hhmm + ":00", hhmm + ":00", sid, i, 0, 0, 1]
           for t in trips for i, (sid, hhmm) in enumerate(t[5], 1)])

    # Fares v1
    fare_id = lambda a, b: f"{a}-{b}"
    write("fare_attributes.txt",
          ["fare_id", "price", "currency_type", "payment_method", "transfers", "agency_id"],
          # payment_method not stated by Trainkos, 0 = on board
          [[fare_id(a, b), f"{p:.2f}", "EUR", 0, 0, "TRAINKOS"]
           for (a, b), p in sorted(fares.items())])
    write("fare_rules.txt", ["fare_id", "route_id", "origin_id", "destination_id"],
          [[fare_id(a, b), r, o, d]
           for (a, b) in sorted(fares) for r in axes
           for (o, d) in ((a, b), (b, a))
           if {a, b} <= axes[r]])

    # Fares v2
    # (id, name, price factor, is default, eligibility url)
    CATS = [("ADULT", "Udhëtar i rritur", 1.00, 1, ""),
            ("JOURNALIST_20", "Gazetar në vizitë zyrtare me kartelë të organizatës së gazetarëve të Kosovës (zbritje 20%)", 0.80, 0, BENEFITS_URL),
            ("DISCOUNT_50", "Nxënës, mbi 65 vjeç; me kartelë Trainkos: studentë, të verbër, para- dhe tetraplegjikë (dhe përcjellësit), ish të dënuar dhe të përndjekur politikë (zbritje 50%)", 0.50, 0, BENEFITS_URL),
            ("FREE", "Pa pagesë: veteranë dhe invalidë të luftës së UÇK-së, familjarë të dëshmorëve, pjesëtarë të FSK-së, fëmijë nën 4 vjeç pa ulëse të veçantë, punëtorë të Trainkos për në punë", 0.00, 0, BENEFITS_URL)]
    write("areas.txt", ["area_id", "area_name"], [[z, names[z]] for z in zones])
    write("stop_areas.txt", ["area_id", "stop_id"], [[z, z] for z in zones])
    write("fare_media.txt", ["fare_media_id", "fare_media_name", "fare_media_type"],
          [["paper", "Biletë (në stacion ose në tren)", 1]])
    write("rider_categories.txt",
          ["rider_category_id", "rider_category_name", "is_default_fare_category", "eligibility_url"],
          [[c[0], c[1], c[3], c[4]] for c in CATS])
    write("fare_products.txt",
          ["fare_product_id", "fare_product_name", "rider_category_id", "fare_media_id", "amount", "currency"],
          [[fare_id(a, b), f"{names[a]} – {names[b]}", c[0], "paper",
            f"{int(price * c[2] * 100 + 0.5) / 100:.2f}", "EUR"]
           for (a, b), price in sorted(fares.items()) for c in CATS])
    write("fare_leg_rules.txt", ["leg_group_id", "from_area_id", "to_area_id", "fare_product_id"],
          [[fare_id(a, b), o, d, fare_id(a, b)]
           for (a, b) in sorted(fares) for (o, d) in ((a, b), (b, a))])

    tr = []
    for sid, langs in TRANSLATIONS.items():
        if sid in used:
            tr += [["stops", "stop_name", lang, name, sid, "", ""] for lang, name in langs.items()]
    tr += [["routes", "route_long_name", "en", en, r, "", ""]
           for r, _, _, en, *_ in LINES if r in axes]
    for tid, _, _, _, _, seq in trips:
        tr += [["trips", "trip_headsign", lang, name, tid, "", ""]
               for lang, name in TRANSLATIONS.get(seq[-1][0], {}).items()]
    write("translations.txt",
          ["table_name", "field_name", "language", "translation", "record_id",
           "record_sub_id", "field_value"], tr)

    write("attributions.txt",
          ["attribution_id", "agency_id", "organization_name", "is_producer",
           "is_operator", "is_authority", "attribution_url"],
          [["attr_trainkos", "TRAINKOS", "Trainkos Sh.A.", 0, 1, 0,
            "https://www.trainkos.com"],
           ["attr_osm", "", "OpenStreetMap contributors", 1, 0, 0,
            "https://www.openstreetmap.org/copyright"]])

    write("licenses.txt", ["licensed_table_name", "license_spdx_id"],
          [["", "CC0-1.0"], ["stops", "ODbL-1.0"], ["translations", "ODbL-1.0"]])

    write("feed_info.txt",
          ["feed_publisher_name", "feed_publisher_url", "feed_lang",
           "default_lang", "feed_start_date", "feed_end_date", "feed_version",
           "feed_contact_email", "feed_contact_url"],
          [[PUBLISHER_NAME, PUBLISHER_URL, "sq", "sq", start, end, start,
            CONTACT_EMAIL, PUBLISHER_URL + "/issues"]])

    zpath = os.path.join(HERE, "gtfs-trainkos-light.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith(".txt"):
                z.write(os.path.join(OUT, fn), fn)
    print(f"OK : {len(trips)} trains, {len(used)} stops, {len(fares)} fares, {start}-{end} -> {zpath}")


if __name__ == "__main__":
    main()
