"""Small exact, offline reference profile for reversible expression legs."""

import re
from fractions import Fraction

from .pack import object_fields, require


class ExpressionReference:
    capability_id = "units.expressions"
    calculation_version = "0.1.1"
    endpoint = "/api/v1/units/expressions/reference"
    files = {"cases.json"}
    pins = {
        "snapshot": "0.3.0-preview.486",
        "definition_sha256": "32036dfd02766e7237ae6cc422f94bb377a72892e02d18c236c8af1f6e862b16",
        "coverage_sha256": "189400584c642c2d2a07fbc23dac7a4bb2ca54ff6f23a3771097fce25c1fe486",
        "runtime_scope_sha256": "7d9df7fbc90ffe1fad188269e1fb5c5077ffc73463b6e9dfe6cd5c9502348903",
        "execution_projection_sha256": "2b671424b27622db386616f98d4d071708204bc56f99beefd1c1b4341ded449f",
    }
    definitions = {
        "cx:km": ("cx:m", "length", 1000, 0),
        "cx:ly": ("cx:m", "length", 299792458 * 36525 * 864, 0),
        "cx:mPa": ("cx:Pa", "pressure", Fraction(1, 1000), 0),
        "cx:Torr": ("cx:Pa", "pressure", Fraction(101325, 760), 0),
        "cx:mK": ("cx:K", "temperature", Fraction(1, 1000), 0),
        "cx:degC": ("cx:K", "temperature", 1, Fraction("273.15")),
        "cx:degF": ("cx:K", "temperature", Fraction(5, 9), Fraction("459.67") * 5 / 9),
    }

    def __init__(self, bindings, documents):
        require(bindings == self.pins, "Unknown expression snapshot or evidence pins")

    def replay(self, inputs):
        object_fields(inputs, ("value", "from", "to", "quantity_kind", "role"), "expression inputs")
        require(all(isinstance(value, str) for value in inputs.values()), "Expected string inputs")
        require(re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", inputs["value"]), "Invalid decimal")
        source, target = inputs["from"], inputs["to"]
        reverse = source not in self.definitions
        unit, base = (target, source) if reverse else (source, target)
        require(unit in self.definitions, "Unknown reference unit")
        ref, kind, scale, offset = self.definitions[unit]
        require(ref == base and inputs["quantity_kind"] == kind, "Not a supported reference leg")
        require(inputs["role"] in (("point", "interval") if kind == "temperature" else ("scalar",)),
                "Missing or inappropriate role")
        if inputs["role"] == "interval":
            offset = 0
        value = Fraction(inputs["value"])
        answer = (value - offset) / scale if reverse else value * scale + offset
        return {"exact": {"numerator": str(answer.numerator), "denominator": str(answer.denominator), "pi_power": 0}}

    def observe(self, response, inputs):
        result = response.get("result")
        require(response.get("coverage_sha256") == self.pins["coverage_sha256"] and isinstance(result, dict),
                "Unexpected expression coverage or response")
        require(result.get("snapshot") == {"version": self.pins["snapshot"],
                "content_digest": self.pins["definition_sha256"]}, "Snapshot mismatch")
        require(result.get("input") == {k: inputs[k] for k in ("value", "quantity_kind", "role")},
                "Input echo mismatch")
        for side in ("from", "to"):
            leg = result.get(side)
            require(isinstance(leg, dict) and leg.get("expression") == inputs[side], "Expression echo mismatch")
        return {"exact": result.get("exact")}
