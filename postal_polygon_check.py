#!/usr/bin/env python3
"""Classify postal-code polygons against larger district boundaries.

For each feature in a zones GeoJSON and each feature in a postal-code GeoJSON,
compute how much of the postal polygon lies inside the zone. Outputs one CSV
and one filtered GeoJSON per zone, and can look up a single postal code.

Example:
    python3 postal_polygon_check.py
    python3 postal_polygon_check.py --lookup M5T2H7
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

from shapely.geometry import shape
from shapely.prepared import prep
from shapely import make_valid

HERE = Path(__file__).resolve().parent
DEFAULT_ZONES = HERE / "data" / "toronto3sections.geojson"
DEFAULT_POSTAL = HERE / "data" / "torontoLDUs.geojson"
DEFAULT_OUT = HERE / "outputs"


def check_spatial_relationship(sub_geom, larger_geom, prepared_larger=None) -> str:
    """Return the relationship label for one postal polygon vs one zone."""
    if sub_geom is None or sub_geom.is_empty:
        return "(Blanks)"
    prepared = prepared_larger if prepared_larger is not None else prep(larger_geom)
    if prepared.contains(sub_geom):
        return "Completely Inside"
    if not prepared.intersects(sub_geom):
        return "Disjoint"
    if prepared.touches(sub_geom):
        return "Touches"

    sub_area = sub_geom.area
    if sub_area <= 0:
        return "(Blanks)"
    intersection_area = sub_geom.intersection(larger_geom).area
    percentage = (intersection_area / sub_area) * 100
    if percentage <= 20:
        return "Inside by 20% or less"
    if percentage < 50:
        return "Inside by 20-50%"
    return "Inside by 50% or more"


def load_features(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if data.get("type") == "FeatureCollection":
        return list(data.get("features", []))
    if data.get("type") == "Feature":
        return [data]
    raise ValueError(f"{path}: expected a GeoJSON FeatureCollection")


def feature_name(feature: dict[str, Any], index: int) -> str:
    props = feature.get("properties") or {}
    for key in ("name", "Name", "ZONE", "zone", "district"):
        value = props.get(key)
        if value:
            return str(value)
    # The original Toronto zones store the label as a property key with an
    # empty value, e.g. {"East of Christie": ""}.
    for key in props:
        if key not in {"tessellate", "extrude", "visibility", "ZIP", "VERTICES"} and key:
            return str(key)
    return f"zone-{index + 1}"


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "zone"


def geometry(feature: dict[str, Any]):
    geom = feature.get("geometry")
    if not geom:
        return None
    result = shape(geom)
    if not result.is_valid:
        result = make_valid(result)
    return result


def write_zone_outputs(
    zone_feature: dict[str, Any],
    zone_index: int,
    postal_features: list[dict[str, Any]],
    postal_geoms: list[Any],
    out_dir: Path,
) -> dict[str, Any]:
    zone_name = feature_name(zone_feature, zone_index)
    zone_geom = geometry(zone_feature)
    if zone_geom is None:
        raise ValueError(f"zone {zone_name!r} has no geometry")
    prepared_zone = prep(zone_geom)

    rows: list[tuple[str, str]] = []
    counts: dict[str, int] = {}
    kept: list[dict[str, Any]] = []

    for feature, geom in zip(postal_features, postal_geoms):
        relationship = check_spatial_relationship(geom, zone_geom, prepared_zone)
        zip_code = str((feature.get("properties") or {}).get("ZIP", ""))
        rows.append((zip_code, relationship))
        counts[relationship] = counts.get(relationship, 0) + 1
        if relationship != "Disjoint":
            kept.append(feature)

    slug = slugify(zone_name)
    csv_path = out_dir / f"results-{slug}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["ZIP", "relationship"])
        writer.writerows(rows)

    geojson_path = out_dir / f"boundary-{slug}.geojson"
    collection = {
        "type": "FeatureCollection",
        "name": f"Postal polygons in {zone_name}",
        "features": kept,
    }
    with geojson_path.open("w", encoding="utf-8") as fh:
        json.dump(collection, fh, ensure_ascii=False)

    return {
        "zone": zone_name,
        "index": zone_index + 1,
        "total": len(rows),
        "non_disjoint": len(kept),
        "relationships": counts,
        "csv": csv_path.name,
        "geojson": geojson_path.name,
    }


def lookup_postal(
    code: str,
    zones: list[dict[str, Any]],
    postal_by_zip: dict[str, Any],
) -> list[tuple[str, str, str]]:
    target = code.replace(" ", "").upper()
    geom = postal_by_zip.get(target)
    if geom is None:
        raise SystemExit(f"postal code {code!r} not found")
    results: list[tuple[str, str, str]] = []
    for index, zone_feature in enumerate(zones):
        zone_name = feature_name(zone_feature, index)
        zone_geom = geometry(zone_feature)
        prepared_zone = prep(zone_geom)
        relationship = check_spatial_relationship(geom, zone_geom, prepared_zone)
        results.append((target, zone_name, relationship))
    return results


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Classify postal-code polygons against district boundaries."
    )
    parser.add_argument("--zones", type=Path, default=DEFAULT_ZONES,
                        help="GeoJSON with larger zone polygons")
    parser.add_argument("--postal", type=Path, default=DEFAULT_POSTAL,
                        help="GeoJSON with postal-code polygons (ZIP property)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help="directory for results CSVs and filtered GeoJSON")
    parser.add_argument("--lookup", metavar="POSTAL_CODE",
                        help="print the relationship to each zone for one code")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    zones = load_features(args.zones)
    postal_features = load_features(args.postal)
    postal_geoms = [geometry(feature) for feature in postal_features]

    if args.lookup:
        postal_by_zip = {
            str((feature.get("properties") or {}).get("ZIP", "")).replace(" ", "").upper(): geom
            for feature, geom in zip(postal_features, postal_geoms)
        }
        for code, zone_name, relationship in lookup_postal(
            args.lookup, zones, postal_by_zip
        ):
            print(f"{code}\t{zone_name}\t{relationship}")
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    print(f"zones: {len(zones)}  postal polygons: {len(postal_features)}")
    for index, zone in enumerate(zones):
        summary = write_zone_outputs(
            zone, index, postal_features, postal_geoms, args.out
        )
        summaries.append(summary)
        print(
            f"[{index + 1}/{len(zones)}] {summary['zone']}: "
            f"{summary['non_disjoint']}/{summary['total']} non-disjoint "
            f"({summary['csv']}, {summary['geojson']})"
        )

    (args.out / "summary.json").write_text(
        json.dumps(summaries, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
