/**
 * Browser DPLL solver — research-scale, cancellable.
 * UNSAT is never labeled verified; only a status of unsat/unverified.
 */

export function solveDpll(formula, options = {}) {
  const {
    maxDecisions = 1_000_000,
    maxNodes = 2_000_000,
    shouldCancel = () => false,
  } = options;

  const stats = {
    decisions: 0,
    conflicts: 0,
    propagations: 0,
    nodes: 0,
    pure_literals: 0,
  };

  const n = formula.num_vars;
  const clauses = formula.clauses.map((c) =>
    c.map((L) => ({ v: L.var - 1, pos: L.positive }))
  );
  const assignment = new Array(n).fill(null);

  function snapshot() {
    return assignment.slice();
  }
  function restore(snap) {
    for (let i = 0; i < n; i++) assignment[i] = snap[i];
  }

  function isSatisfiedClause(cl) {
    for (const lit of cl) {
      const a = assignment[lit.v];
      if (a === null) continue;
      if ((lit.pos && a) || (!lit.pos && !a)) return true;
    }
    return false;
  }

  function unitLiteral(cl) {
    let unassigned = null;
    let count = 0;
    for (const lit of cl) {
      const a = assignment[lit.v];
      if (a === null) {
        unassigned = lit;
        count++;
        if (count > 1) return null;
      } else if ((lit.pos && a) || (!lit.pos && !a)) {
        return null;
      }
    }
    return count === 1 ? unassigned : null;
  }

  function isFalsified(cl) {
    for (const lit of cl) {
      const a = assignment[lit.v];
      if (a === null) return false;
      if ((lit.pos && a) || (!lit.pos && !a)) return false;
    }
    return true;
  }

  function unitPropagate() {
    let changed = true;
    while (changed) {
      if (shouldCancel()) return "cancel";
      changed = false;
      for (const cl of clauses) {
        if (isSatisfiedClause(cl)) continue;
        if (isFalsified(cl)) {
          stats.conflicts++;
          return "conflict";
        }
        const u = unitLiteral(cl);
        if (u) {
          assignment[u.v] = u.pos;
          stats.propagations++;
          changed = true;
        }
      }
    }
    return "ok";
  }

  function pureLiterals() {
    const seen = new Array(n).fill(0);
    for (const cl of clauses) {
      if (isSatisfiedClause(cl)) continue;
      for (const lit of cl) {
        if (assignment[lit.v] !== null) continue;
        seen[lit.v] |= lit.pos ? 1 : 2;
      }
    }
    for (let v = 0; v < n; v++) {
      if (assignment[v] !== null) continue;
      if (seen[v] === 1) {
        assignment[v] = true;
        stats.pure_literals++;
      } else if (seen[v] === 2) {
        assignment[v] = false;
        stats.pure_literals++;
      }
    }
  }

  function pickVar() {
    for (let v = 0; v < n; v++) if (assignment[v] === null) return v;
    return -1;
  }

  function allSatisfied() {
    for (const cl of clauses) if (!isSatisfiedClause(cl)) return false;
    return true;
  }

  function dpll() {
    if (shouldCancel()) return { status: "cancelled" };
    // Node budget: enforce before charging this node so reported consumption
    // never silently exceeds the configured bound.
    if (stats.nodes >= maxNodes)
      return { status: "resource_limit", reason: "max_nodes" };

    stats.nodes++;

    // Unit propagation and pure-literal elimination are free w.r.t. the
    // decision budget. They may still solve (or refute) the formula even
    // when no further decisions are permitted.
    const up = unitPropagate();
    if (up === "cancel") return { status: "cancelled" };
    if (up === "conflict") return { status: "unsat" };

    pureLiterals();
    const up2 = unitPropagate();
    if (up2 === "cancel") return { status: "cancelled" };
    if (up2 === "conflict") return { status: "unsat" };

    if (allSatisfied() || pickVar() < 0) {
      if (allSatisfied() || assignment.every((a) => a !== null)) {
        const complete = assignment.map((a) => (a === null ? false : a));
        return { status: "sat", assignment: complete };
      }
    }

    const v = pickVar();
    if (v < 0) return { status: "unsat" };

    // Decision budget is enforced only immediately before making a branch
    // decision. Propagation and terminal SAT/UNSAT detection remain allowed
    // at the decision limit.
    for (const val of [true, false]) {
      if (stats.decisions >= maxDecisions)
        return { status: "resource_limit", reason: "max_decisions" };
      const snap = snapshot();
      assignment[v] = val;
      stats.decisions++;
      const res = dpll();
      if (res.status === "sat" || res.status === "cancelled" || res.status === "resource_limit")
        return res;
      restore(snap); // complete assignment restoration
    }
    return { status: "unsat" };
  }

  const t0 = performance.now();
  const result = dpll();
  const runtime_ms = performance.now() - t0;

  if (result.status === "sat") {
    return {
      status: "sat",
      assignment: result.assignment,
      verification_level: "unverified",
      stats: { ...stats, runtime_ms },
      solver_id: "browser_dpll",
      solver_version: "0.1.0",
    };
  }
  if (result.status === "unsat") {
    return {
      status: "unsat",
      assignment: null,
      verification_level: "unverified",
      stats: { ...stats, runtime_ms },
      solver_id: "browser_dpll",
      solver_version: "0.1.0",
      note: "Solver-reported UNSAT is unverified without independent certificate or exhaustive proof.",
    };
  }
  return {
    status: result.status,
    reason: result.reason || null,
    verification_level: "unverified",
    stats: { ...stats, runtime_ms },
    solver_id: "browser_dpll",
    solver_version: "0.1.0",
  };
}
