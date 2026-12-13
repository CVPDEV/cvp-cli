import copy
from pathlib import Path
from unittest import TestCase

from cvp_cli.expression import ExpressionReference
from cvp_cli.pack import PackError, load_pack, read_cases

SAMPLE = Path(__file__).resolve().parents[1] / "examples/expressions"
DIGEST = "b987ba7f12a5223b1cb9baf74f5740eac6153cb1df2b8b17ba61919cdf24d8fd"


class ExpressionPackTest(TestCase):
    def setUp(self):
        manifest, docs, _, _ = load_pack(SAMPLE, manifest_sha256=DIGEST)
        self.profile = ExpressionReference(manifest["bindings"], docs)
        self.cases = read_cases(docs["cases.json"])

    def test_all_sample_cases(self):
        self.assertEqual(len(self.cases), 20)
        for case in self.cases:
            self.assertEqual(self.profile.replay(case["inputs"]), case["expected"])

    def test_reject_scope_and_pin_drift(self):
        with self.assertRaises(PackError):
            ExpressionReference(dict(self.profile.pins, snapshot="changed"), {})
        for field, value in [("role", "point"), ("quantity_kind", "pressure"),
                             ("value", "NaN"), ("to", "cx:cm"), ("from", "km")]:
            with self.assertRaises(PackError):
                self.profile.replay(dict(self.cases[0]["inputs"], **{field: value}))

    def test_live_response_must_match_input_and_snapshot(self):
        i = self.cases[0]["inputs"]
        pins = self.profile.pins
        result = dict(self.cases[0]["expected"], input={k: i[k] for k in ("quantity_kind", "role", "value")},
                      snapshot={"version": pins["snapshot"], "content_digest": pins["definition_sha256"]})
        result.update({key: {"expression": i[key]} for key in ("from", "to")})
        row = dict(result=result, coverage_sha256=pins["coverage_sha256"])
        self.assertEqual(self.profile.observe(row, i), self.cases[0]["expected"])
        for field in ("snapshot", "input", "from", "to"):
            bad = copy.deepcopy(row)
            bad["result"][field] = {}
            with self.assertRaises(PackError):
                self.profile.observe(bad, i)
