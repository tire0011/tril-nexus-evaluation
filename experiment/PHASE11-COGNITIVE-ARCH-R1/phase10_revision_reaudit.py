"""Phase 11 adaptation/revision re-audit for Phase 10.

Compares complete fresh relearning with L# fresh learning and Adaptive L# using the
previous model as a reference. Adaptive L# is labeled reference-assisted relearning unless
the measurements demonstrate reuse; it is not called incremental belief revision by
assumption. A separate diagnostic monitor measures interactions until the old model's
prediction first disagrees with the changed environment.
"""
from pathlib import Path
import json
import os
import random
import time

from aalpy.learning_algs import run_Lsharp, run_adaptive_Lsharp
from aalpy.SULs.AutomataSUL import AutomatonSUL
from aalpy.utils import AutomatonGenerators as AG

from phase10_interaction_reaudit import (
    IN, OUT_ALPH, CountingSUL, PhaseRandomWalkEqOracle, run_active, accuracy)

HERE = Path(__file__).resolve().parent
OUT = HERE / "phase10_revision_reaudit_results.json"


def summarize(counting, data, model, gt, eval_seed, elapsed, algorithm):
    counts = counting.snapshot()
    learning = counts["learning"]
    conformance = counts["conformance"]
    return {
        "algorithm": algorithm,
        "accuracy": accuracy(gt, model, eval_seed) if model is not None else 0.0,
        "evaluation_seed": eval_seed,
        "learned_states": len(model.states) if model is not None else None,
        "learning_membership_queries": learning["membership_queries"],
        "learning_actions": learning["actions"],
        "learning_resets": learning["resets"],
        "conformance_actions": conformance["actions"],
        "conformance_resets": conformance["resets"],
        "total_actions": learning["actions"] + conformance["actions"],
        "total_resets": learning["resets"] + conformance["resets"],
        "cache_saved": data.get("cache_saved") if data else None,
        "cached_queries": data.get("cache_saved") if data else None,
        "learning_rounds": data.get("learning_rounds") if data else None,
        "elapsed_seconds": round(elapsed, 6),
        "counter_crosscheck": {
            "learning_membership_vs_data": [learning["membership_queries"], data.get("queries_learning") if data else None],
            "learning_actions_vs_data": [learning["actions"], data.get("steps_learning") if data else None],
            "conformance_actions_vs_data": [conformance["actions"], data.get("steps_eq_oracle") if data else None],
            "conformance_resets_vs_data": [conformance["resets"], data.get("queries_eq_oracle") if data else None],
        },
    }


def fresh_lsharp(gt, seed, eq_budget=1000, eval_seed=None):
    eval_seed = seed + 9000 if eval_seed is None else eval_seed
    random.seed(seed)
    counting = CountingSUL(gt)
    oracle = PhaseRandomWalkEqOracle(IN, counting, counting, num_steps=eq_budget,
                                     reset_after_cex=True, reset_prob=0.09)
    started = time.perf_counter()
    model, data = run_Lsharp(alphabet=IN, sul=counting, eq_oracle=oracle,
                             automaton_type="mealy", return_data=True, print_level=0)
    return summarize(counting, data, model, gt, eval_seed, time.perf_counter() - started,
                     "fresh_Lsharp")


def adaptive_lsharp(gt, reference, seed, eq_budget=1000, eval_seed=None):
    eval_seed = seed + 9000 if eval_seed is None else eval_seed
    random.seed(seed)
    counting = CountingSUL(gt)
    oracle = PhaseRandomWalkEqOracle(IN, counting, counting, num_steps=eq_budget,
                                     reset_after_cex=True, reset_prob=0.09)
    started = time.perf_counter()
    model, data = run_adaptive_Lsharp(
        alphabet=IN, sul=counting, references=[reference], eq_oracle=oracle,
        automaton_type="mealy", rebuilding=True, state_matching="Approximate",
        return_data=True, print_level=0)
    result = summarize(counting, data, model, gt, eval_seed, time.perf_counter() - started,
                       "adaptive_Lsharp_previous_reference")
    result["reference_assistance"] = {"rebuilding": True, "state_matching": "Approximate",
                                       "previous_model_supplied": True}
    return result


def detection_monitor(old_model, changed_gt, seed, max_actions=2000, segment_length=20):
    """Diagnostic online monitor using only old-model predictions and env outputs."""
    env = AutomatonSUL(changed_gt)
    hypothesis = AutomatonSUL(old_model)
    rng = random.Random(seed)
    env.pre()
    hypothesis.pre()
    resets = 1
    actions = 0
    model_errors = 0
    for index in range(max_actions):
        if index and index % segment_length == 0:
            env.pre()
            hypothesis.pre()
            resets += 1
        inp = rng.choice(IN)
        try:
            predicted = hypothesis.step(inp)
        except Exception:
            predicted = None
            model_errors += 1
        observed = env.step(inp)
        actions += 1
        if predicted != observed:
            return {"detected": True, "monitor_actions": actions,
                    "monitor_resets": resets, "model_errors": model_errors,
                    "detection_basis": "first old-model/environment output mismatch"}
    return {"detected": False, "monitor_actions": actions,
            "monitor_resets": resets, "model_errors": model_errors,
            "detection_basis": "no mismatch within bounded monitor budget"}


def mutate(gt, seed):
    changed = gt.copy()
    state = changed.states[seed % len(changed.states)]
    inp = IN[seed % len(IN)]
    old_output = state.output_fun[inp]
    state.output_fun[inp] = 1 - old_output
    return changed, {"state_id": state.state_id, "input": inp,
                     "old_output": old_output, "new_output": state.output_fun[inp]}


def main():
    results = {"phase": 11, "run_id": os.environ.get("PHASE11_RUN_ID"),
               "component": "Phase 10 adaptation/revision re-audit",
               "tool": "AALpy 2.1.0", "eq_step_budget": 1000,
               "metric_definitions": {"cached_queries": "whole-query CacheSUL hits (AALpy cache_saved), not environment actions", "actions": "environment input symbols"},
               "held_out_evaluation": "400 evaluator-only sequences; the same changed-environment evaluation seed is used for old, complete, fresh and adaptive models",
               "runs": []}
    for seed in (99, 100, 101):
        random.seed(seed)
        gt = AG.generate_random_mealy_machine(num_states=4, input_alphabet=IN,
                                              output_alphabet=OUT_ALPH,
                                              ensure_minimality=True)
        original_eval_seed = 800000 + seed * 10
        changed_eval_seed = original_eval_seed + 1
        original = run_active(gt, seed + 5000, 1000, eval_seed=original_eval_seed)
        old_model = original["model"]
        changed_gt, mutation = mutate(gt, seed)
        detection = detection_monitor(old_model, changed_gt, seed + 12000)
        complete = run_active(changed_gt, seed + 6000, 1000, eval_seed=changed_eval_seed)
        complete_summary = {k: v for k, v in complete.items() if k not in ("model", "data")}
        complete_summary.update({
            "algorithm": "complete_fresh_Lstar",
            "learned_states": len(complete["model"].states),
            "learning_membership_queries": complete["counts"]["learning"]["membership_queries"],
            "cache_saved": complete["data"].get("cache_saved"),
            "cached_queries": complete["data"].get("cache_saved"),
            "learning_rounds": complete["data"].get("learning_rounds"),
        })
        try:
            fresh = fresh_lsharp(changed_gt, seed + 7000, eval_seed=changed_eval_seed)
        except Exception as exc:
            fresh = {"algorithm": "fresh_Lsharp", "error": "%s: %s" % (type(exc).__name__, exc)}
        try:
            adaptive = adaptive_lsharp(changed_gt, old_model, seed + 8000, eval_seed=changed_eval_seed)
        except Exception as exc:
            adaptive = {"algorithm": "adaptive_Lsharp_previous_reference",
                        "error": "%s: %s" % (type(exc).__name__, exc)}
        record = {
            "seed": seed,
            "mutation": mutation,
            "original_evaluation_seed": original_eval_seed,
            "changed_evaluation_seed": changed_eval_seed,
            "original_accuracy": original["accuracy"],
            "old_model_accuracy_on_changed_env": accuracy(changed_gt, old_model, changed_eval_seed),
            "detection_monitor": detection,
            "complete_relearning": complete_summary,
            "fresh_lsharp": fresh,
            "adaptive_reference": adaptive,
        }
        if "total_actions" in complete_summary and "total_actions" in adaptive:
            record["comparison"] = {
                "complete_vs_adaptive_total_actions_ratio": round(
                    complete_summary["total_actions"] / max(1, adaptive["total_actions"]), 4),
                "complete_vs_adaptive_learning_actions_ratio": round(
                    complete_summary["learning_actions"] / max(1, adaptive["learning_actions"]), 4),
                "adaptive_reused_previous_model": "reference supplied; cost comparison reported, not assumed",
            }
        results["runs"].append(record)
        print("seed=%s detection=%s complete_actions=%s fresh=%s adaptive=%s" % (
            seed, detection["detected"], complete_summary.get("total_actions"),
            fresh.get("total_actions"), adaptive.get("total_actions")))
    OUT.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
