"""Task 3 — external resource-measuring wrapper for the Engine-078 boot.

Runs in the EXISTING evaluation venv (has psutil). Spawns boot_engine_inner.py inside
venv-engine as a subprocess, polls the child's peak RSS / CPU / thread count, and captures
the child's JSON result (boot time, integrity, errors). Reports combined metrics as JSON.

Usage: python boot_engine_measure.py <repo-root> [device] [--timeout SEC]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
WS = HERE.parent
INNER = HERE / 'boot_engine_inner.py'
ENGINE_PY = WS / 'venv-engine' / 'Scripts' / 'python.exe'


def main():
    repo = Path(sys.argv[1]).resolve()
    device = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else 'cpu'
    timeout = 600
    if '--timeout' in sys.argv:
        timeout = int(sys.argv[sys.argv.index('--timeout') + 1])

    cmd = [str(ENGINE_PY), '-B', str(INNER), str(repo), device]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    peak_rss = 0
    peak_cpu = 0.0
    samples = 0
    try:
        p = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                rss = p.memory_info().rss
                peak_rss = max(peak_rss, rss)
                cpu = p.cpu_percent(interval=None)
                peak_cpu = max(peak_cpu, cpu)
                samples += 1
            except psutil.NoSuchProcess:
                break
            if time.time() - t0 > timeout:
                proc.kill()
                break
            time.sleep(0.05)
        out, err = proc.communicate()
    except Exception as e:
        proc.kill()
        out, err = '', f'wrapper error: {e}'

    wall = round(time.time() - t0, 3)
    # child prints a single JSON line as its last stdout line
    child = None
    for line in (out or '').strip().splitlines():
        line = line.strip()
        if line.startswith('{'):
            try:
                child = json.loads(line)
            except Exception:
                pass

    report = {
        'repo': str(repo),
        'device': device,
        'wall_seconds': wall,
        'exit_code': proc.returncode,
        'peak_rss_bytes': peak_rss,
        'peak_rss_mib': round(peak_rss / (1024 * 1024), 1),
        'peak_cpu_percent': peak_cpu,
        'samples': samples,
        'child_result': child,
        'child_stderr_tail': (err or '')[-1500:],
        'child_stdout_tail': (out or '')[-800:],
    }
    outp = WS / 'results' / 'task3-engine-boot.json'
    outp.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print('\nwrote', outp)


if __name__ == '__main__':
    main()
