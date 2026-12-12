# UUCE SDK and CVP CLI

An offline-first verifier for public, versioned computational evidence. The same
CLI verifies UUCE unit conversions and basic calculators using capability
profiles. A verifier needs this repository, a public pack and a trust anchor
obtained separately from the pack.

## Choose a version

| Component | Version | Scope |
| --- | --- | --- |
| [Directory](https://www.calculatorx.com/data/units/release-1.0.1.json) | 1.0.1 | 33,682 definitions in 1,324 quantity kinds |
| [Offline SDK](https://www.calculatorx.com/data/units/release-1.0.0.json) | 1.0.0 | 33,664 stable IDs in 1,309 kinds, snapshot `0.3.0-preview.486` |
| [Python](cvp_cli/uuce.py) and [TypeScript](sdk/typescript/uuce.ts) Agent clients, CVP CLI | 0.3.0 | Automatic routing, receipt checks and pinned replay |
| Named conversions | `units.convert` 0.1.1 | Policy 1.2.0 covers 295 units in 59 kinds |
| Direct reference conversions | `units.expressions` 0.1.1 | Reference policy 1.0.0 covers 33,663 IDs in their listed scope |

Install the full offline SDK with **one** of these commands in your project:

```sh
python3 -m pip install uuce-native==1.0.0
npm install --save-exact @calculatorx/uuce-native@1.0.0
cargo add uuce-core@=1.0.0
```

See [Rust](sdk/rust/README.md) and [Python and WebAssembly](sdk/rust/bindings/README.md)
for build instructions and examples. Use the full exact-result API for the embedded
snapshot. The earlier `Registry` API accepts the separate 304-unit registry.
Directory changes and online syntax previews do not update a downloaded SDK or extend
the scope of a receipt. Agent clients require a network connection for live decisions.

## Quick start

Python 3.9 or newer. Run from this repository with the standard library:

```sh
python3 -m cvp_cli verify examples/uuce \
  --manifest-sha256 9bbb69129e989fa90326650a8d07526b65e272446c3efb4b98c581b3990ca967

python3 -m cvp_cli verify examples/percentage \
  --manifest-sha256 9004d6f27099be436ea94efc0bd9beb607f8ebf615b24ba7664eca28e43cb288
```

To install the `cvp` command in an active Python environment:

```sh
python3 -m pip install .
cvp --help
```

Use `--json` for an automation-friendly report. The sample pins above
authenticate the checked-in examples when obtained from a trusted checkout
of this repository. For a downloaded release, obtain the digest from a trusted
release record, or use a separately trusted publisher public key. Computing a
new pin from the download only gives a local fingerprint.

CalculatorX publishes versioned downloads and release pins on the
[public replay packs page](https://www.calculatorx.com/developers/cvp#replay-packs).
UUCE calculation version 0.1.1 adds decimal-text replay for Celsius/Kelvin and psi/bar.
The [release records](releases/) preserve the SHA-256 pins in this repository
so they can be obtained separately from the pack downloads. The UUCE packs
use the existing `uuce-v1` profile.

## What the report means

| Stage | Evidence checked |
| --- | --- |
| `artifact_integrity` | Manifest bytes match an external SHA-256 pin or detached signature. All listed artifacts match their manifest hashes. |
| `reference_replay` | Independent reference calculations and structured errors match the declared expected values for the listed cases. |
| `live_probe` | Optional. Responses from the chosen HTTPS origin match the pinned capability version and the replayed cases. The report includes the observation interval. |

Exit codes are **0** for a pass, **1** for a result mismatch and **2** for
malformed evidence, failed authentication, an unsupported contract or an
unavailable or invalid live response. An omitted live probe reports
`NOT_RUN`.

The examples are public samples. UUCE includes 14 cases for 9 definitions
under `units.convert@0.1.1` and registry snapshot `0.3.0-preview.3`.
Percentage includes 8 cases across 3 modes under `math.percentage@1.2.0`.
These results cover the listed cases. Production observations are a separate
result from the publisher's CVP attestation. This release performs independent
reference replay and optional API comparison. Offline replay of the published
production executable would require a separately released, pinned execution
artifact.

## Compare with the production API

Add `--live https://www.calculatorx.com` to either example command. Use repeatable
`--live-case ID` flags to select a subset. This sends only the selected pack
inputs to the explicit HTTPS origin, after offline replay succeeds.
The CLI chooses the endpoint from the installed profile, pins the calculation
version, disables redirects and bounds response sizes. Local replay works
without network access.

### Require production preflight

For CalculatorX UUCE `0.1.1`, supply a release record obtained separately
from the pack, explicitly select cases, and declare their low-risk use.
The CLI matches the authenticated pack to the release record, checks the
production receipt and its expiry, and requires a matching approval for
each request before executing it. The result still has to match the pinned
CVP and registry bindings and the independent replay.

```sh
cvp verify ./public-replay-1 \
  --manifest-sha256 4a02c7146ad66f8db17c7eb05a238cf485fe105a4f0fc15aa563e823bcbbfefa \
  --release-record ./releases/public-replay-1.json \
  --live https://www.calculatorx.com \
  --live-case two-international-feet \
  --use-case standalone_low_risk --json
```

The default policy `1.2.0` covers 295 named units in 59 quantity kinds. Each
request needs distinct stable unit IDs. Temperature requires an explicit point
or interval role. All other groups use scalar. Supported input is decimal text
from 0 through 1,000,000 with up to 12 fractional digits.
Use `--agent-policy` with a trusted versioned record to select an older policy.
A blocked case reports its preflight decision and exits with code 2
without sending the conversion request for that case. Plain `--live`
continues to provide result comparison. Preflight appears as
`production_preflight` on each selected case in the JSON report.

## Use UUCE from an application

The Python module and TypeScript source run the receipt and preflight checks
before sending a conversion. Declare standalone, low-risk use for the current task.
From this directory, run the [online examples](examples/agent_quickstart.py)
with `python3 -m examples.agent_quickstart`. The client selects the route.
A metre-to-foot conversion returns an exact result and its preflight record.
A temperature request missing its role asks for a reading or a difference.
The deferred Chertov nominal statoersted returns a denial with the reference discrepancy.
Light-years to metres uses the direct reference route. For Node.js 22.18+,
run `node examples/agent_quickstart.mjs`. A missing, stale or expired receipt stops
execution. Never infer current approval from a historical replay.

```python
from cvp_cli.uuce import convert_units

inputs = {
    "value": "2", "from_unit_id": "cx:kg", "to_unit_id": "cx:g",
    "quantity_kind": "mass", "role": "scalar",
}
response = convert_units(inputs, use_case="standalone_low_risk")
print(response["result"]["exact"], response["production_preflight"])
```

For TypeScript, import the [source module](sdk/typescript/uuce.ts) into an app
that supports Fetch and Web Crypto. Use the same input fields. Include both bundled policy JSON files when copying the TypeScript source.

```typescript
import { convertUnits } from "./sdk/typescript/uuce.ts";

const inputs = { value: "2", from_unit_id: "cx:kg", to_unit_id: "cx:g",
  quantity_kind: "mass", role: "scalar" };
const response = await convertUnits(inputs, { useCase: "standalone_low_risk" });
console.log(response.result.exact);
```

Both clients return the checked result and its preflight record. They throw
`UuceError` for a rejection or a verification failure. HTTP 429 exposes the
server's `Retry-After` value on the error as `retry_after` in Python and
`retryAfter` in TypeScript.

### Automatic reference conversions

To let the client select the capability, omit both the snapshot and binding. The same call
prefers the named policy for an eligible pair, then considers direct, bidirectional
reference conversions from the 33,663-entry expression scope. An explicit snapshot,
binding or named policy confines the call to that route. Both clients bundle the
[named-unit policy and release binding](cvp_cli/uuce-agent-policy-1.2.0.json).
Pass a trusted policy record to select an earlier named policy.

```python
response = convert_units({
    "value": "2", "from_unit_id": "cx:ly", "to_unit_id": "cx:m",
    "quantity_kind": "length", "role": "scalar",
}, use_case="standalone_low_risk")
```

TypeScript accepts the same fields with `convertUnits(inputs, { useCase: "standalone_low_risk" })`.
Both clients download the immutable scope once per process, verify its SHA-256 and
reuse it. Each reference conversion checks its own current production receipt.
The reference scope can include identity conversions. International and arbitrary
unit quantities require the measurement reference supplied by the caller.
The result preserves the engine’s exact symbolic representation and range status.

### Read a UUCE production receipt

Use `links.manifest` for the current version projection and `links.live_status` for the
capability row. Keep `links.historical_manifest` and `cvp_probe_status` for replay.
A historical STALE observation can coexist with a current binding of the same core.
Require a matching capability, calculation version, revision, profile, full core digest,
VERIFIED status and CURRENT freshness within the receipt validity window.
The [reading rules](https://www.calculatorx.com/developers/cvp#current-status) also apply
when the site reports stale capabilities elsewhere.

### Check the decision paths offline

Run the following from the extracted source directory with Python 3.9+ and Node.js
22.18+. The tests use local receipts, including an expired receipt that must stop
before the conversion request, plus approvals, missing context, denials and
reference conversions. No account or live approval is required.

```sh
python3 -m unittest discover -s tests -v
node --test sdk/typescript/uuce.test.ts
```

## Publish a pack

1. Author inputs, expected results, derivations and references under
   [the pack protocol](PROTOCOL.md). Use independent references and fixtures
   that are cleared for public redistribution.
2. Pin every data file in the manifest and deploy the versioned pack to
   CalculatorX. Then add its exact manifest SHA-256 to the release records in
   this repository so CI can verify the download. Preserve the original file
   bytes for historical replay. Tag the tested CLI when issuing a CLI version.
3. For detached signatures, sign the exact manifest bytes with an existing
   publisher RSA key kept outside the repository. Publish the signature with
   the pack and distribute the public key through a trusted channel.

```sh
openssl dgst -sha256 -sign /secure/path/publisher-private.pem \
  -out ./pack/manifest.sig ./pack/manifest.json

cvp verify ./pack --public-key /trusted/path/publisher-public.pem --json
```

The CLI uses OpenSSL only for detached signature verification. The SHA-256 pin
path needs only Python. Packs are data directories. The verifier loads JSON and
selects the validation code from the installed CLI. The examples include
new public fixtures and cited reference definitions.

## Development

```sh
python3 -m unittest discover -s tests -v
python3 -B -m scripts.verify_releases
```

The release replay checks every pack listed in this checkout's release records.
It downloads the versioned JSON from CalculatorX and authenticates the manifest
against the digest in the release record before replaying its cases. Use
`--public-dir /path/to/public` to run the same check on a local publication tree.
Release tags use `v<version>` and CI checks the tag against the installed
`cvp --version`.

See [PROTOCOL.md](PROTOCOL.md) for the evidence contract and profile extension
rules. The verifier code and original example data use the [MIT license](LICENSE).
Linked reference publications retain their own terms.

### Local UUCE expression bindings

Use Node.js 22 and a fixed expression executable from the [expression release documentation](https://www.calculatorx.com/developers/units#comparison-replay).
The JavaScript and Python bindings run the same executable. The release manifest identifies its snapshot and expected SHA-256.
Keep the original composite expression when its physical meaning depends on the caller's quantity kind.

Download the pinned executable separately. Verify the digest before importing it.
On Linux use `sha256sum -c -` in place of `shasum -a 256 -c -` if needed.

```sh
curl -fSLO https://www.calculatorx.com/data/units/0.3.0-preview.486/expression-execution-v1.mjs
echo "2b671424b27622db386616f98d4d071708204bc56f99beefd1c1b4341ded449f  expression-execution-v1.mjs" | shasum -a 256 -c -
```

```js
import { replayExpression } from "./expression-execution-v1.mjs";
import { expressionRegistry } from "./sdk/javascript/expressions.mjs";

const units = expressionRegistry(replayExpression, "0.3.0-preview.486");
const work = units.convert("1", "N*m", "J", { quantityKind: "energy", role: "scalar" });
console.log(work.result.decimal); // 1e0
const torque = units.convert("1", "N*m", "J", { quantityKind: "torque", role: "scalar" });
console.log(torque.error.code); // QUANTITY_KIND_MISMATCH
```

Python's context manager checks the digest, keeps a private copy for the session and releases it on exit.
Use `convert_many` for an ordered batch. Domain failures appear in the corresponding result envelope.
An installation from this checkout includes the adapter. Node must be on the executable path.

```python
from cvp_cli.expressions import ExpressionRegistry

with ExpressionRegistry(
    "expression-execution-v1.mjs",
    sha256="2b671424b27622db386616f98d4d071708204bc56f99beefd1c1b4341ded449f",
    snapshot="0.3.0-preview.486",
) as units:
    change = units.convert("-5", "K", "degC", quantity_kind="temperature", role="interval")
    print(change["result"]["decimal"])  # -5e0
```

The offline artifact projects errors to their code and field. The expression REST endpoint also
returns candidate IDs when a unit is ambiguous. The versioned preflight clients described above
remain the entry point for checking production approval.


### Native registered-unit conversion in Rust

The [Rust crate](sdk/rust/README.md) computes directly with the pinned
304-unit registry used by `units.convert` 0.1.1. It supports rational scales,
symbolic powers of π, temperature points and intervals, and structured alias
diagnostics. Run `cargo test --locked --manifest-path sdk/rust/Cargo.toml` from this directory.


The [registered-unit Python and browser bindings](sdk/rust/bindings/README.md) expose
the native core through PyO3 and WebAssembly. They accept fixed registry bytes and
offer `quantity(...).to(...)` for callers that know the physical kind and role.
The expression bindings above continue to use the larger expression release.
