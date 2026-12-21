# AGENTS.md — postal-polygon-check

Machine-readable summary for AI agents.

## What this is

- **Kind:** Python CLI script (single file `postal_polygon_check.py`) + bundled
  Toronto GeoJSON data + generated maps.
- **Does:** classifies each postal-code polygon against each district boundary
  by overlap relation; exports CSV per zone, boundary GeoJSON per zone,
  `summary.json`, and plots non-disjoint polygons.
- **License:** MIT (data caveats below). Cleaned-up 2024 Toronto mapping script
  (`PolygonInPolygonPythonScript`).

## Requirements

Python 3.10+ and **Shapely 2.1+** (`requirements.txt`). Shapely 2.0.x fails on
NumPy 2.x with `ufunc 'create_collection' not supported`. Optional matplotlib
not needed for the core classification; the map screenshots are pre-made in
`docs/`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python postal_polygon_check.py                 # bundled Toronto example
.venv/bin/python postal_polygon_check.py --lookup M5T2H7
.venv/bin/python postal_polygon_check.py --zones data/toronto3sections.geojson \
  --postal data/torontoLDUs.geojson --out outputs
```

## Inputs / outputs

- Inputs are GeoJSON `FeatureCollection`s.
  - postal: needs property `ZIP` (e.g. `data/torontoLDUs.geojson`, 48,349 features)
  - zones: name from `name`/`zone` property, or from a property key like
    `{"East of Christie": ""}` (bundled `data/toronto3sections.geojson`, 3 zones)
- Outputs (`outputs/` by default): `results-<zone>.csv`,
  `boundary-<zone>.geojson`, `summary.json`.
- CLI flags: `--zones`, `--postal`, `--out`, `--lookup <ZIP>`.

## Classification labels (exact strings)

`Completely Inside` · `Touches` · `Inside by 20% or less` ·
`Inside by 20-50%` · `Inside by 50% or more` · `Disjoint` · `(Blanks)`.

Rules: Touches is checked BEFORE area overlap (zero-area intersection);
otherwise ratio = overlap area / postal polygon area:
>0 and ≤0.20 → "Inside by 20% or less"; >0.20 and <0.50 → "Inside by 20-50%";
≥0.50 (but not fully contained) → "Inside by 50% or more"; contained →
"Completely Inside"; empty geometry → "(Blanks)".

## Bundled results (verified numbers)

| Zone | Non-disjoint | Total |
|---|---:|---:|
| East of Christie | 2,146 | 48,349 |
| Christie to Parkside | 3,636 | 48,349 |
| West of Parkside | 1,586 | 48,349 |

Lookup example: `M5T2H7` → East of Christie: Completely Inside; Christie to
Parkside: Disjoint; West of Parkside: Disjoint.
Full Toronto run ≈ 2 seconds (prepared geometry reused).

## Implementation notes

- `make_valid` repairs invalid geometry — 5 of 48,349 polygons self-intersect.
- Zones prepared once with Shapely `prep()` and reused.
- `Touches` branch moved before `intersects` (original branch was unreachable).

## Data / caveats

- `data/torontoLDUs.geojson` (48,349) and `data/toronto3sections.geojson` are
  2024 snapshots — verify source/terms before commercial reuse.
- Same `torontoLDUs.geojson` also lives in `platonic-solid/leaflets`.
- Related datasets in `platonic-solid/canadian-postal-geodata`.
- Docs maps: `docs/parkside-humber.png`, `docs/christie-parkside.png`,
  `docs/christie-st-george.png`; `docs/diagram-classify.svg`;
  `docs/screenshot-lookup.png` (terminal capture of documented lookup output).

## Files

```
postal_polygon_check.py   the script
data/toronto3sections.geojson   three hand-drawn zones
data/torontoLDUs.geojson        48,349 postal polygons (ZIP)
docs/*.png                       example maps
docs/diagram-classify.svg        classification ladder + pipeline
docs/screenshot-lookup.png       lookup output capture
tests/                           tests
EXPLAINER.md, README.md, LICENSE, requirements.txt
icon.svg / icon.png              repo icon
```
