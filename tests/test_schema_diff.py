"""python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "skills/beautiful-prs/scripts"))
import schema_diff  # noqa: E402


def column(kind="INTEGER", **changes):
    return {"type": kind, "nullable": True, "pk": False, "unique": False,
            "default": None, "server_default": None, **changes}


def table(columns, fks=()):
    return {"columns": {"id": column(pk=True, nullable=False), **columns}, "uniques": [], "indexes": [],
            "fks": [{"cols": [c], "ref_table": t, "ref_cols": ["id"], "ondelete": ""} for c, t in fks]}


BASE = {"customer": table({"name": column("VARCHAR(80)")}),
        "invoice": table({"total": column("NUMERIC"), "coupon": column("VARCHAR(20)")}),
        "old": table({})}
HEAD = {"customer": table({"name": column("VARCHAR(80)")}),
        "invoice": table({"total": column("NUMERIC", nullable=False), "customer_id": column(nullable=False)},
                         [("customer_id", "customer")]),
        "discount": table({})}


class SchemaDiffTest(unittest.TestCase):
    def setUp(self):
        _, marks, _ = schema_diff.compute(BASE, HEAD)
        self.picture = schema_diff.archify(BASE, HEAD, marks)
        self.tables = {e["id"]: e for e in self.picture["entities"]}

    def test_every_change_is_marked(self):
        columns = {a["name"]: a.get("change") for a in self.tables["invoice"]["attributes"]}
        self.assertEqual(columns, {"id": None, "total": "modified", "coupon": "removed", "customer_id": "added"})
        self.assertEqual({t: e.get("change") for t, e in self.tables.items()},
                         {"customer": None, "invoice": "modified", "discount": "added", "old": "removed"})

    def test_changed_type_shows_what_it_was(self):
        total = next(a for a in self.tables["invoice"]["attributes"] if a["name"] == "total")
        self.assertEqual((total["previousType"], total["type"]), ("numeric", "numeric not null"))

    def test_untouched_columns_stay_out(self):
        self.assertEqual([a["name"] for a in self.tables["customer"]["attributes"]], ["id"])

    def test_new_link_points_from_the_parent(self):
        (link,) = self.picture["relationships"]
        self.assertEqual((link["from"], link["to"], link["change"]), ("customer", "invoice", "added"))

    def test_no_change_says_so(self):
        self.assertEqual(schema_diff.diff(BASE, BASE), "No schema change.\n")

    def test_one_row_per_column(self):
        head = {**BASE, "invoice": table({**BASE["invoice"]["columns"], "ref": column(unique=True),
                                          "customer_id": column()}, [("customer_id", "customer")])}
        head["invoice"]["uniques"] = ["ref"]
        rows, _, _ = schema_diff.compute(BASE, head)
        self.assertEqual([r[1:3] for r in rows], [("customer_id", "added"), ("ref", "added")])
        self.assertIn("FK → customer.id", rows[0][4])

    def test_mermaid_and_table(self):
        text = schema_diff.diff(BASE, HEAD)
        self.assertIn('integer customer_id FK "NEW"', text)
        self.assertIn("| `invoice` | `coupon` | removed |", text)


if __name__ == "__main__":
    unittest.main()
