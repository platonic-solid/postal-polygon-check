# What is this? — postal-polygon-check

**In one sentence:** given a map of **postal-code shapes** and a map of
**district boundaries**, it tells you how much of each postal code falls inside
each district — and draws matching maps.

## The idea, in everyday terms

A postal code (like `M5T 2H7`) is a little patch of ground. A neighbourhood,
ward or district is a bigger patch of ground. Drawing both on a map and asking
"does this postal code belong to that district?" is harder than it sounds —
postal-code boundaries don't line up neatly with district boundaries. A postal
patch might be **completely inside** a district, halfway in, barely touching,
or not in it at all.

This script takes two map files and, for **every postal-code polygon × every
district**, reports which of those cases it is. Then it plots the ones that
are not completely outside, so you can see them.

## The classification ladder

![How each postal polygon is classified against a zone](docs/diagram-classify.svg)

| Relation | Meaning |
| --- | --- |
| `Completely Inside` | the postal polygon is entirely within the zone |
| `Touches` | boundaries meet, with zero-area overlap |
| `Inside by 20% or less` | more than 0% and at most 20% of the polygon's area is inside |
| `Inside by 20-50%` | more than 20% and less than 50% is inside |
| `Inside by 50% or more` | at least 50% is inside, but not fully contained |
| `Disjoint` | no intersection at all |
| `(Blanks)` | empty geometry |

## The actual output maps

The example outputs below classify Toronto postal-code polygons against three
hand-drawn neighbourhood boundaries, then plot the non-disjoint polygons:

| West of Parkside | Christie to Parkside | East of Christie |
| --- | --- | --- |
| ![Parkside to Humber](docs/parkside-humber.png) | ![Christie to Parkside](docs/christie-parkside.png) | ![Christie to St George](docs/christie-st-george.png) |

And the one-postal-code lookup:

![postal lookup in the terminal](docs/screenshot-lookup.png)

## The bundled numbers

| Zone | Non-disjoint postal polygons | Total |
| --- | ---: | ---: |
| East of Christie | 2,146 | 48,349 |
| Christie to Parkside | 3,636 | 48,349 |
| West of Parkside | 1,586 | 48,349 |

## How to use it

Requires Python 3.10+ and Shapely 2.1+ (Shapely 2.0.x fails on NumPy 2.x with
`ufunc 'create_collection' not supported`):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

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

## What was reviewed and fixed

- **Prepared geometry:** each zone is prepared once and reused for all 48k
  postal polygons; the full Toronto run takes about 2 seconds.
- **Invalid geometry:** 5 of the 48,349 postal polygons have self-intersections;
  they are repaired with Shapely's `make_valid` before testing.
- **Unreachable branch:** the original `Touches` check came after `intersects`
  and could never run. Now `Touches` is checked before area overlap, and the
  redundant branch was removed.

## Data & caveats

- `data/toronto3sections.geojson` — the three hand-drawn Toronto zones from the
  original 2024 project.
- `data/torontoLDUs.geojson` — 48,349 Toronto postal-code polygons (2024 LDU
  snapshot, keyed by `ZIP`).
- The postal polygons are a **2024 snapshot** and may not match current postal
  boundaries. Verify the data's source and terms before commercial reuse.
- Related datasets (Canada-wide postal-code points, FSA boundaries, Toronto
  wards and neighbourhoods, census helpers) are archived in
  [`platonic-solid/canadian-postal-geodata`](https://github.com/platonic-solid/canadian-postal-geodata).
- The same `torontoLDUs.geojson` is also published in the author's
  [`leaflets`](https://github.com/platonic-solid/leaflets) repo.
