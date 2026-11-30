/**
 * Node test runner for browser lab modules. Exit non-zero on failure.
 */
import { readFileSync } from "fs";
import { fileURLToPath } from "url";
import { dirname, join } from "path";
import {
  parseDimacs, instanceHash, verifySatWitness,
} from "../js/cnf.js";
import { solveDpll } from "../js/dpll.js";
import { checkDrat, checkAddition, ProofProfile } from "../js/drat.js";
import { randomKSat, structuredChain, hardUnsatUnits } from "../js/generators.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = join(__dirname, "../..");
let passed = 0;
let failed = 0;

function assert(cond, msg) {
  if (!cond) throw new Error(msg || "assertion failed");
}

async function test(name, fn) {
  try {
    await fn();
    passed++;
    console.log(`  ok  ${name}`);
  } catch (e) {
    failed++;
    console.error(`  FAIL ${name}: ${e.message}`);
  }
}

const vectors = JSON.parse(
  readFileSync(join(root, "shared/test_vectors/browser_lab_v01.json"), "utf8")
).vectors;

await test("parse valid DIMACS contradiction", () => {
  const f = parseDimacs("p cnf 1 2\n1 0\n-1 0\n");
  assert(f.num_vars === 1 && f.clauses.length === 2);
});

await test("reject non-integer DIMACS token", () => {
  let threw = false;
  try {
    parseDimacs("p cnf 1 1\nabc 0\n");
  } catch {
    threw = true;
  }
  assert(threw);
});

await test("instance hash matches Python vector", async () => {
  const v = vectors.find((x) => x.id === "contradiction_units");
  const f = parseDimacs(v.dimacs);
  assert((await instanceHash(f)) === v.instance_hash);
});

await test("simple_sat hash parity", async () => {
  const v = vectors.find((x) => x.id === "simple_sat");
  assert((await instanceHash(parseDimacs(v.dimacs))) === v.instance_hash);
});

await test("planted vector hash parity", async () => {
  const v = vectors.find((x) => x.id === "planted_n8_m16_s7");
  const f = parseDimacs(v.dimacs);
  assert((await instanceHash(f)) === v.instance_hash);
  assert(verifySatWitness(f, v.witness) === true);
});

await test("random vector hash parity", async () => {
  const v = vectors.find((x) => x.id === "random_k3_n8_m20_s42");
  assert((await instanceHash(parseDimacs(v.dimacs))) === v.instance_hash);
});

await test("DPLL finds SAT on simple", () => {
  const f = parseDimacs("p cnf 2 1\n1 2 0\n");
  const r = solveDpll(f);
  assert(r.status === "sat");
  assert(verifySatWitness(f, r.assignment));
  assert(r.verification_level === "unverified");
});

await test("DPLL UNSAT marked unverified", () => {
  const f = parseDimacs("p cnf 1 2\n1 0\n-1 0\n");
  const r = solveDpll(f);
  assert(r.status === "unsat");
  assert(r.verification_level === "unverified");
});

await test("DRAT accepts empty on contradiction", () => {
  const f = parseDimacs("p cnf 1 2\n1 0\n-1 0\n");
  assert(checkDrat(f, "0\n").valid === true);
});

await test("DRUP rejects RAT-only addition", () => {
  const v = vectors.find((x) => x.id === "rat_only_addition");
  const clauses = v.clauses.map((c) => new Set(c));
  const d = checkAddition(clauses, v.candidate, ProofProfile.DRAT);
  const u = checkAddition(clauses, v.candidate, ProofProfile.DRUP);
  assert(d.ok === v.drat_ok);
  assert(u.ok === false);
});

await test("malformed certificate rejected", () => {
  const f = parseDimacs("p cnf 1 2\n1 0\n-1 0\n");
  assert(checkDrat(f, "1 2\n").valid === false);
});

await test("structured generator deterministic", () => {
  const a = structuredChain(5, 1);
  const b = structuredChain(5, 1);
  assert(JSON.stringify(a.formula) === JSON.stringify(b.formula));
});

await test("hard unsat units", () => {
  const { formula } = hardUnsatUnits(0);
  assert(solveDpll(formula).status === "unsat");
  assert(checkDrat(formula, "0\n").valid);
});

await test("resource limit", () => {
  const big = randomKSat(30, 120, 3, 3).formula;
  const r = solveDpll(big, { maxNodes: 5, maxDecisions: 5 });
  assert(["resource_limit", "sat", "unsat"].includes(r.status));
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
