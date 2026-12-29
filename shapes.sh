#!/usr/bin/env bash
# gtfs-trainkos-light.zip -> gtfs-trainkos.zip, with shapes from pfaedle + OSM.
# Override PFAEDLE and PFAEDLE_CFG if pfaedle is not in ../_tools.
set -euo pipefail
cd "$(dirname "$0")"

PFAEDLE="${PFAEDLE:-$(command -v pfaedle || echo ../_tools/pfaedle/build/pfaedle)}"
CFG="${PFAEDLE_CFG:-../_tools/pfaedle/pfaedle.cfg}"
OSM="work/rail.osm.gz"   # cached; delete it to download again
OUT="gtfs-trainkos.zip"

mkdir -p work
# download again if the stops change, the bounding box depends on them
STOPS_SUM=$(unzip -p gtfs-trainkos-light.zip stops.txt | cksum)
if [ ! -f "$OSM" ] || [ "$(cat work/stops.cksum 2>/dev/null)" != "$STOPS_SUM" ]; then
	echo "Building Overpass query..."
	"$PFAEDLE" -c "$CFG" -m rail --overpass gtfs-trainkos-light.zip > work/rail-query.xml
	echo "Downloading rail data from Overpass (about a minute)..."
	# Overpass answers 406 without a User-Agent
	curl -fsS --retry 4 --retry-delay 20 --retry-all-errors -A "gtfs-trainkos/1.0" -H "Accept-Encoding: gzip" \
		--data @work/rail-query.xml 'https://overpass-api.de/api/interpreter' -o "$OSM.tmp"
	mv "$OSM.tmp" "$OSM"
	echo "$STOPS_SUM" > work/stops.cksum
fi

echo "Running pfaedle..."
# work on a copy so a failure keeps the previous zip
FINAL="$OUT"; OUT="work/shapes-tmp.zip"
cp gtfs-trainkos-light.zip "$OUT"
"$PFAEDLE" -c "$CFG" -m rail -x "$OSM" --inplace "$OUT"
# drop repeated shape points (validator: equal_shape_distance_same_coordinates)
python3 -I - "$OUT" <<'PY'
import csv, io, sys, zipfile
path = sys.argv[1]
with zipfile.ZipFile(path) as z:
    files = {n: z.read(n) for n in z.namelist()}
# pfaedle empties the fare files and drops extra files and columns: restore
with zipfile.ZipFile("gtfs-trainkos-light.zip") as z:
    for n in z.namelist():
        if n not in files or n.startswith("fare_") or n == "stops.txt":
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

# pfaedle writes one shape per train, merge identical ones
points = {}
for r in out[1:]:
    points.setdefault(r[i_id], []).append(tuple(v for i, v in enumerate(r) if i not in (i_id, head.index("shape_pt_sequence"))))
first, alias = {}, {}
for sid, pts in sorted(points.items()):
    alias[sid] = first.setdefault(tuple(pts), sid)
out = [head] + [r for r in out[1:] if alias[r[i_id]] == r[i_id]]
buf = io.StringIO(); csv.writer(buf, lineterminator="\n").writerows(out)
files["shapes.txt"] = buf.getvalue().encode("utf-8")
trips = list(csv.reader(io.StringIO(files["trips.txt"].decode("utf-8"))))
i_s = trips[0].index("shape_id")
for r in trips[1:]:
    r[i_s] = alias[r[i_s]]
buf = io.StringIO(); csv.writer(buf, lineterminator="\n").writerows(trips)
files["trips.txt"] = buf.getvalue().encode("utf-8")
files["licenses.txt"] = files["licenses.txt"].rstrip(b"\n") + b"\nshapes,ODbL-1.0\n"
with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in files.items():
        z.writestr(n, b)
print(f"shapes.txt: {len(rows) - 1} -> {len(out) - 1} points")
PY
mv "$OUT" "$FINAL"; OUT="$FINAL"
echo "Wrote $OUT ($(wc -c < "$OUT" | tr -d ' ') bytes)"
