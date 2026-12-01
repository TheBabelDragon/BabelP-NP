/**
 * Web Worker for DPLL solve and certificate verification.
 */
import { solveDpll } from "./dpll.js";
import { checkDrat, ProofProfile } from "./drat.js";
import { parseDimacs, verifySatWitness, instanceHash } from "./cnf.js";

let cancelFlag = false;

function validateMessage(msg) {
  if (!msg || typeof msg !== "object") throw new Error("Invalid worker message");
  if (typeof msg.type !== "string") throw new Error("Missing message type");
  if (typeof msg.id !== "string" && typeof msg.id !== "number")
    throw new Error("Missing message id");
}

self.onmessage = async (ev) => {
  const msg = ev.data;
  try {
    validateMessage(msg);
  } catch (e) {
    self.postMessage({ type: "error", id: msg?.id ?? null, error: e.message });
    return;
  }

  if (msg.type === "cancel") {
    cancelFlag = true;
    self.postMessage({ type: "cancelled", id: msg.id });
    return;
  }

  cancelFlag = false;
  const shouldCancel = () => cancelFlag;

  try {
    if (msg.type === "solve") {
      const { dimacs, maxDecisions, maxNodes } = msg.payload || {};
      const formula = parseDimacs(dimacs);
      const result = solveDpll(formula, {
        maxDecisions: maxDecisions ?? 1_000_000,
        maxNodes: maxNodes ?? 2_000_000,
        shouldCancel,
      });
      if (result.status === "sat" && result.assignment) {
        const ok = verifySatWitness(formula, result.assignment);
        result.witness_verified = ok;
        result.verification_level = ok ? "verified" : "unverified";
      }
      result.instance_hash = await instanceHash(formula);
      self.postMessage({ type: "solve_result", id: msg.id, result });
      return;
    }

    if (msg.type === "verify_certificate") {
      const { dimacs, certificate, profile, claimed_instance_hash } = msg.payload || {};
      const formula = parseDimacs(dimacs);
      const computed = await instanceHash(formula);
      if (claimed_instance_hash && claimed_instance_hash !== computed) {
        self.postMessage({
          type: "verify_result",
          id: msg.id,
          result: {
            valid: false,
            message: "Claimed instance_hash does not match formula",
            instance_hash: computed,
            claimed_instance_hash,
            verification_level: "unverified",
          },
        });
        return;
      }
      const result = checkDrat(formula, certificate, profile || ProofProfile.DRAT);
      result.instance_hash = computed;
      result.verification_level = result.valid ? "verified" : "unverified";
      self.postMessage({ type: "verify_result", id: msg.id, result });
      return;
    }

    if (msg.type === "verify_witness") {
      const { dimacs, assignment } = msg.payload || {};
      const formula = parseDimacs(dimacs);
      const ok = verifySatWitness(formula, assignment);
      self.postMessage({
        type: "witness_result",
        id: msg.id,
        result: {
          valid: ok,
          verification_level: ok ? "verified" : "unverified",
          instance_hash: await instanceHash(formula),
        },
      });
      return;
    }

    throw new Error(`Unknown worker message type: ${msg.type}`);
  } catch (e) {
    self.postMessage({ type: "error", id: msg.id, error: String(e.message || e) });
  }
};
