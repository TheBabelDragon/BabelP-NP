/**
 * CNF formula, DIMACS parse/serialize, canonical hash.
 * Canonicalization matches Python CNFFormula.to_dict + SHA-256.
 */

export function createFormula(numVars, clauses = []) {
  return { num_vars: numVars, clauses: clauses.map(c => c.map(lit => ({ ...lit }))) };
}

export function lit(varIndex, positive = true) {
  return { var: varIndex, positive: !!positive };
}

export function parseDimacs(text) {
  if (typeof text !== "string") throw new Error("DIMACS input must be a string");
  let numVars = 0;
  const clauses = [];
  const lines = text.split(/\r?\n/);
  for (const raw of lines) {
    const line = raw.trim();
    if (!line || line.startsWith("c")) continue;
    if (line.startsWith("p")) {
      const parts = line.split(/\s+/);
      if (parts.length >= 4 && parts[1] === "cnf") {
        numVars = parseInt(parts[2], 10);
        if (!Number.isFinite(numVars) || numVars < 0)
          throw new Error(`Invalid p cnf variable count: ${parts[2]}`);
      }
      continue;
    }
    const tokens = line.split(/\s+/).filter(Boolean);
    if (tokens.length === 0) continue;
    const nums = [];
    for (const t of tokens) {
      if (t === "0") break;
      const n = parseInt(t, 10);
      if (!Number.isFinite(n) || String(n) !== t.replace(/^\+/, "")) {
        if (!/^[+-]?\d+$/.test(t) || n === 0)
          throw new Error(`Malformed DIMACS token: ${t}`);
      }
      if (n === 0) throw new Error("Zero literal in clause body");
      nums.push(n);
    }
    if (nums.length === 0) continue;
    const lits = nums.map((n) => (n > 0 ? lit(n, true) : lit(-n, false)));
    for (const L of lits) {
      if (L.var < 1) throw new Error(`Invalid variable index ${L.var}`);
      if (numVars > 0 && L.var > numVars)
        throw new Error(`Variable ${L.var} exceeds declared num_vars=${numVars}`);
    }
    clauses.push(lits);
  }
  if (numVars === 0 && clauses.length) {
    numVars = Math.max(0, ...clauses.flat().map((L) => L.var));
  }
  return createFormula(numVars, clauses);
}

export function toDimacs(formula, comment = "") {
  const lines = [];
  if (comment) {
    for (const c of String(comment).split(/\r?\n/)) lines.push(`c ${c}`);
  }
  lines.push(`p cnf ${formula.num_vars} ${formula.clauses.length}`);
  for (const clause of formula.clauses) {
    const parts = clause.map((L) => (L.positive ? String(L.var) : `-${L.var}`));
    parts.push("0");
    lines.push(parts.join(" "));
  }
  return lines.join("\n") + "\n";
}

export function formulaToDict(formula) {
  return {
    num_vars: formula.num_vars,
    clauses: formula.clauses.map((c) =>
      c.map((L) => ({ var: L.var, positive: L.positive }))
    ),
  };
}

export function canonicalJson(obj) {
  return JSON.stringify(sortKeys(obj));
}

function sortKeys(value) {
  if (Array.isArray(value)) return value.map(sortKeys);
  if (value && typeof value === "object") {
    const out = {};
    for (const k of Object.keys(value).sort()) out[k] = sortKeys(value[k]);
    return out;
  }
  return value;
}

export async function instanceHash(formula) {
  const payload = canonicalJson(formulaToDict(formula));
  const data = new TextEncoder().encode(payload);
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function evaluateCnf(formula, assignment) {
  if (!Array.isArray(assignment) || assignment.length < formula.num_vars)
    throw new Error("Incomplete assignment");
  for (const clause of formula.clauses) {
    let sat = false;
    for (const L of clause) {
      const val = assignment[L.var - 1];
      if (val === undefined) throw new Error("Incomplete assignment");
      if ((L.positive && val) || (!L.positive && !val)) {
        sat = true;
        break;
      }
    }
    if (!sat) return false;
  }
  return true;
}

export function verifySatWitness(formula, assignment) {
  try {
    return evaluateCnf(formula, assignment);
  } catch {
    return false;
  }
}

export function formulaStats(formula) {
  return {
    num_vars: formula.num_vars,
    num_clauses: formula.clauses.length,
  };
}
