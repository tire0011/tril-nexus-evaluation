# Phase 18 exact reproduction commands (executed 2026-12-31 UTC, Windows)

Environment: system `python` = Python 3.14.0 with installed `jsonschema` 4.25.1
(Draft 2020-12) + `referencing`; standard library only otherwise.

    cd phase18
    python fetch_upstream_r1r1.py            # pinned fetch + strict SHA-256 verify
    #   (or: python fetch_upstream_r1r1.py --offline-clone /path/to/TRIL-Nexus)
    #   -> 75/75 files match PROVENANCE.json pins; writes .upstream-cache/.verified-sha256
    python tests/run_all.py
    # exit 0 -> TOTAL: 37 pass, 0 fail, 1 not_run of 38   (run twice, identical counts)
    # artifacts: results/results.json, results/evidence.jsonl,
    #            results/last_run_console.txt, results/SHA256SUMS.txt

    # verify the pinned upstream cache (read-only) against the manifest:
    cd phase18/.upstream-cache && sha256sum -c ../SHA256SUMS.txt   # 75 files OK

Pinned upstream commit: 5334647cba1ce42146328754347ecf628b49901b
(NEXUS-170-DESIGN-B-R1R1). Owner-run scripts and native code were NOT executed.
