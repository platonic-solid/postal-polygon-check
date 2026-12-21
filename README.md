# postal-polygon-check

> **New here?** Read the [plain-English explainer](EXPLAINER.md) — the big picture, diagrams and screenshots — or the [agent notes](AGENTS.md).

Given a GeoJSON of postal-code polygons and a GeoJSON of larger district
boundaries, classify how each postal code overlaps each district and export
matching maps.

This is a cleaned-up version of a 2024 Toronto postal-code mapping script
(`PolygonInPolygonPythonScript`) written for a local mapping project. The original script
used GeoPandas and hard-coded filenames; this version keeps the same
classification thresholds, removes the GeoPandas dependency, fixes a few edge
cases, and packages the data and CLI together.

## Screenshots

The example outputs below classify Toronto postal-code polygons against three
neighbourhood boundaries, then plot the non-disjoint polygons on a map.

| West of Parkside | Christie to Parkside | East of Christie |
| --- | --- | --- |
| ![Parkside to Humber](docs/parkside-humber.png) | ![Christie to Parkside](docs/christie-parkside.png) | ![Christie to St George](docs/christie-st-george.png) |

## Install

Requires Python 3.10+ and Shapely 2.1+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

> Shapely 2.0.x can fail on NumPy 2.x with `ufunc 'create_collection' not
> supported`; installing Shapely 2.1+ avoids that mismatch.

## Usage

Run the bundled Toronto example:

```bash
.venv/bin/python postal_polygon_check.py
```

Outputs go to `outputs/`:

```text
outputs/
  results-east-of-christie.csv
  results-christie-to-parkside.csv
  results-west-of-parkside.csv
  boundary-east-of-christie.geojson
  boundary-christie-to-parkside.geojson
  boundary-west-of-parkside.geojson
  summary.json
```

Look up one postal code across all zones:

```bash
.venv/bin/python postal_polygon_check.py --lookup M5T2H7
```

```text
M5T2H7	East of Christie	Completely Inside
M5T2H7	Christie to Parkside	Disjoint
M5T2H7	West of Parkside	Disjoint
```

Use your own files:

```bash
.venv/bin/python postal_polygon_check.py \
  --zones data/toronto3sections.geojson \
  --postal data/torontoLDUs.geojson \
  --out outputs
```

Inputs must be GeoJSON `FeatureCollection`s. The postal file needs a `ZIP`
property; zone names are read from a `name`/`zone` property, or from a property
key such as `{"East of Christie": ""}` (the format used by the bundled Toronto
zones).

## Classification rules

For each postal polygon and zone, the script reports one of:

| Relation | Meaning |
| --- | --- |
| `Completely Inside` | The postal polygon is entirely within the zone |
| `Touches` | Boundaries meet, with zero-area overlap |
| `Inside by 20% or less` | More than 0% and at most 20% of the postal polygon's area is inside |
| `Inside by 20-50%` | More than 20% and less than 50% is inside |
| `Inside by 50% or more` | At least 50% is inside, but the polygon is not completely contained |
| `Disjoint` | No intersection at all |
| `(Blanks)` | Empty geometry |

The bundled result distribution is:

| Zone | Non-disjoint postal polygons | Total |
| --- | ---: | ---: |
| East of Christie | 2,146 | 48,349 |
| Christie to Parkside | 3,636 | 48,349 |
| West of Parkside | 1,586 | 48,349 |

## Data

- `data/toronto3sections.geojson` — three hand-drawn Toronto zones used for the
  original 2024 project (East of Christie, Christie to Parkside, West of Parkside).
- `data/torontoLDUs.geojson` — 48,349 Toronto postal-code polygon features
  (LDU snapshot from 2024, keyed by `ZIP`).
- `docs/*.png` — maps generated from the original outputs.

Related datasets (Canada-wide postal-code points, FSA boundaries, Toronto
wards/neighbourhoods, census helpers, and more) are archived in
[`platonic-solid/canadian-postal-geodata`](https://github.com/platonic-solid/canadian-postal-geodata).

The postal polygons are a 2024 snapshot and may not reflect current postal
boundaries. The same `torontoLDUs.geojson` was published in the author's
[`leaflets`](https://github.com/platonic-solid/leaflets) repo; verify the data's
source and terms before commercial reuse.

## What was reviewed and fixed

- **Prepared geometry:** each zone is prepared once and reused for all 48k
  postal polygons; the full Toronto run takes about 2 seconds.
- **Invalid geometry:** 5 of the 48,349 postal polygons have self-intersections.
  They are repaired with Shapely's `make_valid` before testing instead of
  crashing or producing misleading topology.
- **Unreachable branch:** the original `Touches` branch came after `intersects`
  and could never run. Touches is now checked before area overlap, and the
  redundant unreachable `Intersects` branch was removed.
- **Dependency mismatch:** GeoPandas is no longer needed; the script uses
  Shapely and the standard library only. Shapely >= 2.1 is required for NumPy 2
  compatibility.
- **Hard-coded paths:** the CLI accepts `--zones`, `--postal`, `--out`, and
  `--lookup`; filenames are derived from zone names instead of fixed
  `Results1.csv` names.
- **Sanity checks:** the bundled data was audited during cleanup: all 48,349
  postal features have unique `ZIP` values, and all three zones are valid
  polygons.

## Limits

- This works on **postal-code polygons**, not raw street addresses. To check an
  arbitrary address, geocode it to a postal code (or point) first; geocoding is
  outside this script's scope.
- Area ratios are computed in GeoJSON longitude/latitude degrees. Over a small
  city area that is fine for the 20%/50% buckets, but it is not a survey-grade
  equal-area calculation.
- A postal polygon is classified independently against each zone; overlap
  percentages are relative to that postal polygon's own area.
- Lookups assume one feature per `ZIP`; the bundled file satisfies that.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

## License

MIT — see [`LICENSE`](LICENSE). See the data note above for the bundled Toronto
dataset.
