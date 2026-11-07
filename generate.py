#!/usr/bin/env python3
"""Génère le GTFS de Trainkos (Kosovo) : Prishtinë – Shkup (Skopje) et Prishtinë – Pejë.

Sources (https://www.trainkos.com/sherbimet/transporti-i-udhetareve/orari-i-trenave/) :
  - Orari-Prishtinë-Shkup-Prishtinë-2026.pdf   (PDF image, horaires transcrits à la main)
  - Orari-Prishtinë-Pejë-Prishtinë-2026-1.pdf  (idem)
  - .../cmimet-e-biletave/                      (tarifs en euros, matrices origine-destination)
La page indique que les trains circulent « të rregullt ditor » (tous les jours).
Coordonnées des gares : OpenStreetMap contributors (ODbL).

Usage : python3 generate.py   ->  gtfs/*.txt + gtfs-trainkos-light.zip
        ./shapes.sh           ->  gtfs-trainkos.zip (avec shapes.txt, pfaedle + OSM)
"""
import csv
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "gtfs")

# Prishtinë – Shkup (891/892) : toujours publié sur trainkos.com, mais suspendu
# depuis les travaux de la ligne 10 (Fushë Kosovë – Hani i Elezit). Le plan d'affaires
# 2026 de Trainkos parle d'une « ndërprerje e plotë » depuis ~6 ans, sans date de reprise.
# Même règle que north-macedonia-gtfs : les services suspendus ne sont pas dans le feed.
# Passer à True quand la ligne rouvre.
INCLUDE_SHKUP = False

# Période de validité : fascicule horaire du 14/12/2025 au 12/12/2026
# (source : EGTRE, Kosovo - Lines with Obscure or Sparse passenger services).
START, END = "20251214", "20261212"

# stop_id, nom (albanais, tel qu'imprimé), lat, lon
STOPS = [
    ("PRI", "Prishtinë",         42.65893, 21.15107),
    ("SHE", "Shkolla Ekonomike", 42.65123, 21.14132),
    ("FKO", "Fushë Kosovë",      42.63481, 21.08098),
    ("MIR", "Miradi",            42.61088, 21.08092),
    ("LIP", "Lipjan",            42.52212, 21.12415),
    ("FUS", "Fushlot",           42.48122, 21.14914),
    ("BAB", "Bablak",            42.44652, 21.15467),
    ("KOD", "Kodrion",           42.41719, 21.13485),
    ("FER", "Ferizaj",           42.36874, 21.15363),
    ("GUR", "Gurëz",             42.31150, 21.21190),
    ("KAV", "Kaçanik i Vjetër",  42.30102, 21.22979),
    ("STA", "Stagovë",           42.27540, 21.24562),
    ("KAC", "Kaçanik",           42.23313, 21.25545),
    ("HAN", "Hani i Elezit",     42.14943, 21.29412),
    ("SKP", "Shkup",             41.99105, 21.44569),
    # Ligne Prishtinë – Pejë (Prishtinë, Shkolla Ekonomike, Fushë Kosovë déjà ci-dessus)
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
# Traductions des noms de gares : uniquement ce qui est attesté par OSM
# (name:sr / name:sr-Latn), Wikidata (libellés des localités et communes) et
# liens interlangues Wikipédia (sr-Latn = translittération du sr, confirmée par sh/bs/hr).
# Pas de source pour les autres gares (haltes et villages).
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
    "PEJ": {"en": "Peja", "mk": "Пеќ", "sr": "Пећ", "sr-Latn": "Peć"},
})
ORDER = ["PRI", "SHE", "FKO", "MIR", "LIP", "FUS", "BAB", "KOD", "FER", "GUR",
         "KAV", "STA", "KAC", "HAN", "SKP"]

T891 = ["07:10", "07:13", "07:22", "07:25", "07:37", "07:43", "07:49", "07:53",
        "08:02", "08:10", "08:14", "08:19", "08:26", "09:00", "09:52"]
# 892 : Shkup -> Prishtinë, ordre du PDF
ORDER_892 = ["SKP", "HAN", "KAC", "STA", "KAV", "GUR", "FER", "KOD", "BAB",
             "FUS", "LIP", "MIR", "FKO", "SHE", "PRI"]
T892 = ["16:30", "17:35", "17:51", "17:57", "18:02", "18:05", "18:16", "18:24",
        "18:30", "18:36", "18:43", "18:55", "19:00", "19:08", "19:10"]

assert ORDER_892 == ORDER[::-1]

# Ligne Prishtinë – Pejë : 4201 TL / 761 IC (vers Pejë), 760 IC / 4200 TL (vers Prishtinë)
ORDER_PEJ = ["PRI", "SHE", "FKO", "BAR", "MJE", "DRI", "DRE", "DAM", "LUG", "GRY",
             "QAR", "AQA", "UJM", "GTK", "KLI", "SGJ", "BUD", "ARB", "SEP", "PEJ"]
T4201 = ["07:50", "07:52", "08:04", "08:12", "08:18", "08:24", "08:33", "08:40", "08:44", "08:49",
         "08:56", "09:01", "09:05", "09:12", "09:19", "09:26", "09:32", "09:38", "09:44", "09:53"]
T761 = ["16:30", "16:32", "16:41", "16:50", "16:57", "17:03", "17:12", "17:18", "17:23", "17:28",
        "17:35", "17:41", "17:45", "17:52", "18:00", "18:05", "18:10", "18:16", "18:21", "18:29"]
T760 = ["05:32", "05:41", "05:46", "05:53", "05:59", "06:05", "06:12", "06:20", "06:23", "06:30",
        "06:37", "06:40", "06:43", "06:50", "06:58", "07:04", "07:11", "07:23", "07:30", "07:32"]
T4200 = ["12:10", "12:18", "12:22", "12:29", "12:35", "12:42", "12:49", "12:56", "13:00", "13:07",
         "13:13", "13:18", "13:22", "13:29", "13:38", "13:44", "13:51", "13:59", "14:08", "14:10"]

# (trip_id, route_id, numéro, catégorie, direction, headsign, ordre des gares, horaires)
TRIPS = [
    ("T891",  "IC1", "891",  "IC", 0, "Shkup",     ORDER,            T891),
    ("T892",  "IC1", "892",  "IC", 1, "Prishtinë", ORDER_892,        T892),
    ("T4201", "PEJ", "4201", "TL", 0, "Pejë",      ORDER_PEJ,        T4201),
    ("T761",  "PEJ", "761",  "IC", 0, "Pejë",      ORDER_PEJ,        T761),
    ("T760",  "PEJ", "760",  "IC", 1, "Prishtinë", ORDER_PEJ[::-1],  T760),
    ("T4200", "PEJ", "4200", "TL", 1, "Prishtinë", ORDER_PEJ[::-1],  T4200),
]
if not INCLUDE_SHKUP:
    TRIPS = [t for t in TRIPS if t[1] != "IC1"]
for tid, _, _, _, _, _, seq, times in TRIPS:
    assert len(seq) == len(times) and times == sorted(times), tid
    assert len(set(seq)) == len(seq) and set(seq) <= {x[0] for x in STOPS}, tid

# Tarifs en euros (cmimet-e-biletave) : matrices origine-destination, valables
# dans les deux sens. Une zone par gare tarifée (fares v1).
FARES_PEJ = {  # (a, b): prix, axe Prishtinë – Pejë
    ("PEJ", "PRI"): 3.00, ("PEJ", "FKO"): 2.80, ("PEJ", "BAR"): 2.50, ("PEJ", "DRE"): 2.20, ("PEJ", "KLI"): 0.80,
    ("KLI", "PRI"): 2.20, ("KLI", "FKO"): 1.80, ("KLI", "BAR"): 1.80, ("KLI", "DRE"): 1.20,
    ("DRE", "PRI"): 1.20, ("DRE", "FKO"): 0.80, ("DRE", "BAR"): 0.60,
    ("BAR", "PRI"): 0.60, ("BAR", "FKO"): 0.30,
    ("FKO", "PRI"): 0.30,
}
FARES_HAN = {  # axe Prishtinë – Hani i Elezit
    ("HAN", "PRI"): 2.50, ("HAN", "FKO"): 2.20, ("HAN", "LIP"): 1.80, ("HAN", "FER"): 1.20, ("HAN", "KAC"): 0.60,
    ("KAC", "PRI"): 2.20, ("KAC", "FKO"): 1.80, ("KAC", "LIP"): 1.50, ("KAC", "FER"): 0.60,
    ("FER", "PRI"): 1.50, ("FER", "FKO"): 1.20, ("FER", "LIP"): 0.80,
    ("LIP", "PRI"): 0.80, ("LIP", "FKO"): 0.60,
    ("FKO", "PRI"): 0.30,
}
AXES = {"IC1": {"PRI", "FKO", "LIP", "FER", "KAC", "HAN"},
        "PEJ": {"PRI", "FKO", "BAR", "DRE", "KLI", "PEJ"}}
FARES = {}
for tbl in (FARES_PEJ, FARES_HAN):
    for (a, b), price in tbl.items():
        assert FARES.get((a, b), price) == price  # PRI–FKO présent dans les deux
        FARES[(a, b)] = price
if not INCLUDE_SHKUP:
    AXES.pop("IC1")
    FARES = {k: v for k, v in FARES.items() if set(k) <= AXES["PEJ"]}
USED_STOPS = {sid for t in TRIPS for sid in t[6]}
FARE_ZONES = sorted({x for pair in FARES for x in pair})


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)

    write("agency.txt",
          ["agency_id", "agency_name", "agency_url", "agency_timezone",
           "agency_lang", "agency_phone", "agency_fare_url", "agency_email"],
          [["TRAINKOS", "Trainkos Sh.A.", "https://www.trainkos.com",
            "Europe/Belgrade", "sq", "+383 38 606 839",
            "https://www.trainkos.com/sherbimet/transporti-i-udhetareve/cmimet-e-biletave/",
            "marketing@trainkos.com"]])

    write("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon", "zone_id"],
          [[s[0], s[1], f"{s[2]:.5f}", f"{s[3]:.5f}", s[0] if s[0] in FARE_ZONES else ""]
           for s in STOPS if s[0] in USED_STOPS])

    timetable_url = "https://www.trainkos.com/sherbimet/transporti-i-udhetareve/orari-i-trenave/"
    routes = [["IC1", "TRAINKOS", "IC", "Prishtinë – Shkup", 2, "A52A2A", "FFFFFF",
               "Prishtinë – Fushë Kosovë – Lipjan – Ferizaj – Kaçanik – Hani i Elezit – Shkup", timetable_url, 2],
              ["PEJ", "TRAINKOS", "Pejë", "Prishtinë – Pejë", 2, "1F2A44", "FFFFFF",
               "Prishtinë – Fushë Kosovë – Drenas – Klinë – Pejë", timetable_url, 1]]
    write("routes.txt",
          ["route_id", "agency_id", "route_short_name", "route_long_name",
           "route_type", "route_color", "route_text_color", "route_desc",
           "route_url", "route_sort_order"],
          [r for r in routes if INCLUDE_SHKUP or r[0] != "IC1"])

    write("calendar.txt",
          ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
           "saturday", "sunday", "start_date", "end_date"],
          [["daily", 1, 1, 1, 1, 1, 1, 1, START, END]])

    write("trips.txt",
          ["route_id", "service_id", "trip_id", "trip_headsign",
           "trip_short_name", "direction_id"],
          [[r, "daily", tid, hs, f"{cat} {num}", d]
           for tid, r, num, cat, d, hs, _, _ in TRIPS])

    rows = []
    for tid, _, _, _, _, _, seq, times in TRIPS:
        for i, (sid, t) in enumerate(zip(seq, times), 1):
            rows.append([tid, t + ":00", t + ":00", sid, i, 0, 0, 1])
    write("stop_times.txt",
          ["trip_id", "arrival_time", "departure_time", "stop_id",
           "stop_sequence", "pickup_type", "drop_off_type", "timepoint"], rows)

    # Fares v1 : fare_attributes + fare_rules (origin/destination par zone)
    fare_id = lambda a, b: f"{a}-{b}"
    write("fare_attributes.txt",
          ["fare_id", "price", "currency_type", "payment_method", "transfers", "agency_id"],
          # payment_method : non précisé par Trainkos (hypothèse : 0 = à bord)
          [[fare_id(a, b), f"{p:.2f}", "EUR", 0, 0, "TRAINKOS"]
           for (a, b), p in sorted(FARES.items())])
    write("fare_rules.txt", ["fare_id", "route_id", "origin_id", "destination_id"],
          [[fare_id(a, b), r, o, d]
           for (a, b) in sorted(FARES) for r in AXES
           for (o, d) in ((a, b), (b, a))
           if {a, b} <= AXES[r]])

    # --- Fares v2 (en plus de v1) : un prix par couple de gares et par catégorie
    # de voyageur. Réductions : https://www.trainkos.com/sherbimet/transporti-i-udhetareve/beneficionet/
    names = {x[0]: x[1] for x in STOPS}
    ben_url = "https://www.trainkos.com/sherbimet/transporti-i-udhetareve/beneficionet/"
    # (id, nom, coefficient, défaut ?, url d'éligibilité)
    CATS = [("ADULT", "Udhëtar i rritur", 1.00, 1, ""),
            ("JOURNALIST_20", "Gazetar në vizitë zyrtare (zbritje 20%)", 0.80, 0, ben_url),
            ("DISCOUNT_50", "Nxënës, student, i moshuar mbi 65 vjeç, person me aftësi të kufizuara (zbritje 50%)", 0.50, 0, ben_url),
            ("FREE", "Udhëtim pa pagesë (veteranë të UÇK-së, familjarë të dëshmorëve, FSK, fëmijë nën 4 vjeç, punëtorë të Trainkos)", 0.00, 0, ben_url)]
    write("areas.txt", ["area_id", "area_name"], [[z, names[z]] for z in FARE_ZONES])
    write("stop_areas.txt", ["area_id", "stop_id"], [[z, z] for z in FARE_ZONES])
    write("fare_media.txt", ["fare_media_id", "fare_media_name", "fare_media_type"],
          [["paper", "Biletë (në stacion ose në tren)", 1]])
    write("rider_categories.txt",
          ["rider_category_id", "rider_category_name", "is_default_fare_category", "eligibility_url"],
          [[c[0], c[1], c[3], c[4]] for c in CATS])
    write("fare_products.txt",
          ["fare_product_id", "fare_product_name", "rider_category_id", "fare_media_id", "amount", "currency"],
          [[fare_id(a, b), f"{names[a]} – {names[b]}", c[0], "paper",
            f"{int(price * c[2] * 100 + 0.5) / 100:.2f}", "EUR"]
           for (a, b), price in sorted(FARES.items()) for c in CATS])
    write("fare_leg_rules.txt", ["leg_group_id", "from_area_id", "to_area_id", "fare_product_id"],
          [[fare_id(a, b), o, d, fare_id(a, b)]
           for (a, b) in sorted(FARES) for (o, d) in ((a, b), (b, a))])

    tr = []
    for sid, langs in TRANSLATIONS.items():
        if sid not in USED_STOPS:
            continue
        for lang, name in langs.items():
            tr.append(["stops", "stop_name", lang, name, sid, "", ""])
    tr += [["routes", "route_long_name", "en", "Pristina – Peja", "PEJ", "", ""]]
    if INCLUDE_SHKUP:
        tr += [["routes", "route_long_name", "en", "Pristina – Skopje", "IC1", "", ""]]
    for tid, _, _, _, _, hs, _, _ in TRIPS:
        en = {"Shkup": "Skopje", "Prishtinë": "Pristina", "Pejë": "Peja"}[hs]
        tr.append(["trips", "trip_headsign", "en", en, tid, "", ""])
        stop = {"Shkup": "SKP", "Prishtinë": "PRI", "Pejë": "PEJ"}[hs]
        for lang, name in TRANSLATIONS.get(stop, {}).items():
            if lang != "en":
                tr.append(["trips", "trip_headsign", lang, name, tid, "", ""])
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

    write("feed_info.txt",
          ["feed_publisher_name", "feed_publisher_url", "feed_lang",
           "default_lang", "feed_start_date", "feed_end_date", "feed_version",
           "feed_contact_email"],
          [["Community (based on trainkos.com public timetable)",
            "https://www.trainkos.com", "sq", "sq", START, END, "20261107", "marketing@trainkos.com"]])

    zpath = os.path.join(HERE, "gtfs-trainkos-light.zip")  # sans shapes ; shapes.sh produit gtfs-trainkos.zip
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT)):
            if fn.endswith(".txt"):
                z.write(os.path.join(OUT, fn), fn)
    print("OK ->", zpath)


if __name__ == "__main__":
    main()
