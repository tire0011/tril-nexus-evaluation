"""AALpy end-to-end API probe: generate a random Mealy machine (ground truth),
wrap as SUL, run active L* and passive Alergia, capture query counts + accuracy."""
import random, time
from aalpy.utils import AutomatonGenerators as AG
from aalpy.SULs.AutomataSUL import AutomatonSUL
from aalpy.learning_algs import run_Lstar, run_Alergia
from aalpy.oracles import RandomWalkEqOracle

random.seed(7)
IN = ['a', 'b', 'c']
OUT = [0, 1]

# ground-truth Mealy machine (the 'environment'; hidden state)
gt = AG.generate_random_mealy_machine(num_states=4, input_alphabet=IN, output_alphabet=OUT,
                                      ensure_minimality=True)
print('ground-truth Mealy: states=%d  inputs=%s outputs=%s' % (len(gt.states), IN, OUT))
print('gt random seed set; state ids:', [s.state_id for s in gt.states])

# wrap as SUL (the learner only sees input->output via step/query)
sul = AutomatonSUL(gt)
print('SUL type:', type(sul).__name__)
print('SUL attrs with query/cache:', [a for a in dir(sul) if 'query' in a.lower() or 'cache' in a.lower() or 'num' in a.lower()])

# ---- active learning: L* ----
eq = RandomWalkEqOracle(IN, sul, num_steps=3000)
t0 = time.perf_counter()
result = run_Lstar(alphabet=IN, sul=sul, eq_oracle=eq, automaton_type='mealy',
                   return_data=True, print_level=0)
dt = time.perf_counter() - t0
model, data = result
print('\n=== L* active ===')
print('learned states:', len(model.states), ' time=%.3fs' % dt)
print('return_data keys:', list(data.keys()) if isinstance(data, dict) else type(data))
if isinstance(data, dict):
    for k, v in data.items():
        if not isinstance(v, (list, dict)):
            print('  %s = %s' % (k, v))

# query count: check sul / oracle attributes
for obj, nm in ((sul, 'sul'), (eq, 'eq_oracle')):
    qs = {a: getattr(obj, a) for a in dir(obj) if 'query' in a.lower() or 'num' in a.lower() or 'cache' in a.lower()
          and not a.startswith('_') and not callable(getattr(obj, a))}
    print('%s query-ish attrs: %s' % (nm, qs))

# ---- accuracy on unseen sequences ----
def seq_output(machine, seq):
    machine.reset()
    return [machine.step(l) for l in seq]

random.seed(123)
test_seqs = [[random.choice(IN) for _ in range(random.randint(1, 6))] for _ in range(200)]
correct = 0
for seq in test_seqs:
    if seq_output(gt, seq) == seq_output(model, seq):
        correct += 1
print('\nL* model accuracy on 200 unseen sequences: %d/200 = %.3f' % (correct, correct / 200))
print('bisimilar to ground truth:', gt == model if hasattr(gt, '__eq__') else 'n/a')
