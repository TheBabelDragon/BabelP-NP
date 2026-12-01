/**
 * Deterministic seeded CNF generators (mulberry32 PRNG).
 */

function mulberry32(seed) {
  let t = seed >>> 0;
  return function () {
    t += 0x6d2b79f5;
    let r = Math.imul(t ^ (t >>> 15), 1 | t);
    r ^= r + Math.imul(r ^ (r >>> 7), 61 | r);
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
}

function randInt(rng, lo, hi) {
  return lo + Math.floor(rng() * (hi - lo + 1));
}

function randomClause(rng, n, k) {
  const vars = new Set();
  while (vars.size < Math.min(k, n)) vars.add(randInt(rng, 1, n));
  return [...vars].map((v) => ({ var: v, positive: rng() < 0.5 }));
}

export function randomKSat(numVars, numClauses, k = 3, seed = 0) {
  const rng = mulberry32(seed);
  const clauses = [];
  for (let i = 0; i < numClauses; i++) clauses.push(randomClause(rng, numVars, k));
  return {
    formula: { num_vars: numVars, clauses },
    provenance: {
      family: "random_k_sat",
      num_vars: numVars,
      num_clauses: numClauses,
      k,
      seed,
      generator: "browser_mulberry32",
      note: "Browser PRNG; parity with Python Random may differ — shared vectors use Python-exported instances.",
    },
  };
}

export function plantedSat(numVars, numClauses, k = 3, seed = 0) {
  const rng = mulberry32(seed);
  const assignment = Array.from({ length: numVars }, () => rng() < 0.5);
  const clauses = [];
  let attempts = 0;
  while (clauses.length < numClauses && attempts < numClauses * 100) {
    attempts++;
    const cl = randomClause(rng, numVars, k);
    const sat = cl.some(
      (L) => (L.positive && assignment[L.var - 1]) || (!L.positive && !assignment[L.var - 1])
    );
    if (sat) clauses.push(cl);
  }
  return {
    formula: { num_vars: numVars, clauses },
    assignment,
    provenance: {
      family: "planted_sat",
      num_vars: numVars,
      num_clauses: clauses.length,
      k,
      seed,
      generator: "browser_mulberry32",
    },
  };
}

export function structuredChain(numVars, seed = 0) {
  const clauses = [];
  clauses.push([{ var: 1, positive: true }]);
  for (let i = 1; i < numVars; i++) {
    clauses.push([
      { var: i, positive: false },
      { var: i + 1, positive: true },
    ]);
  }
  clauses.push([{ var: numVars, positive: false }]);
  return {
    formula: { num_vars: numVars, clauses },
    provenance: {
      family: "structured_chain_unsat",
      num_vars: numVars,
      seed,
      expected: "unsat",
    },
  };
}

export function phaseTransition(numVars, density = 4.26, k = 3, seed = 0) {
  const m = Math.max(1, Math.round(density * numVars));
  return randomKSat(numVars, m, k, seed);
}

export function hardUnsatUnits(seed = 0) {
  return {
    formula: {
      num_vars: 1,
      clauses: [[{ var: 1, positive: true }], [{ var: 1, positive: false }]],
    },
    provenance: { family: "hard_unsat_units", seed, expected: "unsat" },
  };
}
