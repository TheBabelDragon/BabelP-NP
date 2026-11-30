/**
 * Independent browser DRAT / DRUP checker.
 * DRAT: RUP or RAT. DRUP: RUP-only. Solver labels are never trusted.
 */

export const ProofProfile = { DRAT: "drat", DRUP: "drup" };

export function resolveProfile(profile) {
  if (profile === ProofProfile.DRAT || profile === ProofProfile.DRUP) return profile;
  if (typeof profile === "string") {
    const k = profile.trim().toLowerCase();
    if (k === "drat" || k === "drup") return k;
  }
  throw new Error(
    `Invalid proof profile ${JSON.stringify(profile)}; expected drat or drup`
  );
}

export function parseDrat(text) {
  if (typeof text !== "string") throw new Error("Certificate must be a string");
  const lines = [];
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("c") || line.startsWith("s")) continue;
    if (["DRAT", "DRUP", "LRAT"].includes(line.toUpperCase())) continue;
    const tokens = line.split(/\s+/).filter(Boolean);
    if (!tokens.length) continue;
    let isDelete = false;
    let body = tokens;
    if (tokens[0] === "d") {
      isDelete = true;
      body = tokens.slice(1);
    }
    if (!body.length || body[body.length - 1] !== "0")
      throw new Error(`Malformed DRAT line (missing trailing 0): ${raw}`);
    const lits = [];
    for (const t of body.slice(0, -1)) {
      if (!/^-?\d+$/.test(t))
        throw new Error(`Malformed DRAT line (non-integer literal): ${raw}`);
      const n = parseInt(t, 10);
      if (n === 0) throw new Error(`Zero literal inside clause: ${raw}`);
      lits.push(n);
    }
    lines.push({ is_delete: isDelete, literals: lits, raw });
  }
  return { lines, source: text };
}

function clauseKey(fs) {
  return [...fs].sort((a, b) => a - b).join(",");
}

function isTautology(set) {
  for (const lit of set) if (set.has(-lit)) return true;
  return false;
}

function unitPropagateConflict(clauses, assumptions) {
  const assignment = new Map();
  for (const a of assumptions) {
    const v = Math.abs(a);
    const pos = a > 0;
    if (assignment.has(v) && assignment.get(v) !== pos) return true;
    assignment.set(v, pos);
  }
  let changed = true;
  while (changed) {
    changed = false;
    for (const cl of clauses) {
      let satisfied = false;
      const unassigned = [];
      for (const lit of cl) {
        const v = Math.abs(lit);
        if (assignment.has(v)) {
          const val = assignment.get(v);
          if ((lit > 0 && val) || (lit < 0 && !val)) {
            satisfied = true;
            break;
          }
        } else unassigned.push(lit);
      }
      if (satisfied) continue;
      if (unassigned.length === 0) return true;
      if (unassigned.length === 1) {
        const unit = unassigned[0];
        const v = Math.abs(unit);
        const pos = unit > 0;
        if (assignment.has(v)) {
          if (assignment.get(v) !== pos) return true;
        } else {
          assignment.set(v, pos);
          changed = true;
        }
      }
    }
  }
  return false;
}

export function hasRup(clauses, candidate) {
  if (isTautology(candidate)) return true;
  const assumptions = new Set();
  for (const lit of candidate) assumptions.add(-lit);
  return unitPropagateConflict(clauses, assumptions);
}

export function hasRat(clauses, candidate, pivot) {
  if (!candidate.has(pivot)) return false;
  if (hasRup(clauses, candidate)) return true;
  const rest = new Set(candidate);
  rest.delete(pivot);
  const neg = -pivot;
  for (const d of clauses) {
    if (!d.has(neg)) continue;
    const resolvent = new Set(rest);
    for (const lit of d) if (lit !== neg) resolvent.add(lit);
    if (isTautology(resolvent)) continue;
    if (!hasRup(clauses, resolvent)) return false;
  }
  return true;
}

export function checkAddition(clauses, literals, profile = ProofProfile.DRAT) {
  profile = resolveProfile(profile);
  const candidate = new Set(literals);
  if (hasRup(clauses, candidate)) return { ok: true, reason: "rup" };
  if (profile === ProofProfile.DRUP)
    return { ok: false, reason: "not RUP (DRUP rejects RAT-only additions)" };
  if (!literals.length) return { ok: false, reason: "empty clause is not RUP" };
  const tried = new Set();
  for (const piv of literals) {
    if (tried.has(piv)) continue;
    tried.add(piv);
    if (hasRat(clauses, candidate, piv))
      return { ok: true, reason: `rat:${piv}` };
  }
  return { ok: false, reason: "neither RUP nor RAT" };
}

function formulaToClauseSets(formula) {
  return formula.clauses.map(
    (c) => new Set(c.map((L) => (L.positive ? L.var : -L.var)))
  );
}

export function checkDrat(formula, text, profile = ProofProfile.DRAT) {
  const t0 = performance.now();
  let resolved;
  try {
    resolved = resolveProfile(profile);
  } catch (e) {
    return {
      valid: false,
      message: e.message,
      steps_checked: 0,
      empty_clause_derived: false,
      runtime_seconds: 0,
      details: { error: "invalid_profile" },
      checker_id: "babelp_browser_drat",
      checker_version: "0.1.0",
    };
  }
  let cert;
  try {
    cert = parseDrat(text);
  } catch (e) {
    return {
      valid: false,
      message: `Malformed DRAT certificate: ${e.message}`,
      steps_checked: 0,
      empty_clause_derived: false,
      runtime_seconds: (performance.now() - t0) / 1000,
      details: {},
      checker_id: "babelp_browser_drat",
      checker_version: "0.1.0",
    };
  }

  const bag = new Map();
  const addBag = (set, delta) => {
    const k = clauseKey(set);
    bag.set(k, (bag.get(k) || 0) + delta);
    if (bag.get(k) <= 0) bag.delete(k);
  };
  const setsFromBag = () => {
    const out = [];
    for (const [k, n] of bag) {
      const set = new Set(k ? k.split(",").map(Number) : []);
      for (let i = 0; i < n; i++) out.push(new Set(set));
    }
    return out;
  };

  for (const c of formulaToClauseSets(formula)) addBag(c, 1);

  let steps = 0;
  let emptyDerived = [...bag.keys()].some((k) => k === "");

  if (!cert.lines.length) {
    return {
      valid: emptyDerived,
      message: emptyDerived
        ? "Empty certificate accepted (formula contains empty clause)"
        : "Empty certificate rejected: formula has no empty clause",
      steps_checked: 0,
      empty_clause_derived: emptyDerived,
      runtime_seconds: (performance.now() - t0) / 1000,
      details: { profile: resolved },
      checker_id: "babelp_browser_drat",
      checker_version: "0.1.0",
    };
  }

  for (let idx = 0; idx < cert.lines.length; idx++) {
    const line = cert.lines[idx];
    steps++;
    const clSet = new Set(line.literals);
    if (line.is_delete) {
      const k = clauseKey(clSet);
      if (!bag.has(k) || bag.get(k) <= 0) {
        return {
          valid: false,
          message: `Delete of non-present clause at step ${idx}`,
          steps_checked: steps,
          empty_clause_derived: emptyDerived,
          runtime_seconds: (performance.now() - t0) / 1000,
          details: { step: idx },
          checker_id: "babelp_browser_drat",
          checker_version: "0.1.0",
        };
      }
      addBag(clSet, -1);
      continue;
    }
    const { ok, reason } = checkAddition(setsFromBag(), line.literals, resolved);
    if (!ok) {
      return {
        valid: false,
        message: `Clause at step ${idx} fails ${resolved.toUpperCase()} (${reason})`,
        steps_checked: steps,
        empty_clause_derived: emptyDerived,
        runtime_seconds: (performance.now() - t0) / 1000,
        details: { step: idx, reason, profile: resolved },
        checker_id: "babelp_browser_drat",
        checker_version: "0.1.0",
      };
    }
    addBag(clSet, 1);
    if (clSet.size === 0) emptyDerived = true;
  }

  const elapsed = (performance.now() - t0) / 1000;
  if (!emptyDerived) {
    return {
      valid: false,
      message: "Certificate did not derive the empty clause",
      steps_checked: steps,
      empty_clause_derived: false,
      runtime_seconds: elapsed,
      details: { profile: resolved },
      checker_id: "babelp_browser_drat",
      checker_version: "0.1.0",
    };
  }
  return {
    valid: true,
    message: `${resolved.toUpperCase()} certificate verified: empty clause derived`,
    steps_checked: steps,
    empty_clause_derived: true,
    runtime_seconds: elapsed,
    details: { profile: resolved },
    checker_id: "babelp_browser_drat",
    checker_version: "0.1.0",
  };
}

export function checkDrup(formula, text) {
  return checkDrat(formula, text, ProofProfile.DRUP);
}
