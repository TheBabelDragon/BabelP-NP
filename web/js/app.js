/**
 * BabelP-NP Browser Lab UI
 */
import { parseDimacs, toDimacs, formulaStats, instanceHash } from "./cnf.js";
import {
  randomKSat, plantedSat, structuredChain, phaseTransition, hardUnsatUnits,
} from "./generators.js";

const $ = (id) => document.getElementById(id);
const history = [];
let worker = null;
let pendingId = 0;
const pending = new Map();

function settleAllPending(statusResult) {
  for (const [id, p] of pending) {
    try {
      p.resolve(statusResult);
    } catch (_) {
      /* already settled */
    }
  }
  pending.clear();
}

function destroyWorker() {
  if (!worker) return;
  try {
    worker.onmessage = null;
    worker.onerror = null;
    worker.terminate();
  } catch (_) {
    /* ignore */
  }
  worker = null;
}

function ensureWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.onmessage = (ev) => {
    const msg = ev.data;
    const p = pending.get(msg.id);
    if (!p) return;
    if (msg.type === "error") {
      p.reject(new Error(msg.error));
      pending.delete(msg.id);
      return;
    }
    if (msg.type === "cancelled") {
      p.resolve({ status: "cancelled", verification_level: "unverified" });
      pending.delete(msg.id);
      return;
    }
    if (
      msg.type === "solve_result" ||
      msg.type === "verify_result" ||
      msg.type === "witness_result"
    ) {
      p.resolve(msg.result);
      pending.delete(msg.id);
    }
  };
  worker.onerror = (err) => {
    // Surface unexpected worker failures and clear pending work.
    const message = err?.message || "Worker error";
    for (const [, p] of pending) {
      try {
        p.reject(new Error(message));
      } catch (_) {}
    }
    pending.clear();
    destroyWorker();
  };
  return worker;
}

function workerCall(type, payload) {
  const id = String(++pendingId);
  const w = ensureWorker();
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    try {
      w.postMessage({ type, id, payload });
    } catch (e) {
      pending.delete(id);
      reject(e);
    }
  });
}

/**
 * Genuinely cancel in-flight work.
 * Cooperative cancel is attempted first; the worker is then terminated and
 * recreated so no unresolved promises or stale state remain.
 */
function cancelWorker() {
  if (!worker) {
    settleAllPending({ status: "cancelled", verification_level: "unverified" });
    return;
  }
  // Best-effort cooperative cancel (may race with termination).
  try {
    worker.postMessage({ type: "cancel", id: String(++pendingId) });
  } catch (_) {
    /* ignore */
  }
  // Force-terminate to guarantee progress and clear any long-running loop.
  destroyWorker();
  settleAllPending({ status: "cancelled", verification_level: "unverified" });
}

function showTab(name) {
  document.querySelectorAll("[data-tab-panel]").forEach((el) => {
    el.classList.toggle("hidden", el.dataset.tabPanel !== name);
  });
  document.querySelectorAll("nav.tabs button").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === name);
  });
}

function setSolverResult(result) {
  const el = $("solver-result");
  if (!result) {
    el.innerHTML = "";
    return;
  }
  const status = result.status || "unknown";
  const vlevel = result.verification_level || "unverified";
  let html = `<span class="badge ${status}">${status.toUpperCase()}</span> `;
  html += `<span class="badge ${vlevel}">${vlevel}</span>`;
  if (result.note) html += `<p class="notice">${result.note}</p>`;
  if (result.assignment) {
    html += `<pre class="out">assignment (1-based): ${result.assignment
      .map((v, i) => `x${i + 1}=${v}`)
      .join(", ")}\nwitness_verified: ${result.witness_verified}\ninstance_hash: ${result.instance_hash || "(pending)"}</pre>`;
  }
  if (result.stats) {
    const s = result.stats;
    html += `<pre class="out">decisions=${s.decisions} conflicts=${s.conflicts} propagations=${s.propagations} nodes=${s.nodes}\nruntime_ms=${s.runtime_ms?.toFixed?.(3) ?? s.runtime_ms}\nmemory: unavailable (browser metric not instrumented)</pre>`;
  }
  if (result.message) html += `<pre class="out">${result.message}</pre>`;
  el.innerHTML = html;
}

function getCnfText() {
  return $("cnf-input").value;
}

function setCnfText(t) {
  $("cnf-input").value = t;
  updateStats();
}

async function updateStats() {
  try {
    const f = parseDimacs(getCnfText());
    const st = formulaStats(f);
    const h = await instanceHash(f);
    $("formula-stats").textContent = `vars=${st.num_vars} clauses=${st.num_clauses} hash=${h.slice(0, 16)}…`;
    return { formula: f, hash: h };
  } catch (e) {
    $("formula-stats").textContent = `parse error: ${e.message}`;
    return null;
  }
}

function pushHistory(entry) {
  history.unshift(entry);
  if (history.length > 50) history.pop();
  renderHistory();
}

function renderHistory() {
  const tb = $("history-body");
  tb.innerHTML = history
    .map((h, i) => {
      const mem =
        h.memory === undefined || h.memory === null ? "unavailable" : String(h.memory);
      return `<tr>
        <td>${i + 1}</td>
        <td>${h.family || "manual"}</td>
        <td>${h.seed ?? "—"}</td>
        <td><span class="badge ${h.status}">${h.status}</span></td>
        <td><span class="badge ${h.verification_level}">${h.verification_level}</span></td>
        <td>${h.runtime_ms?.toFixed?.(1) ?? "—"}</td>
        <td>${h.decisions ?? "—"}</td>
        <td>${mem}</td>
        <td title="${h.instance_hash || ""}">${(h.instance_hash || "").slice(0, 8)}</td>
      </tr>`;
    })
    .join("");
  const chart = $("runtime-chart");
  const max = Math.max(1, ...history.map((h) => h.runtime_ms || 0));
  chart.innerHTML = history
    .slice(0, 20)
    .map((h) => {
      const pct = ((h.runtime_ms || 0) / max) * 100;
      return `<div class="bar" style="height:${Math.max(4, pct)}%" title="${h.runtime_ms?.toFixed?.(2)} ms"></div>`;
    })
    .join("");
}

function download(filename, text, type = "text/plain") {
  const blob = new Blob([text], { type });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}

function wire() {
  document.querySelectorAll("nav.tabs button").forEach((b) => {
    b.addEventListener("click", () => showTab(b.dataset.tab));
  });

  $("btn-parse").addEventListener("click", () => updateStats());
  $("btn-export-dimacs").addEventListener("click", () => {
    try {
      const f = parseDimacs(getCnfText());
      download("formula.cnf", toDimacs(f, "BabelP-NP Browser Lab export"));
    } catch (e) {
      alert(e.message);
    }
  });
  $("cnf-input").addEventListener("input", () => updateStats());

  $("btn-solve").addEventListener("click", async () => {
    $("btn-solve").disabled = true;
    $("btn-cancel").disabled = false;
    try {
      const maxDecisions = Number($("max-decisions").value) || 1_000_000;
      const maxNodes = Number($("max-nodes").value) || 2_000_000;
      const result = await workerCall("solve", {
        dimacs: getCnfText(),
        maxDecisions,
        maxNodes,
      });
      setSolverResult(result);
      const meta = await updateStats();
      pushHistory({
        family: "manual",
        seed: null,
        status: result.status,
        verification_level: result.verification_level,
        runtime_ms: result.stats?.runtime_ms,
        decisions: result.stats?.decisions,
        memory: null,
        instance_hash: result.instance_hash || meta?.hash,
      });
    } catch (e) {
      setSolverResult({
        status: "error",
        message: e.message,
        verification_level: "unverified",
      });
    } finally {
      $("btn-solve").disabled = false;
      $("btn-cancel").disabled = true;
    }
  });

  $("btn-cancel").addEventListener("click", () => cancelWorker());

  $("btn-verify-cert").addEventListener("click", async () => {
    try {
      const profile = $("cert-profile").value;
      const claimed = $("claimed-hash").value.trim();
      const result = await workerCall("verify_certificate", {
        dimacs: getCnfText(),
        certificate: $("cert-input").value,
        profile,
        claimed_instance_hash: claimed || undefined,
      });
      $("cert-result").innerHTML = `
        <span class="badge ${result.valid ? "verified" : "unverified"}">${result.valid ? "VALID" : "INVALID"}</span>
        <span class="badge ${result.verification_level}">${result.verification_level}</span>
        <pre class="out">${result.message || ""}\ninstance_hash: ${result.instance_hash || ""}\nchecker: ${result.checker_id || ""} ${result.checker_version || ""}\nsteps: ${result.steps_checked ?? ""}</pre>`;
    } catch (e) {
      $("cert-result").textContent = e.message;
    }
  });

  $("btn-gen").addEventListener("click", async () => {
    const family = $("gen-family").value;
    const n = Number($("gen-n").value) || 10;
    const m = Number($("gen-m").value) || 20;
    const seed = Number($("gen-seed").value) || 0;
    let gen;
    if (family === "random") gen = randomKSat(n, m, 3, seed);
    else if (family === "planted") gen = plantedSat(n, m, 3, seed);
    else if (family === "structured") gen = structuredChain(n, seed);
    else if (family === "phase") gen = phaseTransition(n, 4.26, 3, seed);
    else gen = hardUnsatUnits(seed);

    setCnfText(toDimacs(gen.formula, `family=${gen.provenance.family} seed=${seed}`));
    $("gen-provenance").textContent = JSON.stringify(gen.provenance, null, 2);

    if ($("gen-run").checked) $("btn-solve").click();
  });

  $("btn-export-manifest").addEventListener("click", () => {
    const manifest = {
      schema: "babelp-np-browser-lab-experiment-v0.1",
      role: "empirical_observation",
      disclaimer:
        "These results are empirical browser measurements, not proofs about P vs NP. UNSAT without independent certificate remains unverified.",
      history,
      exported_at: new Date().toISOString(),
    };
    download(
      "experiment_manifest.json",
      JSON.stringify(manifest, null, 2),
      "application/json"
    );
  });

  $("btn-export-cert").addEventListener("click", () => {
    download("certificate.drat", $("cert-input").value || "");
  });

  setCnfText("c sample contradiction\np cnf 1 2\n1 0\n-1 0\n");
  $("cert-input").value = "0\n";
  showTab("workbench");
  updateStats();
}

document.addEventListener("DOMContentLoaded", wire);
