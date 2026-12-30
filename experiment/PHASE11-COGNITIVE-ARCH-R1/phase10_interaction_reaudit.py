"""Phase 11 re-audit of Phase 10 active/passive interaction accounting.

Uses AALpy 2.1.0 unchanged. A counting SUL sits underneath AALpy's CacheSUL so that
cache hits are not mistaken for environment interactions. It records, separately:
- learning membership queries, actions (input symbols), and resets;
- conformance-testing actions and resets (RandomWalkEqOracle);
- cache hits and total environment actions/resets.

Passive RPNI data is collected through the same SUL query interface. For each active
run, passive arms are constructed with exactly the same total action and reset counts
(one reset per collected trace), and a second arm matches only learning membership
actions/resets. Held-out evaluator queries are reported separately and are not included
in learning interaction totals.
"""
from pathlib import Path
import json
import os
import random
import time

from aalpy.base import SUL
from aalpy.learning_algs import run_Lstar, run_RPNI
from aalpy.oracles import RandomWalkEqOracle
from aalpy.SULs.AutomataSUL import AutomatonSUL
from aalpy.utils import AutomatonGenerators as AG

HERE = Path(__file__).resolve().parent
OUT = HERE / "phase10_interaction_reaudit_results.json"
IN = ["a", "b", "c"]
OUT_ALPH = [0, 1]


def empty_counts():
    return {"membership_queries": 0, "actions": 0, "resets": 0, "posts": 0}


class CountingSUL(SUL):
    """SUL wrapper counting actual calls that reach the wrapped automaton."""

    def __init__(self, automaton):
        super().__init__()
        self.automaton = automaton
        self.phase = "learning"
        self.counts = {p: empty_counts() for p in ("learning", "conformance", "passive")}

    def _current(self):
        return self.counts[self.phase]

    def pre(self):
        self._current()["resets"] += 1
        self.automaton.reset_to_initial()

    def post(self):
        self._current()["posts"] += 1

    def step(self, letter=None):
        self._current()["actions"] += 1
        return self.automaton.step(letter)

    def query(self, word):
        self._current()["membership_queries"] += 1
        return super().query(word)

    def snapshot(self):
        return {p: dict(v) for p, v in self.counts.items()}


class PhaseRandomWalkEqOracle(RandomWalkEqOracle):
    """Mark the conformance phase while retaining AALpy's oracle behavior."""

    def __init__(self, alphabet, sul, counting, **kwargs):
        super().__init__(alphabet, sul, **kwargs)
        self.counting = counting

    def find_cex(self, hypothesis):
        previous = self.counting.phase
        self.counting.phase = "conformance"
        try:
            return super().find_cex(hypothesis)
        finally:
            self.counting.phase = previous


def gt_outputs(gt, seq):
    cur = gt.initial_state
    outputs = []
    for inp in seq:
        outputs.append(cur.output_fun[inp])
        cur = cur.transitions[inp]
    return outputs


def accuracy(gt, model, seed, n_seq=400, max_len=8):
    """Evaluator-only held-out accuracy; these queries are not learning interactions."""
    rng = random.Random(seed)
    model_sul = AutomatonSUL(model)
    correct = 0
    for _ in range(n_seq):
        seq = tuple(rng.choice(IN) for _ in range(rng.randint(1, max_len)))
        try:
            predicted = model_sul.query(seq)
        except Exception:
            predicted = None
        if predicted is not None and predicted == gt_outputs(gt, seq):
            correct += 1
    return round(correct / n_seq, 4)


def run_active(gt, seed, eq_budget, eval_seed=None):
    # All arms in a paired comparison must see the same evaluator-only sequences.
    eval_seed = seed + 7000 if eval_seed is None else eval_seed
    random.seed(seed)
    counting = CountingSUL(gt)
    oracle = PhaseRandomWalkEqOracle(
        IN, counting, counting, num_steps=eq_budget,
        reset_after_cex=True, reset_prob=0.09)
    started = time.perf_counter()
    model, data = run_Lstar(
        alphabet=IN, sul=counting, eq_oracle=oracle, automaton_type="mealy",
        return_data=True, print_level=0)
    elapsed = time.perf_counter() - started
    counts = counting.snapshot()
    learning = counts["learning"]
    conformance = counts["conformance"]
    total_actions = learning["actions"] + conformance["actions"]
    total_resets = learning["resets"] + conformance["resets"]
    return {
        "model": model,
        "data": data,
        "counts": counts,
        "total_actions": total_actions,
        "total_resets": total_resets,
        "learning_actions": learning["actions"],
        "learning_resets": learning["resets"],
        "conformance_actions": conformance["actions"],
        "conformance_resets": conformance["resets"],
        "elapsed_seconds": round(elapsed, 6),
        "cache_saved": data.get("cache_saved"),
        "cached_queries": data.get("cache_saved"),
        "accuracy": accuracy(gt, model, eval_seed),
        "evaluation_seed": eval_seed,
        "counter_crosscheck": {
            "learning_membership_vs_data": [learning["membership_queries"], data.get("queries_learning")],
            "learning_actions_vs_data": [learning["actions"], data.get("steps_learning")],
            "conformance_actions_vs_data": [conformance["actions"], data.get("steps_eq_oracle")],
            "conformance_resets_vs_data": [conformance["resets"], data.get("queries_eq_oracle")],
        },
    }


def collect_rpni(gt, seed, total_actions, total_resets, label, eval_seed=None):
    """Collect exactly total_actions actions and total_resets resets through SUL.query."""
    eval_seed = seed + 8000 if eval_seed is None else eval_seed
    if total_resets <= 0 or total_actions < total_resets:
        return {"label": label, "error": "budget requires total_actions >= total_resets > 0",
                "total_actions": total_actions, "total_resets": total_resets}
    counting = CountingSUL(gt)
    counting.phase = "passive"
    rng = random.Random(seed)
    base, remainder = divmod(total_actions, total_resets)
    lengths = [base + (1 if i < remainder else 0) for i in range(total_resets)]
    data_by_prefix = {}
    started = time.perf_counter()
    for length in lengths:
        seq = tuple(rng.choice(IN) for _ in range(length))
        outputs = counting.query(seq)
        for k in range(1, len(seq) + 1):
            data_by_prefix[tuple(seq[:k])] = outputs[k - 1]
    collection_seconds = time.perf_counter() - started
    data = [[list(prefix), output] for prefix, output in data_by_prefix.items()]
    started = time.perf_counter()
    model = run_RPNI(data, automaton_type="mealy", print_info=False)
    learning_seconds = time.perf_counter() - started
    counts = counting.snapshot()["passive"]
    return {
        "label": label,
        "model": model,
        "data": data,
        "counts": counts,
        "total_actions": counts["actions"],
        "total_resets": counts["resets"],
        "membership_queries": counts["membership_queries"],
        "conformance_actions": 0,
        "conformance_resets": 0,
        "collection_seconds": round(collection_seconds, 6),
        "rpni_seconds": round(learning_seconds, 6),
        "accuracy": accuracy(gt, model, eval_seed) if model is not None else 0.0,
        "evaluation_seed": eval_seed,
        "learned_states": len(model.states) if model is not None else None,
        "prefix_closed_examples": len(data),
    }


def public_active(arm):
    return {k: v for k, v in arm.items() if k not in ("model", "data")}


def public_passive(arm):
    return {k: v for k, v in arm.items() if k not in ("model", "data")}


def main():
    results = {
        "phase": 11,
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "component": "Phase 10 interaction-accounting re-audit",
        "tool": "AALpy 2.1.0",
        "metric_definitions": {
            "membership_queries": "whole queries reaching CountingSUL (cache misses); each can contain multiple actions",
            "cached_queries": "whole-query CacheSUL hits (AALpy cache_saved); zero environment actions on a hit",
            "actions": "environment input symbols, not queries",
        },
        "seeds": [11, 22, 33, 44],
        "eq_step_budgets": [250, 1000, 5000],
        "held_out_evaluation": "400 evaluator-only sequences per model; excluded from interaction totals; identical evaluation seed and sequences across arms within each paired run",
        "runs": [],
    }
    for seed in (11, 22, 33, 44):
        random.seed(seed)
        gt = AG.generate_random_mealy_machine(
            num_states=4, input_alphabet=IN, output_alphabet=OUT_ALPH,
            ensure_minimality=True)
        for eq_budget in (250, 1000, 5000):
            # Pair every arm on the same held-out sequences as well as on interaction budgets.
            eval_seed = 700000 + seed * 1000 + eq_budget
            active = run_active(gt, seed + eq_budget, eq_budget, eval_seed=eval_seed)
            passive_total = collect_rpni(
                gt, seed + 10000 + eq_budget,
                active["total_actions"], active["total_resets"], "matched_total",
                eval_seed=eval_seed)
            passive_learning = collect_rpni(
                gt, seed + 20000 + eq_budget,
                active["learning_actions"], active["learning_resets"], "matched_learning_only",
                eval_seed=eval_seed)
            record = {
                "seed": seed,
                "gt_states": len(gt.states),
                "eq_step_budget": eq_budget,
                "evaluation_seed": eval_seed,
                "active": public_active(active),
                "passive_matched_total": public_passive(passive_total),
                "passive_matched_learning_only": public_passive(passive_learning),
            }
            record["comparison"] = {
                "active_accuracy": active["accuracy"],
                "passive_total_accuracy": passive_total.get("accuracy"),
                "passive_learning_accuracy": passive_learning.get("accuracy"),
                "active_total_actions": active["total_actions"],
                "passive_total_actions": passive_total.get("total_actions"),
                "active_total_resets": active["total_resets"],
                "passive_total_resets": passive_total.get("total_resets"),
                "active_learning_actions": active["learning_actions"],
                "passive_learning_actions": passive_learning.get("total_actions"),
                "active_conformance_actions": active["conformance_actions"],
                "active_conformance_resets": active["conformance_resets"],
                "note": "Total arms match actions and resets exactly; active additionally performs conformance testing, while passive RPNI is offline after collection.",
            }
            results["runs"].append(record)
            print(
                "seed=%s eq=%s active_acc=%s total_actions=%s resets=%s | "
                "passive_total_acc=%s actions=%s resets=%s | passive_learning_acc=%s actions=%s" % (
                    seed, eq_budget, active["accuracy"], active["total_actions"],
                    active["total_resets"], passive_total.get("accuracy"),
                    passive_total.get("total_actions"), passive_total.get("total_resets"),
                    passive_learning.get("accuracy"), passive_learning.get("total_actions")))
    OUT.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
