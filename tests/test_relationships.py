import json
import sys
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import Polygon, box, shape

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from postal_polygon_check import (
    check_spatial_relationship,
    feature_name,
    slugify,
    write_zone_outputs,
)


class RelationshipTests(unittest.TestCase):
    def test_completely_inside(self):
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 1, 1), box(-1, -1, 2, 2)),
            "Completely Inside",
        )

    def test_disjoint(self):
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 1, 1), box(5, 5, 6, 6)),
            "Disjoint",
        )

    def test_touching(self):
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 1, 1), box(1, 0, 2, 1)),
            "Touches",
        )

    def test_under_20_percent(self):
        # 10% of the 10x10 square is inside the zone.
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 10, 10), box(-100, 0, 1, 10)),
            "Inside by 20% or less",
        )

    def test_20_to_50_percent(self):
        # 25% of the 10x10 square is inside.
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 10, 10), box(-100, 0, 2.5, 10)),
            "Inside by 20-50%",
        )

    def test_50_percent_or_more(self):
        # 60% of the 10x10 square is inside.
        self.assertEqual(
            check_spatial_relationship(box(0, 0, 10, 10), box(-100, 0, 6, 10)),
            "Inside by 50% or more",
        )

    def test_empty(self):
        self.assertEqual(
            check_spatial_relationship(Polygon(), box(-1, -1, 2, 2)),
            "(Blanks)",
        )


class OutputTests(unittest.TestCase):
    def test_zone_name_from_property_key(self):
        feature = {"properties": {"East of Christie": ""}, "geometry": None}
        self.assertEqual(feature_name(feature, 0), "East of Christie")

    def test_slugify(self):
        self.assertEqual(slugify("East of Christie"), "east-of-christie")

    def test_writes_csv_and_filtered_geojson(self):
        zone = {
            "type": "Feature",
            "properties": {"Zone A": ""},
            "geometry": box(-1, -1, 2, 2).__geo_interface__,
        }
        inside = {
            "type": "Feature",
            "properties": {"ZIP": "A1A1A1"},
            "geometry": box(0, 0, 1, 1).__geo_interface__,
        }
        outside = {
            "type": "Feature",
            "properties": {"ZIP": "Z9Z9Z9"},
            "geometry": box(10, 10, 11, 11).__geo_interface__,
        }
        with tempfile.TemporaryDirectory() as tmp:
            summary = write_zone_outputs(
                zone,
                0,
                [inside, outside],
                [
                    shape(inside["geometry"]),
                    shape(outside["geometry"]),
                ],
                Path(tmp),
            )
            self.assertEqual(summary["non_disjoint"], 1)
            self.assertEqual(summary["relationships"]["Completely Inside"], 1)
            csv_text = (Path(tmp) / summary["csv"]).read_text()
            self.assertIn("A1A1A1,Completely Inside", csv_text)
            self.assertIn("Z9Z9Z9,Disjoint", csv_text)
            data = json.loads((Path(tmp) / summary["geojson"]).read_text())
            self.assertEqual([f["properties"]["ZIP"] for f in data["features"]],
                             ["A1A1A1"])


if __name__ == "__main__":
    unittest.main()
