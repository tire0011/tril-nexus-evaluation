"""Phase 11 Symbolic Alchemy official-source smoke test.

Uses the official dm_alchemy symbolic Python environment, not the Unity/Docker
environment. This smoke result records action specs, observation shapes, and hashes only;
full-suite fixture/expected-output payloads are assessed separately in the reproduction
audit. This is an environment availability probe, not a learning result.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess

from sanitize_phase11_evidence import clean_value

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SOURCE = ROOT / "external" / "phase11" / "dm_alchemy"
OUT = HERE / "alchemy_symbolic_smoke_results.json"


def git_rev(path):
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        return "unavailable: %s" % type(exc).__name__


def main():
    import numpy as np
    import dm_alchemy
    from dm_alchemy import symbolic_alchemy

    result = {
        "phase": 11,
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "component": "Symbolic Alchemy official-source smoke test",
        "package": "dm-alchemy",
        "package_version": dm_alchemy.__version__,
        "source_revision": git_rev(SOURCE),
        "level_name": "perceptual_mapping_randomized_with_random_bottleneck",
        "seed": 123,
        "num_trials": 1,
        "max_steps_per_trial": 5,
        "checks": {},
    }
    try:
        env = symbolic_alchemy.get_symbolic_alchemy_level(
            level_name=result["level_name"], seed=result["seed"],
            num_trials=result["num_trials"],
            max_steps_per_trial=result["max_steps_per_trial"])
        spec = env.action_spec()
        result["checks"]["action_spec"] = {
            "minimum": int(spec.minimum), "maximum": int(spec.maximum),
            "shape": list(spec.shape), "dtype": str(spec.dtype),
        }
        timestep = env.reset()
        obs = np.asarray(timestep.observation["symbolic_obs"])
        result["checks"]["reset"] = {
            "step_type": int(timestep.step_type),
            "observation_shape": list(obs.shape),
            "observation_sha256": hashlib.sha256(obs.tobytes()).hexdigest(),
            "finite": bool(np.isfinite(obs).all()),
        }
        steps = []
        for action in (0, 1, 2, 3):
            timestep = env.step(action)
            obs = np.asarray(timestep.observation["symbolic_obs"])
            steps.append({
                "action": action,
                "step_type": int(timestep.step_type),
                "reward": None if timestep.reward is None else float(timestep.reward),
                "discount": None if timestep.discount is None else float(timestep.discount),
                "observation_shape": list(obs.shape),
                "observation_sha256": hashlib.sha256(obs.tobytes()).hexdigest(),
                "finite": bool(np.isfinite(obs).all()),
            })
        result["checks"]["steps"] = steps
        result["checks"]["pass"] = (
            result["checks"]["reset"]["finite"]
            and len(steps) == 4
            and all(x["finite"] and x["observation_shape"] == [39] for x in steps)
        )
    except Exception as exc:
        result["checks"]["pass"] = False
        result["checks"]["exception"] = "%s: %s" % (type(exc).__name__, exc)
    raw_text = json.dumps(result, indent=2, default=str)
    OUT.with_suffix(".raw.log").write_text(raw_text, encoding="utf-8")
    public_text = json.dumps(clean_value(result), indent=2, default=str)
    OUT.write_text(public_text, encoding="utf-8")
    print(public_text)
    print("WROTE", OUT)
    return 0 if result["checks"].get("pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
