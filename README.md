# gtfs-trainkos

Unofficial [GTFS](https://gtfs.org) schedule feed for Trainkos Sh.A., the passenger railway operator of Kosovo.

[Download `gtfs-trainkos.zip`](./gtfs-trainkos.zip)

## Content

| Route | Trains |
|---|---|
| Prishtinë – Pejë | 4201, 761 (to Pejë), 760, 4200 (to Prishtinë) |
| Prishtinë – Fushë Kosovë | 4401, 4402 (short workings, same route in the feed) |

Prishtinë – Shkup (Skopje), trains 891/892, is shown as out of service on [trainkos.com](https://www.trainkos.com/orari/detajet/2) and is not in the feed. The generator reads that page on every run and includes the line again if times are published there, under route `IC1`.

- **Stops**: coordinates from OpenStreetMap, Albanian names. English, Macedonian and Serbian names for some stations, where OSM, Wikidata or Wikipedia attest them.
- **UIC codes**: `uic_code` in `stops.txt` (not part of GTFS), from the [Serbian station directory](https://web.archive.org/web/20220121003345id_/https://www.srbcargo.rs/wp-content/uploads/2022/01/Tarifa-Deo-3-Imenik-zeleznickih-stanica-Srbije-13.01.2022..pdf). Empty for Shkolla Ekonomike, Qarrat and Aqarevë, where none was found.
- **Fares**: the published EUR prices between Prishtinë, Fushë Kosovë, Bardh, Drenas, Klinë and Pejë, in both GTFS-Fares v1 and v2. Other stops have no published fare. Reduced fares are computed from the percentages on the benefits page.
- **Shapes**: matched on OpenStreetMap rail with [pfaedle](https://github.com/ad-freiburg/pfaedle).
- **Timezone**: `Europe/Belgrade` (same offset as Kosovo; `Europe/Pristina` is not an IANA identifier).

## Rebuilding

```sh
python3 generate.py   # reads trainkos.com, writes gtfs/ and gtfs-trainkos-light.zip
./shapes.sh           # adds shapes.txt, writes gtfs-trainkos.zip
```

`generate.py` uses the Python standard library only. It stops with an error, without updating the feed, if a station name is unknown, if a page is only partly readable, or if the timetable pages and the site's search API disagree. This applies to both lines. Downloaded pages are kept in `sources_out/`.

`shapes.sh` needs pfaedle (in `PATH`, or built in `../_tools/pfaedle`). It downloads the rail network from Overpass once and caches it in `work/`.

A [GitHub Action](.github/workflows/generate.yml) runs both steps every Monday, checks the result with the [MobilityData GTFS Validator](https://github.com/MobilityData/gtfs-validator) and commits the feed. If a step fails or the validator reports an error, the previous feed stays in place.

## Known limitations

- Trainkos publishes no validity period. The calendar covers 90 days from the generation date, every day, so an old copy of the feed expires.
- The site notes that times may differ on weekends and holidays without saying how. The feed uses the same times every day.
- Cancellations and strikes are not reflected.
- Arrival and departure times are identical, since only one time per stop is published.
- The 20 % return-ticket discount, monthly tickets, dog tickets and surcharges are not modelled.

## Sources

- Timetables: [trainkos.com](https://www.trainkos.com/orari/detajet/1)
- Fares and benefits: [passenger transport page](https://www.trainkos.com/sherbimet/transporti-i-udhtarve)
- Coordinates and shapes: [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL
- Translations: OpenStreetMap, [Wikidata](https://www.wikidata.org), [Wikipedia](https://www.wikipedia.org)

## License

Feed data is released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Station coordinates and shapes come from OpenStreetMap and are under [ODbL](https://opendatacommons.org/licenses/odbl/).
