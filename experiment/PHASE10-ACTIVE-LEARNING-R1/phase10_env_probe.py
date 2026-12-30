"""Phase 10 Sec 2 — interactive-environment assessment probe (reproducible).

Checks availability of the candidate established interactive environments and runs a
smoke test on those that are installed. Documents precise blockers rather than
reconstructing unavailable environments.

Findings (this machine, venv-engine):
- dm_alchemy (Symbolic Alchemy): NOT on PyPI ('No matching distribution'); source build
  requires DeepMind dm-env/dm-tree/absl stack. Blocked on Windows CPU (see Phase 7B).
- xland-minigrid (XLand-MiniGrid): NOT on PyPI; source build requires JAX. Blocked.
- minigrid 3.4.0: INSTALLED; Gymnasium gridworld smoke test PASSES (Discrete(7) actions,
  partial observability via image observation).
- aalpy 2.1.0: INSTALLED; provides established active-automata-learning benchmark SULs.

Conclusion: AALpy's own benchmark SULs (Angluin DFA + randomly generated Mealy machines via
AALpy AutomatonGenerators) are selected as the interactive environment. They are the
established benchmarks for active automata learning, genuinely hide internal state, are
deterministic and resettable (matching L* assumptions), and need no custom world/adapter.
MiniGrid is a partially-observable visual RL environment; adapting it to discrete active
automata learning would require an observation-discretization/determinism wrapper that
constitutes task-specific representation engineering (disallowed) and its hidden rules are
fixed level generation, not learnable finite-state dynamics.
"""
import importlib, subprocess, sys, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'phase10_env_probe.json')
res = {"phase": 10, "section": 2, "tool": "environment probe", "checks": {}}

for mod, label in [('dm_alchemy', 'Symbolic Alchemy (dm_alchemy)'),
                   ('xland_minigrid', 'XLand-MiniGrid'),
                   ('minigrid', 'MiniGrid'),
                   ('aalpy', 'AALpy')]:
    try:
        m = importlib.import_module(mod)
        res["checks"][label] = {"import": "OK", "version": getattr(m, '__version__', 'unknown')}
    except Exception as e:
        res["checks"][label] = {"import": "FAIL", "error": f"{type(e).__name__}: {e}"}

# PyPI availability dry-run for the two source-only packages
for pkg in ['dm_alchemy', 'xland-minigrid']:
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', pkg, '--dry-run'],
                       capture_output=True, text=True, timeout=120)
    blob = r.stdout + r.stderr
    err_line = next((ln.strip() for ln in blob.splitlines() if 'No matching distribution' in ln or ln.startswith('ERROR')), '')
    res["checks"][f"pypi:{pkg}"] = {"available_on_pypi": 'No matching distribution' not in blob,
                                    "detail": err_line}

# MiniGrid smoke test (established Gymnasium gridworld)
try:
    import gymnasium as gym
    smoke = {}
    for env_id in ['MiniGrid-Empty-8x8-v0', 'MiniGrid-DoorKey-8x8-v0']:
        env = gym.make(env_id)
        obs, info = env.reset(seed=0)
        steps = 0
        for _ in range(10):
            obs, r, term, trunc, info = env.step(env.action_space.sample())
            steps += 1
            if term or trunc:
                obs, info = env.reset()
        smoke[env_id] = {"steps": steps, "action_space": str(env.action_space),
                         "obs_keys": list(obs.keys()) if isinstance(obs, dict) else type(obs).__name__}
        env.close()
    res["checks"]["minigrid_smoke"] = smoke
except Exception as e:
    res["checks"]["minigrid_smoke"] = {"error": f"{type(e).__name__}: {e}"}

res["selected_environment"] = (
    "AALpy established benchmark SULs (Angluin DFA + randomly generated Mealy machines via "
    "AALpy AutomatonGenerators): established active-automata-learning benchmarks, deterministic, "
    "resettable, hidden internal state, no custom world or adapter required.")
res["blocked"] = {
    "Symbolic Alchemy": "dm_alchemy not on PyPI; source build needs DeepMind dm-env/dm-tree stack (impractical on Windows CPU, cf. Phase 7B).",
    "XLand-MiniGrid": "xland-minigrid not on PyPI; source build requires JAX; RL meta-learning env needing trained neural policies (conflicts with no-external-neural-runtime + CPU constraints).",
    "MiniGrid": "Runs, but partially-observable visual RL env; adapting to discrete active automata learning needs a task-specific discretization/determinism wrapper (disallowed); hidden rules are fixed level generation, not learnable finite-state dynamics."}

with open(OUT, 'w') as fh:
    json.dump(res, fh, indent=2, default=str)
print(json.dumps(res, indent=2, default=str))
print("WROTE", OUT)
