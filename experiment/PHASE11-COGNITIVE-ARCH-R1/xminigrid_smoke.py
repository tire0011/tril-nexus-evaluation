"""Phase 11 XLand-MiniGrid official API smoke test with pinned input provenance.

The official ``xminigrid`` package and README usage pattern are used on CPU.  The
benchmark bytes are hash-checked before deserialization; only the ruleset ID/count are
recorded, never the ruleset contents.  This is an environment availability probe, not
RL training, active learning, or a TRIL cognitive result.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time
import urllib.request

from sanitize_phase11_evidence import clean_value

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "xminigrid_smoke_results.json"
RECEIPT = HERE / "xland_dataset_provenance.json"
CACHE = ROOT / "external" / "phase11" / "xland-cache"
SOURCE = ROOT / "external" / "phase11" / "xland-minigrid"


def scalar(value):
    try:
        return value.item()
    except Exception:
        try:
            return int(value)
        except Exception:
            return str(value)


def shape(value):
    try:
        return list(value.shape)
    except Exception:
        return None


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha_file(path):
    return sha_bytes(path.read_bytes())


def git_rev(path):
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as exc:
        return "unavailable: %s" % type(exc).__name__


def main():
    # xminigrid reads this setting at import time, so set it before importing it.
    os.environ["XLAND_MINIGRID_DATA"] = str(CACHE)
    import jax
    import numpy as np
    import xminigrid
    from xminigrid.benchmarks import load_benchmark_from_path
    from xminigrid.wrappers import GymAutoResetWrapper

    result = {
        "phase": 11,
        "run_id": os.environ.get("PHASE11_RUN_ID"),
        "component": "XLand-MiniGrid official API smoke test",
        "package": "xminigrid",
        "package_version": xminigrid.__version__,
        "source_revision": git_rev(SOURCE),
        "jax_version": jax.__version__,
        "devices": [str(x) for x in jax.devices()],
        "registered_environment_count": len(xminigrid.registered_environments()),
        "registered_benchmark_count": len(xminigrid.registered_benchmarks()),
        "benchmark": "trivial-21k",
        "environment": "XLand-MiniGrid-R9-25x25",
        "dataset_provenance": {},
        "checks": {},
    }

    def observation_info(timestep):
        obs = np.asarray(timestep.observation)
        return {
            "step_type": scalar(timestep.step_type),
            "reward": scalar(timestep.reward),
            "discount": scalar(timestep.discount),
            "observation_shape": list(obs.shape),
            "observation_sha256": sha_bytes(obs.tobytes()),
            "finite": bool(np.isfinite(obs).all()),
        }

    try:
        receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
        filename = receipt["dataset_filename"]
        data_path = CACHE / filename
        cache_status = "reused" if data_path.is_file() else "downloaded"
        if not data_path.is_file():
            CACHE.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(receipt["dataset_url"], data_path)
        actual_hash = sha_file(data_path)
        actual_bytes = data_path.stat().st_size
        hash_ok = actual_hash == receipt["dataset_sha256"]
        bytes_ok = actual_bytes == receipt["dataset_bytes"]
        license_ok = bool(
            receipt.get("dataset_license_verified")
            and receipt.get("dataset_license") == "Apache-2.0"
            and receipt.get("license_source_sha256")
            and receipt.get("dataset_api_commit_sha")
        )
        provenance_ok = hash_ok and bytes_ok and license_ok
        result["dataset_provenance"] = {
            "receipt": RECEIPT.relative_to(ROOT).as_posix(),
            "dataset_url": receipt["dataset_url"],
            "dataset_filename": filename,
            "cache_relative_path": data_path.relative_to(ROOT).as_posix(),
            "cache_status": cache_status,
            "dataset_bytes_expected": receipt["dataset_bytes"],
            "dataset_bytes_observed": actual_bytes,
            "dataset_sha256_expected": receipt["dataset_sha256"],
            "dataset_sha256_observed": actual_hash,
            "hash_verified_before_deserialization": hash_ok and bytes_ok,
            "dataset_license": receipt.get("dataset_license"),
            "dataset_license_verified": license_ok,
            "license_source_url": receipt.get("license_source_url"),
            "license_source_sha256": receipt.get("license_source_sha256"),
            "dataset_api_commit_sha": receipt.get("dataset_api_commit_sha"),
            "provenance_pass": provenance_ok,
            "ruleset_content_logging": "only ruleset ID and count are serialized; ruleset contents are not logged",
        }
        if not provenance_ok:
            raise ValueError("Pinned XLand dataset/provenance verification failed")

        # The official from-path loader is called only after the byte hash check.
        benchmark = load_benchmark_from_path(str(data_path))
        key = jax.random.key(0)
        reset_key, ruleset_key = jax.random.split(key)
        ruleset_id = jax.random.randint(
            ruleset_key, shape=(), minval=0, maxval=benchmark.num_rulesets())
        ruleset = benchmark.get_ruleset(ruleset_id)
        result["dataset_provenance"]["ruleset_id"] = scalar(ruleset_id)
        result["dataset_provenance"]["ruleset_count"] = int(benchmark.num_rulesets())
        env, env_params = xminigrid.make(result["environment"])
        env_params = env_params.replace(ruleset=ruleset)
        env = GymAutoResetWrapper(env)
        started = time.perf_counter()
        timestep = jax.jit(env.reset)(env_params, reset_key)
        reset_seconds = time.perf_counter() - started
        reset_info = observation_info(timestep)
        reset_info["seconds"] = round(reset_seconds, 6)
        result["checks"]["reset"] = reset_info
        steps = []
        for action in (0, 1, 2, 3):
            started = time.perf_counter()
            timestep = jax.jit(env.step)(env_params, timestep, action=action)
            info = observation_info(timestep)
            info["action"] = action
            info["seconds"] = round(time.perf_counter() - started, 6)
            steps.append(info)
        result["checks"]["steps"] = steps
        environment_ok = (
            reset_info["observation_shape"] == [5, 5, 2]
            and reset_info["finite"]
            and len(steps) == 4
            and all(x["observation_shape"] == [5, 5, 2] and x["finite"] for x in steps)
        )
        result["checks"]["environment_pass"] = environment_ok
        result["checks"]["provenance_pass"] = provenance_ok
        result["checks"]["pass"] = environment_ok and provenance_ok
        result["capability_status"] = "PASS" if environment_ok else "FAIL"
        result["provenance_status"] = "VERIFIED" if provenance_ok else "UNKNOWN"
        result["promotable"] = environment_ok and provenance_ok
    except Exception as exc:
        result["checks"]["pass"] = False
        result["checks"]["environment_pass"] = False
        result["checks"]["provenance_pass"] = False
        result["checks"]["exception"] = "%s: %s" % (type(exc).__name__, exc)
        result["capability_status"] = "BLOCKED"
        result["provenance_status"] = "UNKNOWN"
        result["promotable"] = False
    raw_text = json.dumps(result, indent=2, default=str)
    OUT.with_suffix(".raw.log").write_text(raw_text, encoding="utf-8")
    public_text = json.dumps(clean_value(result), indent=2, default=str)
    OUT.write_text(public_text, encoding="utf-8")
    print(public_text)
    print("WROTE", OUT)
    return 0 if result["checks"].get("pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
