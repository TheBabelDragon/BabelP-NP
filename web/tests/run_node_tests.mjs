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

await test("exact max_nodes boundary never exceeds", () => {
  const big = randomKSat(25, 100, 3, 11).formula;
  const limit = 20;
  const r = solveDpll(big, { maxNodes: limit, maxDecisions: 1_000_000 });
  if (r.status === "resource_limit") {
    assert(r.reason === "max_nodes");
    assert(r.stats.nodes <= limit, `nodes ${r.stats.nodes} > limit ${limit}`);
  } else {
    assert(r.stats.nodes <= limit);
  }
});

await test("exact max_decisions boundary never exceeds", () => {
  const big = randomKSat(20, 80, 3, 13).formula;
  const limit = 15;
  const r = solveDpll(big, { maxNodes: 1_000_000, maxDecisions: limit });
  if (r.status === "resource_limit") {
    assert(r.reason === "max_decisions");
    assert(r.stats.decisions <= limit, `decisions ${r.stats.decisions} > limit ${limit}`);
  } else {
    assert(r.stats.decisions <= limit);
  }
});

await test("cooperative cancellation via shouldCancel", () => {
  const big = randomKSat(40, 160, 3, 17).formula;
  let calls = 0;
  const r = solveDpll(big, {
    maxNodes: 1_000_000,
    maxDecisions: 1_000_000,
    shouldCancel: () => {
      calls++;
      return calls > 30;
    },
  });
  assert(r.status === "cancelled", `expected cancelled, got ${r.status}`);
  assert(r.verification_level === "unverified");
});

await test("cancellation is distinct from resource_limit", () => {
  const f = parseDimacs("p cnf 1 2\n1 0\n-1 0\n");
  const r = solveDpll(f, { shouldCancel: () => true });
  assert(r.status === "cancelled");
  assert(r.status !== "resource_limit");
});

// --- Decision-budget semantics ---

await test("unit-clause SAT solves with maxDecisions: 0", () => {
  // Single positive unit clause forces x1=true via propagation only.
  const f = parseDimacs("p cnf 1 1\n1 0\n");
  const r = solveDpll(f, { maxDecisions: 0, maxNodes: 1000 });
  assert(r.status === "sat", `expected sat, got ${r.status}`);
  assert(r.stats.decisions === 0, `decisions ${r.stats.decisions} != 0`);
  assert(verifySatWitness(f, r.assignment));
});

await test("formula solved entirely by unit propagation uses zero decisions", () => {
  // x1 forced true, then x2 forced true by ( -1 2 )
  const f = parseDimacs("p cnf 2 2\n1 0\n-1 2 0\n");
  const r = solveDpll(f, { maxDecisions: 0, maxNodes: 1000 });
  assert(r.status === "sat", `expected sat, got ${r.status}`);
  assert(r.stats.decisions === 0);
  assert(verifySatWitness(f, r.assignment));
});

await test("formula requiring a branch returns resource_limit with zero decisions", () => {
  // Both polarities appear; neither unit prop nor pure literals can force a value.
  // A real decision is required.
  const f = parseDimacs("p cnf 2 2\n1 2 0\n-1 -2 0\n");
  const r = solveDpll(f, { maxDecisions: 0, maxNodes: 1000 });
  assert(r.status === "resource_limit", `expected resource_limit, got ${r.status}`);
  assert(r.reason === "max_decisions");
  assert(r.stats.decisions === 0);
});

await test("propagation may finish after consuming the final permitted decision", () => {
  // Both polarities present — no pure-literal shortcut. One decision on x1
  // yields a unit on x2 via (-1 2); propagation finishes the solve.
  const f = parseDimacs("p cnf 2 3\n1 2 0\n-1 2 0\n1 -2 0\n");
  const r0 = solveDpll(f, { maxDecisions: 0, maxNodes: 1000 });
  assert(r0.status === "resource_limit", `expected resource_limit at 0, got ${r0.status}`);
  const r = solveDpll(f, { maxDecisions: 1, maxNodes: 1000 });
  assert(r.status === "sat", `expected sat, got ${r.status}`);
  assert(r.stats.decisions <= 1, `decisions ${r.stats.decisions} > 1`);
  assert(verifySatWitness(f, r.assignment));
});

await test("decision statistics never exceed configured limit", () => {
  const big = randomKSat(18, 70, 3, 19).formula;
  for (const limit of [0, 1, 3, 10]) {
    const r = solveDpll(big, { maxDecisions: limit, maxNodes: 50_000 });
    assert(
      r.stats.decisions <= limit,
      `limit=${limit} but decisions=${r.stats.decisions}`
    );
  }
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
