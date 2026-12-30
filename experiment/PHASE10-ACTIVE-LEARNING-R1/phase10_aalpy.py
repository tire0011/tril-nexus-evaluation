"""Phase 10 — Autonomous experimental learning via AALpy (established active automata
learning library, https://github.com/DES-Lab/AALpy). Reuses AALpy's own algorithms and
benchmark SULs; no custom benchmark environment and no task-specific intelligence.

Part 1: reproduce AALpy's Angluin DFA benchmark (active L* + passive RPNI).
Part 2: comparative eval on random Mealy machines (ground truth known to evaluator only):
        A random exploration (transition coverage vs queries),
        B passive RPNI (accuracy vs dataset size, prefix-closed data),
        C active L* (interactions to reach a correct model + held-out accuracy).
        Matched interaction budgets where feasible.
Part 3: persistence (save + reload in a fresh subprocess), adaptation (rule change ->
        re-learn), transfer (model tested on a different environment).

Documented assumptions: active L*/L# assume a deterministic, resettable SUL and complete
observation of outputs after each input. Passive RPNI is offline and needs prefix-closed
data for Mealy machines. Equivalence testing uses random-walk conformance testing
(RandomWalkEqOracle), NOT a perfect oracle, so a learned model can occasionally be
incomplete; held-out accuracy is therefore reported independently of AALpy's internal
conformance check.
"""
import sys, os, json, time, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import psutil
from aalpy.utils import AutomatonGenerators as AG, get_Angluin_dfa, load_automaton_from_file
from aalpy.SULs.AutomataSUL import AutomatonSUL
from aalpy.SULs import DfaSUL
from aalpy.learning_algs import run_Lstar, run_RPNI
from aalpy.oracles import RandomWalkEqOracle

PROC = psutil.Process()
RESULTS_PATH = os.path.join(HERE, 'phase10_aalpy_results.json')

def rss():
    return round(PROC.memory_info().rss / (1024 * 1024), 1)

# ---------- ground-truth traversal helpers (evaluator-side only) ----------
def gt_outputs(gt, seq):
    """Output list produced by ground-truth Mealy machine for an input sequence."""
    cur = gt.initial_state
    outs = []
    for inp in seq:
        outs.append(cur.output_fun[inp])
        cur = cur.transitions[inp]
    return outs

def mealy_accuracy(gt, model, n_seq=400, max_len=8, seed=0):
    """Fraction of held-out input sequences where model outputs match ground truth.

    An input-incomplete model that cannot produce an output for an unseen input
    (KeyError/undefined transition) is counted as INCORRECT: this directly measures
    whether the learned model generalizes to inputs it did not observe during learning.
    """
    rng = random.Random(seed)
    alphabet = gt.get_input_alphabet()
    ms = AutomatonSUL(model)
    correct = 0
    for _ in range(n_seq):
        seq = tuple(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
        try:
            pred = ms.query(seq)
        except Exception:
            pred = None  # model cannot handle this input -> generalization failure
        if pred is not None and gt_outputs(gt, seq) == pred:
            correct += 1
    return round(correct / n_seq, 4)

def transition_coverage(gt, traces):
    """Fraction of ground-truth (state,input) transitions exercised by the traces."""
    total = {(s.state_id, inp) for s in gt.states for inp in gt.get_input_alphabet()}
    covered = set()
    for seq in traces:
        cur = gt.initial_state
        for inp in seq:
            covered.add((cur.state_id, inp))
            cur = cur.transitions[inp]
    return round(len(covered & total) / max(1, len(total)), 4)

def prefix_closed_mealy_data(gt, num_traces, max_len, seed):
    """Build prefix-closed RPNI data [(input_prefix, last_output), ...] from random traces."""
    rng = random.Random(seed)
    alphabet = gt.get_input_alphabet()
    data = {}
    steps = 0
    for _ in range(num_traces):
        seq = [rng.choice(alphabet) for _ in range(rng.randint(1, max_len))]
        outs = gt_outputs(gt, seq)
        steps += len(seq)
        for k in range(1, len(seq) + 1):
            data[tuple(seq[:k])] = outs[k - 1]
    return [[list(k), v] for k, v in data.items()], steps

results = {"phase": 10, "tool": "AALpy 2.1.0", "sections": {}}

# ================= Part 1: reproduce Angluin DFA benchmark =================
print("=== Part 1: reproduce AALpy Angluin DFA benchmark ===")
gt_dfa = get_Angluin_dfa()
ALPH_DFA = gt_dfa.get_input_alphabet()
sul_dfa = DfaSUL(gt_dfa)
eq = RandomWalkEqOracle(ALPH_DFA, sul_dfa, num_steps=4000)
t0 = time.perf_counter()
dfa_model, dfa_data = run_Lstar(alphabet=ALPH_DFA, sul=sul_dfa, eq_oracle=eq,
                                automaton_type='dfa', return_data=True, print_level=0)
dfa_time = time.perf_counter() - t0

def dfa_acc(model, n=400, seed=0):
    gs, ms = DfaSUL(gt_dfa), DfaSUL(model)
    rng = random.Random(seed); correct = 0
    for _ in range(n):
        seq = tuple(rng.choice(ALPH_DFA) for _ in range(rng.randint(1, 8)))
        try:
            pred = ms.query(seq)
        except Exception:
            pred = None
        if pred is not None and gs.query(seq) == pred:
            correct += 1
    return round(correct / n, 4)

# passive DFA: labeled (seq, accept) data
from aalpy.utils import generate_input_output_data_from_automata
dfa_data_labeled = generate_input_output_data_from_automata(
    gt_dfa, num_sequences=400, min_seq_len=1, max_seq_len=8, sequance_type='labeled_sequences')
t1 = time.perf_counter()
dfa_passive = run_RPNI(dfa_data_labeled, automaton_type='dfa', print_info=False)
dfa_passive_time = time.perf_counter() - t1
results["sections"]["part1_angluin_dfa"] = {
    "ground_truth_states": len(gt_dfa.states),
    "active_Lstar": {"learned_states": len(dfa_model.states), "time_s": round(dfa_time, 4),
                     "queries_learning": dfa_data.get("queries_learning"),
                     "queries_eq_oracle": dfa_data.get("queries_eq_oracle"),
                     "learning_rounds": dfa_data.get("learning_rounds"),
                     "accuracy_unseen": dfa_acc(dfa_model)},
    "passive_RPNI": {"learned_states": len(dfa_passive.states) if dfa_passive else None,
                     "time_s": round(dfa_passive_time, 4), "num_traces": len(dfa_data_labeled),
                     "accuracy_unseen": dfa_acc(dfa_passive) if dfa_passive else None},
}
p1 = results["sections"]["part1_angluin_dfa"]
print("  active L*: states=%d q_learn=%s q_eq=%s rounds=%s acc=%s" % (
    p1["active_Lstar"]["learned_states"], p1["active_Lstar"]["queries_learning"],
    p1["active_Lstar"]["queries_eq_oracle"], p1["active_Lstar"]["learning_rounds"],
    p1["active_Lstar"]["accuracy_unseen"]))
print("  passive RPNI: states=%s traces=%d acc=%s" % (
    p1["passive_RPNI"]["learned_states"], p1["passive_RPNI"]["num_traces"],
    p1["passive_RPNI"]["accuracy_unseen"]))

# ================= Part 2: comparative eval on random Mealy machines =================
print("=== Part 2: comparative eval on random Mealy machines ===")
IN = ['a', 'b', 'c']; OUT_ALPH = [0, 1]
comp = []
for seed in (11, 22, 33, 44):
    random.seed(seed)
    gt = AG.generate_random_mealy_machine(num_states=4, input_alphabet=IN, output_alphabet=OUT_ALPH,
                                          ensure_minimality=True)
    nstates = len(gt.states)
    # C: active L*
    sul = AutomatonSUL(gt)
    eq = RandomWalkEqOracle(IN, sul, num_steps=5000)
    t0 = time.perf_counter()
    model_c, data_c = run_Lstar(alphabet=IN, sul=sul, eq_oracle=eq, automaton_type='mealy',
                                return_data=True, print_level=0)
    t_c = time.perf_counter() - t0
    acc_c = mealy_accuracy(gt, model_c, seed=seed)
    q_learn = data_c.get("queries_learning", 0)
    q_eq = data_c.get("queries_eq_oracle", 0)
    steps_learn = data_c.get("steps_learning", 0)
    # B: passive RPNI, budget matched to active's membership STEPS
    n_traces_b = max(30, steps_learn // 4)
    data_b, steps_b = prefix_closed_mealy_data(gt, n_traces_b, max_len=6, seed=seed + 500)
    model_b = run_RPNI(data_b, automaton_type='mealy', print_info=False)
    acc_b = mealy_accuracy(gt, model_b, seed=seed) if model_b else 0.0
    # B2: passive with a much larger dataset (to show scaling)
    data_b2, steps_b2 = prefix_closed_mealy_data(gt, n_traces_b * 8, max_len=6, seed=seed + 900)
    model_b2 = run_RPNI(data_b2, automaton_type='mealy', print_info=False)
    acc_b2 = mealy_accuracy(gt, model_b2, seed=seed) if model_b2 else 0.0
    # A: random exploration coverage at matched query count
    rng = random.Random(seed + 1000)
    rand_traces = [[rng.choice(IN) for _ in range(rng.randint(1, 6))] for _ in range(q_learn)]
    cov_a = transition_coverage(gt, rand_traces)
    rec = {"seed": seed, "gt_states": nstates,
           "A_random": {"num_random_traces": q_learn, "transition_coverage": cov_a},
           "B_passive_matched": {"traces": n_traces_b, "dataset_steps": steps_b,
                                 "accuracy_unseen": acc_b,
                                 "learned_states": len(model_b.states) if model_b else None},
           "B_passive_large": {"traces": n_traces_b * 8, "dataset_steps": steps_b2,
                               "accuracy_unseen": acc_b2,
                               "learned_states": len(model_b2.states) if model_b2 else None},
           "C_active_Lstar": {"membership_queries": q_learn, "eq_queries": q_eq,
                              "membership_steps": steps_learn,
                              "learning_rounds": data_c.get("learning_rounds"),
                              "learned_states": len(model_c.states),
                              "accuracy_unseen": acc_c, "time_s": round(t_c, 4)}}
    comp.append(rec)
    print("  seed=%d gt=%d | A cov=%.2f | B acc=%.2f (large %.2f) | C acc=%.2f q_learn=%s steps=%s rounds=%s" % (
        seed, nstates, cov_a, acc_b, acc_b2, acc_c, q_learn, steps_learn, data_c.get("learning_rounds")))
results["sections"]["part2_comparative"] = comp

# ================= Part 3: persistence / adaptation / transfer =================
print("=== Part 3: persistence / adaptation / transfer ===")
random.seed(99)
gt = AG.generate_random_mealy_machine(num_states=4, input_alphabet=IN, output_alphabet=OUT_ALPH,
                                      ensure_minimality=True)
sul = AutomatonSUL(gt)
eq = RandomWalkEqOracle(IN, sul, num_steps=5000)
model, data = run_Lstar(alphabet=IN, sul=sul, eq_oracle=eq, automaton_type='mealy',
                        return_data=True, print_level=0)
acc_before = mealy_accuracy(gt, model, seed=5)

# persistence: save model (AALpy .dot format), reload in a FRESH subprocess
mpath_base = os.path.join(HERE, 'phase10_learned_mealy')
model.save(mpath_base, file_type='dot')
mpath = mpath_base + '.dot'
reload_code = (
    "import sys,json; sys.path.insert(0,r'%s');"
    "from aalpy.utils import load_automaton_from_file;"
    "m=load_automaton_from_file(r'%s', automaton_type='mealy');"
    "print('JSON_RESULT:'+json.dumps({'states':len(m.states),'alphabet':m.get_input_alphabet()}))"
    % (HERE, mpath))
r = subprocess.run([sys.executable, "-c", reload_code], capture_output=True, text=True, timeout=90)
reload_info = None
for line in r.stdout.splitlines():
    if line.startswith("JSON_RESULT:"):
        reload_info = json.loads(line[len("JSON_RESULT:"):])
persistence = {"model_file": os.path.basename(mpath),
               "reload_fresh_process": reload_info,
               "reload_ok": reload_info is not None and reload_info.get("states") == len(model.states),
               "model_file_bytes": os.path.getsize(mpath) if os.path.exists(mpath) else None}

# adaptation: flip one transition's output in the ground truth (rule change), then re-learn
gt_mut = gt.copy()
changed = False
for s in gt_mut.states:
    for inp in list(s.output_fun.keys()):
        s.output_fun[inp] = 1 - s.output_fun[inp]  # flip output bit = rule change
        changed = True
        break
    if changed:
        break
acc_old_on_mut = mealy_accuracy(gt_mut, model, seed=5)  # old model vs mutated env
sul_m = AutomatonSUL(gt_mut)
eq_m = RandomWalkEqOracle(IN, sul_m, num_steps=5000)
model_m, data_m = run_Lstar(alphabet=IN, sul=sul_m, eq_oracle=eq_m, automaton_type='mealy',
                            return_data=True, print_level=0)
acc_new = mealy_accuracy(gt_mut, model_m, seed=5)
adaptation = {"rule_changed": changed,
              "old_model_accuracy_on_new_env": acc_old_on_mut,
              "detection": "old model mispredicts after rule change (accuracy drops)",
              "relearn_membership_queries": data_m.get("queries_learning"),
              "relearn_rounds": data_m.get("learning_rounds"),
              "new_model_accuracy": acc_new,
              "original_accuracy": acc_before}

# transfer: model of gt tested on a DIFFERENT random Mealy machine
random.seed(177)
gt_other = AG.generate_random_mealy_machine(num_states=4, input_alphabet=IN, output_alphabet=OUT_ALPH,
                                            ensure_minimality=True)
acc_transfer = mealy_accuracy(gt_other, model, seed=7)
transfer = {"source_states": len(gt.states), "target_states": len(gt_other.states),
            "model_accuracy_on_unseen_env": acc_transfer,
            "note": "low accuracy expected: memorizing one environment is not general meta-learning"}

results["sections"]["part3_persistence_adaptation_transfer"] = {
    "persistence": persistence, "adaptation": adaptation, "transfer": transfer}
print("  persistence reload_ok=%s bytes=%s" % (persistence["reload_ok"], persistence["model_file_bytes"]))
print("  adaptation: old_acc_on_new=%.2f relearn_q=%s rounds=%s new_acc=%.2f (orig %.2f)" % (
    acc_old_on_mut, data_m.get("queries_learning"), data_m.get("learning_rounds"), acc_new, acc_before))
print("  transfer: model_acc_on_unseen_env=%.2f" % acc_transfer)

results["cpu_rss_mb"] = rss()
with open(RESULTS_PATH, "w") as fh:
    json.dump(results, fh, indent=2, default=str)
print("WROTE", RESULTS_PATH)
