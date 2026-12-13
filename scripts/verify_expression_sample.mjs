// Second implementation for one fixed sample. No Python, SDK, network or
// publisher executable. Check bytes against the embedded reviewed sample pin.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const sample = new URL('../examples/expressions/', import.meta.url);
function pinned(name, digest) {
  const bytes = readFileSync(new URL(name, sample));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), digest, name);
  return JSON.parse(bytes);
}
const manifest = pinned('manifest.json', 'b987ba7f12a5223b1cb9baf74f5740eac6153cb1df2b8b17ba61919cdf24d8fd');
assert.equal(manifest.profile, 'uuce-expression-reference-v1');
const {cases} = pinned('cases.json', manifest.files['cases.json']);
assert.equal(cases.length, 20);
assert.equal(new Set(cases.map(c => c.id)).size, cases.length);

// Reference value = (A * input + B) / C. Use integer cross products
// for both directions so no binary or rounded decimal comparison is needed.
const rules = new Map([
  ['cx:km', ['cx:m','length',1000n,0n,1n]],
  ['cx:ly', ['cx:m','length',9460730472580800n,0n,1n]],
  ['cx:mPa', ['cx:Pa','pressure',1n,0n,1000n]],
  ['cx:Torr', ['cx:Pa','pressure',20265n,0n,152n]],
  ['cx:degC', ['cx:K','temperature',100n,27315n,100n]],
  ['cx:degF', ['cx:K','temperature',100n,45967n,180n]],
  ['cx:mK', ['cx:K','temperature',1n,0n,1000n]],
]);
for (const {id, inputs: {value, from, to, role, quantity_kind}, expected} of cases) {
  const forward = rules.has(from);
  const [base, kind, a, shift, c] = rules.get(forward ? from : to);
  assert.equal(base, forward ? to : from, id);
  assert.equal(kind, quantity_kind, id);
  assert(kind === 'temperature' ? ['point','interval'].includes(role) : role === 'scalar');
  const [whole, decimals = ''] = value.split('.');
  const n = BigInt(whole + decimals), d = 10n ** BigInt(decimals.length);
  const b = role === 'point' ? shift : 0n;
  let top = forward ? a*n + b*d : c*n - b*d;
  let bottom = d * (forward ? c : a);
  let x = top < 0n ? -top : top, y = bottom;
  while (y) [x,y] = [y,x%y];
  assert.deepEqual(expected, {exact:{numerator:String(top/x), denominator:String(bottom/x), pi_power:0}}, id);
}
console.log('Expression reference sample verified by Node.js:', cases.length, 'cases');
