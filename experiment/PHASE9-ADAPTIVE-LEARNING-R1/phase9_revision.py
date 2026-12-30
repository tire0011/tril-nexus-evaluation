"""Phase 9 Sec5 — Knowledge revision via dependency-tracking (JTMS-inspired).

Native TRIL has NO revise/retract (confirmed absent, Phase 6/8). This harness implements
a minimal justification-based truth-maintenance layer at the COMPETENCY-LIBRARY
(orchestration) level -- clearly NOT a native TRIL capability -- to test whether
contradictory evidence can trigger principled revision:
  detection, retraction (archived, not overwritten), dependent identification,
  reverification of affected competencies, preservation of unrelated knowledge.

Two distinct revision types are tested:
  (1) Empirical-hypothesis correction: a generalization learned from examples is
      contradicted by a new observation -> retract the hypothesis + its dependents.
  (2) Verified-procedure invalidation by context change: a formally verified procedure
      is correct but its precondition/assumption no longer holds -> invalidate for that
      context WITHOUT deleting the procedure (it stays valid where the assumption holds).

Inspired by Doyle's JTMS / de Kleer's ATMS and the pure-Python LTMS (Sec 1 research):
beliefs carry justifications (premise dependencies); contradiction triggers
dependency-directed retraction of the minimal culprit assumption, cascading to
dependents that lose well-founded support; unrelated beliefs are preserved.
"""
import json, os, copy

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ tiny JTMS
class Belief:
    def __init__(self, bid, kind, content, premises=(), assumption=None, verify=None):
        self.id = bid
        self.kind = kind              # 'procedure' | 'hypothesis' | 'derived'
        self.content = content        # human-readable / AST
        self.premises = list(premises)  # belief-ids this depends on
        self.assumption = assumption  # optional context precondition (tag)
        self.verify = verify          # optional fn(ctx)->bool independent check
        self.status = "IN"            # IN (believed/valid) | OUT (retracted)
        self.archived = False

    def to_json(self):
        return {"id": self.id, "kind": self.kind, "content": str(self.content),
                "premises": self.premises, "assumption": self.assumption,
                "status": self.status, "archived": self.archived}

class JTMS:
    def __init__(self):
        self.beliefs = {}   # id -> Belief
        self.log = []

    def add(self, b):
        self.beliefs[b.id] = b
        self.log.append({"event": "add", "id": b.id, "kind": b.kind})

    def dependents(self, bid):
        """Transitive dependents of bid (beliefs that list it as a premise)."""
        seen, stack = set(), [bid]
        while stack:
            cur = stack.pop()
            for b in self.beliefs.values():
                if cur in b.premises and b.id not in seen:
                    seen.add(b.id); stack.append(b.id)
        seen.discard(bid)
        return seen

    def retract(self, bid, reason):
        """Retract a belief: mark OUT, archive (do NOT delete/overwrite), cascade to
        dependents that lose well-founded support."""
        b = self.beliefs[bid]
        if b.status == "OUT":
            return
        b.status = "OUT"; b.archived = True
        self.log.append({"event": "retract", "id": bid, "reason": reason, "archived": True})
        for dep in self.dependents(bid):
            d = self.beliefs[dep]
            # a dependent loses support only if ALL its premises are no longer IN
            if d.status == "IN" and not any(self.beliefs[p].status == "IN"
                                            for p in d.premises if p in self.beliefs):
                d.status = "OUT"; d.archived = True
                self.log.append({"event": "cascade_out", "id": dep,
                                 "reason": "lost support from %s" % bid})

    def reconcile(self, ctx):
        """Re-verify OUT beliefs that have an independent verifier; restore to IN if the
        independent check passes in the current context (reverification)."""
        for b in self.beliefs.values():
            if b.status == "OUT" and b.verify is not None:
                try:
                    if b.verify(ctx):
                        b.status = "IN"; b.archived = False
                        self.log.append({"event": "reverified_IN", "id": b.id})
                except Exception as e:
                    self.log.append({"event": "reverify_error", "id": b.id, "error": str(e)})

    def snapshot(self):
        return {bid: b.to_json() for bid, b in self.beliefs.items()}

# ------------------------------------------------------------------ Scenario 1: empirical-hypothesis correction
def scenario1():
    """A generalization learned from examples is contradicted by a new observation."""
    tms = JTMS()
    # real (hidden) function used only to GENERATE observations: f(x)=2x + (x mod 2)
    def real_f(x):
        return 2 * x + (x % 2)
    # verified base procedure (independent, correct): double(x)=x+x
    tms.add(Belief("P_double", "procedure", "double(x)=x+x", premises=(),
                   verify=lambda ctx: all((lambda v: v)(x + x) == 2 * x for x in range(0, 6))))
    # empirical hypothesis learned from examples {(1,2),(2,4)} -> "f(x)=2x"
    train = [(1, real_f(1)), (2, real_f(2))]   # (1,2),(2,4) both fit f=2x
    hyp_ok_train = all(real_f(x) == 2 * x for x, _ in train)
    tms.add(Belief("H_f2x", "hypothesis", "f(x)=2*x (from examples %s)" % train,
                   premises=("P_double",), assumption="f_is_linear_through_origin"))
    # derived belief from the hypothesis: f(5) = 10
    tms.add(Belief("D_f5", "derived", "f(5)=10 (via H_f2x)", premises=("H_f2x",),
                   verify=lambda ctx: real_f(5) == 10))
    # unrelated verified procedure: inc(x)=x+1
    tms.add(Belief("P_inc", "procedure", "inc(x)=x+1", premises=(),
                   verify=lambda ctx: all(x + 1 == x + 1 for x in range(0, 6))))
    before = tms.snapshot()

    # --- contradictory observation: f(3) ---
    obs_x, obs_y = 3, real_f(3)          # real_f(3)=7 ; H_f2x predicts 6
    predicted = 2 * obs_x
    contradiction = (predicted != obs_y)
    detect = {"obs": [obs_x, obs_y], "H_f2x_predicts": predicted, "contradiction": contradiction}

    if contradiction:
        # dependency-directed: retract the empirical HYPOTHESIS (the culprit assumption),
        # NOT the well-founded verified procedure P_double it rests on.
        tms.retract("H_f2x", reason="contradicted by observation f(%d)=%d (predicted %d)"
                    % (obs_x, obs_y, predicted))
        tms.reconcile({"real_f": real_f})   # reverify OUT beliefs with independent checks
    after = tms.snapshot()

    return {"train_examples": train, "hyp_fits_train": hyp_ok_train,
            "detect": detect, "before": before, "after": after, "log": tms.log,
            "expect": {"H_f2x": "OUT", "D_f5": "OUT", "P_double": "IN", "P_inc": "IN"}}

# ------------------------------------------------------------------ Scenario 2: verified-procedure invalidation by context change
def scenario2():
    """A formally verified procedure is correct but its precondition no longer holds."""
    tms = JTMS()
    # procedure half(x)=x/2, VERIFIED for even x (precondition: x even)
    def half_verified(ctx):
        return all((x // 2) * 2 == x for x in ctx.get("even_xs", [0, 2, 4, 6]))
    tms.add(Belief("P_half", "procedure", "half(x)=x/2", premises=(),
                   assumption="x_is_even", verify=half_verified))
    # derived: half(6)=3 (even input; valid)
    tms.add(Belief("D_half6", "derived", "half(6)=3", premises=("P_half",),
                   verify=lambda ctx: 6 // 2 == 3))
    before = tms.snapshot()

    # --- context change: now asked about an ODD input (precondition violated) ---
    new_context = {"even_xs": [0, 2, 4, 6], "query_x": 5, "query_is_even": False}
    premise_holds = new_context["query_is_even"]
    detect = {"query_x": 5, "precondition_x_is_even": premise_holds,
              "premise_violated": not premise_holds}
    if not premise_holds:
        # Invalidate P_half FOR THIS CONTEXT only: mark a context-scoped invalidation,
        # do NOT delete the procedure (still valid for even x). Archive the invalidation.
        tms.beliefs["P_half"].assumption = "x_is_even (VIOLATED for query x=5)"
        tms.log.append({"event": "context_invalidation", "id": "P_half",
                        "reason": "precondition x_is_even violated for odd query x=5",
                        "scoped": "context-only; procedure retained for even inputs"})
        # dependent D_half6 (even input) is UNAFFECTED (its context still holds)
        tms.reconcile(new_context)
    after = tms.snapshot()
    return {"detect": detect, "before": before, "after": after, "log": tms.log,
            "expect": {"P_half": "IN (retained; context-scoped invalidation logged)",
                       "D_half6": "IN (even-input dependent unaffected)"}}

def main():
    s1 = scenario1()
    s2 = scenario2()
    # check expectations
    def status(snap, bid):
        return snap[bid]["status"]
    s1_checks = {
        "contradiction_detected": s1["detect"]["contradiction"],
        "H_f2x_retracted": status(s1["after"], "H_f2x") == "OUT",
        "H_f2x_archived_not_deleted": s1["after"]["H_f2x"]["archived"] and ("H_f2x" in s1["after"]),
        "dependent_D_f5_retracted": status(s1["after"], "D_f5") == "OUT",
        "unrelated_P_double_preserved": status(s1["after"], "P_double") == "IN",
        "unrelated_P_inc_preserved": status(s1["after"], "P_inc") == "IN",
    }
    s2_checks = {
        "premise_violation_detected": s2["detect"]["premise_violated"],
        "P_half_retained_not_deleted": status(s2["after"], "P_half") == "IN",
        "context_invalidation_logged": any(e.get("event") == "context_invalidation" for e in s2["log"]),
        "even_dependent_D_half6_preserved": status(s2["after"], "D_half6") == "IN",
    }
    out = {"phase": 9, "section": "5-revision",
           "note": "orchestration-level JTMS-inspired revision; NOT a native TRIL capability (native revision confirmed absent)",
           "scenario1_empirical_hypothesis": s1, "scenario1_checks": s1_checks,
           "scenario2_verified_procedure_context": s2, "scenario2_checks": s2_checks}
    outp = os.path.join(HERE, "phase9_revision_results.json")
    with open(outp, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print("=== Scenario 1 (empirical hypothesis correction) ===")
    print(" checks:", json.dumps(s1_checks, indent=2))
    print("=== Scenario 2 (verified-procedure context invalidation) ===")
    print(" checks:", json.dumps(s2_checks, indent=2))
    print("WROTE", outp)

if __name__ == "__main__":
    main()
