import hashlib
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from cvp_cli.live import ProbeError, request_json
from cvp_cli.uuce import UuceError, _reference_scope, _release, convert_units


class ReferenceRoutingTest(unittest.TestCase):
    def setUp(self):
        _reference_scope.cache_clear()
        self.addCleanup(_reference_scope.cache_clear)
        self.policy = _release("uuce-reference-policy-1.0.0.json")
        self.pins = self.policy["binding"]
        self.options = {"use_case": "standalone_low_risk"}
        self.input = {"value": "1", "quantity_kind": "length", "role": "scalar",
                      "from_unit_id": "cx:ly", "to_unit_id": "cx:m"}
        now = datetime.now(timezone.utc) - timedelta(minutes=1)
        stamp = lambda dt: dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")
        self.receipt = {
            "contract": "calculatorx-cvp-production-receipt-v1", "issuer": "https://www.calculatorx.com",
            **self.policy, "checked_at": stamp(now), "expires_at": stamp(now + timedelta(days=7)),
            "production_freshness": "CURRENT", "attestation_id": "a" * 64,
        }
        self.scope = {"coverage_sha256": self.pins["coverage_sha256"],
                      "units": {"cx:ly": ["cx:m", [["length", "scalar"]]]}}
        self.result = {
            "syntax": "uuce-expression-1", "input": {"value": "1", "quantity_kind": "length", "role": "scalar"},
            "snapshot": {"version": self.pins["registry_version"], "content_digest": self.pins["definition_sha256"]},
            "from": {"expression": "cx:ly"}, "to": {"expression": "cx:m"},
            "decimal": "9.4607304725808e15", "binary64": 9460730472580800, "binary64_status": "finite",
            "exact": {"numerator": "9460730472580800", "denominator": "1", "pi_power": 0},
        }

    def dispatch(self, url, **options):
        if url.endswith("expression-reference-scope-v1.json"):
            self.assertEqual(options["sha256"], self.pins["runtime_scope_sha256"])
            return 200, self.scope
        if "/cvp/receipt?" in url:
            self.assertIn("capability_id=units.expressions", url)
            return 200, self.receipt
        self.assertTrue(url.endswith("/units/expressions/reference"))
        self.assertEqual(options["body"]["inputs"]["from"], "cx:ly")
        return 200, {"capability_id": "units.expressions", "calculation_version": "0.1.1", "status": "success",
                     "coverage_sha256": self.pins["coverage_sha256"], "result": self.result}

    def test_default_selection_and_fail_closed(self):
        with patch("cvp_cli.uuce.request_json", side_effect=self.dispatch) as network:
            for _ in range(2):
                response = convert_units(self.input, **self.options)
                self.assertEqual(response["result"]["exact"], self.result["exact"])
                self.assertEqual(response["production_preflight"]["capability_id"], "units.expressions")
            self.assertEqual(network.call_count, 5)
            for edit, code in (
                ({"to_unit_id": "cx:km"}, "OUTSIDE_COVERAGE"),
                ({"quantity_kind": "mass"}, "OUTSIDE_COVERAGE"),
                ({"quantity_kind": "arbitrary_unit"}, "CONTEXT_REQUIRED"),
                ({"snapshot": "unknown"}, "SNAPSHOT_MISMATCH"),
                ({"value": "1000000.000000000001"}, "VALUE_OUTSIDE_POLICY"),
            ):
                with self.assertRaises(UuceError) as failure:
                    convert_units({**self.input, **edit}, **self.options)
                self.assertEqual(failure.exception.code, code)
            with self.assertRaisesRegex(UuceError, "reference for cx:ly is cx:m"):
                convert_units({**self.input, "to_unit_id": "cx:km"}, **self.options)
            self.assertEqual(network.call_count, 5)
            self.result["from"]["expression"] = "cx:kg"
            with self.assertRaisesRegex(UuceError, "approved request"):
                convert_units(self.input, **self.options)
            self.receipt["capability_id"] = "units.convert"
            with self.assertRaisesRegex(UuceError, "receipt"):
                convert_units(self.input, **self.options)
            self.assertEqual(network.call_count, 8)

    def test_quickstart_decisions(self):
        deferred = {**self.input, "from_unit_id": "cx:statoersted_chertov_nominal",
                    "to_unit_id": "cx:A_m", "quantity_kind": "magnetic_field_strength"}
        temperature = {"value": "20", "from_unit_id": "cx:degC", "to_unit_id": "cx:degF",
                       "quantity_kind": "temperature"}
        with patch("cvp_cli.uuce.request_json", side_effect=self.dispatch) as network:
            with self.assertRaisesRegex(UuceError, "point.*interval") as missing:
                convert_units(temperature, **self.options)
            self.assertEqual((missing.exception.decision, missing.exception.code), ("NEED_CONTEXT", "CONTEXT_REQUIRED"))
            network.assert_not_called()
            with self.assertRaisesRegex(UuceError, "4π") as outside:
                convert_units(deferred, **self.options)
            self.assertEqual((outside.exception.decision, outside.exception.code), ("DENY", "OUTSIDE_COVERAGE"))
            self.assertEqual(network.call_count, 1)

    def test_download_checks_raw_scope_digest(self):
        raw = json.dumps(self.scope).encode()
        handle = MagicMock()
        handle.getcode.return_value = 200
        handle.read.return_value = raw
        with patch("cvp_cli.live.build_opener") as opener:
            opener.return_value.open.return_value = handle
            url = "https://www.calculatorx.com/example-scope"
            self.assertEqual(request_json(url, sha256=hashlib.sha256(raw).hexdigest())[1], self.scope)
            with self.assertRaisesRegex(ProbeError, "digest differs"):
                request_json(url, sha256="0" * 64)
