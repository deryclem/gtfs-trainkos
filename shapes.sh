#!/usr/bin/env bash
# Adds shapes.txt (map-matched on OpenStreetMap rail with pfaedle) to the feed.
# Reads gtfs-trainkos-light.zip, writes gtfs-trainkos.zip (same feed plus shapes). Run generate.py first.
#
# Usage: ./shapes.sh
# Env:   PFAEDLE      pfaedle binary (default: pfaedle in PATH, else ../_tools/pfaedle/build/pfaedle)
#        PFAEDLE_CFG  pfaedle.cfg (default: ../_tools/pfaedle/pfaedle.cfg)
set -euo pipefail
cd "$(dirname "$0")"

PFAEDLE="${PFAEDLE:-$(command -v pfaedle || echo ../_tools/pfaedle/build/pfaedle)}"
CFG="${PFAEDLE_CFG:-../_tools/pfaedle/pfaedle.cfg}"
OSM="work/rail.osm.gz"   # cached; delete it to download again
OUT="gtfs-trainkos.zip"

mkdir -p work
if [ ! -f "$OSM" ]; then
	echo "Building Overpass query..."
	"$PFAEDLE" -c "$CFG" -m rail --overpass gtfs-trainkos-light.zip > work/rail-query.xml
	echo "Downloading rail data from Overpass (about a minute)..."
	# Overpass answers 406 without a User-Agent
	curl -fsS --retry 4 --retry-delay 20 --retry-all-errors -A "gtfs-trainkos/1.0" -H "Accept-Encoding: gzip" \
		--data @work/rail-query.xml 'https://overpass-api.de/api/interpreter' -o "$OSM.tmp"
	mv "$OSM.tmp" "$OSM"
fi

echo "Running pfaedle..."
cp gtfs-trainkos-light.zip "$OUT"
"$PFAEDLE" -c "$CFG" -m rail -x "$OSM" --inplace "$OUT"
# pfaedle can emit consecutive points with identical coordinates and distance
# (validator warning equal_shape_distance_same_coordinates): drop them.
python3 -I - "$OUT" <<'PY'
import csv, io, sys, zipfile
path = sys.argv[1]
with zipfile.ZipFile(path) as z:
    files = {n: z.read(n) for n in z.namelist()}
# pfaedle rewrites the GTFS files it knows and empties the fares tables: restore
# them (and any file it dropped) from the light feed.
with zipfile.ZipFile("gtfs-trainkos-light.zip") as z:
    for n in z.namelist():
        if n not in files or n.startswith("fare_"):
            files[n] = z.read(n)
rows = list(csv.reader(io.StringIO(files["shapes.txt"].decode("utf-8"))))
head, out, prev = rows[0], [rows[0]], {}
i_id, i_la, i_lo, i_d = (head.index(c) for c in ("shape_id", "shape_pt_lat", "shape_pt_lon", "shape_dist_traveled"))
for r in rows[1:]:
    key = (r[i_la], r[i_lo], r[i_d])
    if prev.get(r[i_id]) == key:
        continue
    prev[r[i_id]] = key
    out.append(r)
buf = io.StringIO(); csv.writer(buf, lineterminator="\n").writerows(out)
files["shapes.txt"] = buf.getvalue().encode("utf-8")
with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in files.items():
        z.writestr(n, b)
print(f"shapes.txt: {len(rows) - 1} -> {len(out) - 1} points")
PY
echo "Wrote $OUT ($(wc -c < "$OUT" | tr -d ' ') bytes)"
