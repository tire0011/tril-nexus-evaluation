# 04-owner-run-commands.ps1
# Owner-run experiments (NOT executed by this independent evaluation).
#
# Per the project's AGENTS.md ("YOU ARE NOT ALLOWED TO RUN ANYTHING ... GIVE ME
# THE POWERSHELL COMMAND FOR ME TO RUN THEM") and its immutable-versioning /
# owner-run experiment conventions, the following require explicit human
# execution on the OWNER's machine. They are blocked in this independent
# evaluation environment because:
#   (a) the frozen native cognitive core is loaded by an integrity-gated
#       setup() (study091r4) that hash-verifies a long chain of pinned artifacts
#       (runs/NEXUS-005R6 ... NEXUS-090R3 ...), many of which are Git LFS
#       objects not present in a fresh clone;
#   (b) training.json / custody.json embed absolute <OWNER-MACHINE>\... paths
#       that restore() uses verbatim;
#   (c) the verified environment is Windows + Python 3.10.2 + torch 2.7.1+cu118
#       + CUDA, and training/exam are owner-started.
#
# Each command below is a SINGLE copy-paste line, run from the owner's repo root
# (<OWNER-MACHINE>\components\TRIL-Nexus) with the owner's .venv-neural.

# ---- Official integrity-gated reproduction of the documented exams ----
# NEXUS-115 cold exam (eval-only, zero updates) of the committed predicate-v1 run:
# .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-115\run.py --mode exam --device cuda --beam 16 --fit-dir .\NEXUS-115\runs\predicate-v1 --prepared .\NEXUS-115\runs\predicate-v1\prepared --out .\NEXUS-115\runs\predicate-v1-eval1

# NEXUS-116R1 cold exam (eval-only) of the committed composed-v1 run:
# .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R1\run.py --mode exam --device cuda --beam 16 --fit-dir .\NEXUS-116R1\runs\composed-v1 --prepared .\NEXUS-116R1\runs\composed-v1\prepared --out .\NEXUS-116R1\runs\composed-v1-eval1

# NEXUS-116R2R1 evaluation-only audit (strict metric + schema oracle + contrasts):
# .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R1\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-116R1\runs\composed-v1 --out .\NEXUS-116R2R1\runs\audit-v2

# ---- Native cognitive core (lineage B) dynamic capabilities ----
# These exercise learning / persistence / transfer / contradiction handling /
# error recovery / counterfactual reasoning in the integrated dialogue runtime.
# They are the capabilities this independent evaluation could only assess by
# code inspection (BLOCKED here). Representative owner-run entry points:
#
# NEXUS-090R4 dialogue runtime (latest integrated native loop):
# .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-090R4\run.py --device cuda --out .\NEXUS-090R4\runs\independent-eval1
#
# NEXUS-078 bounded grounded acquisition (learning / acquisition lifecycle):
# .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-078\run.py --device cuda --out .\NEXUS-078\runs\independent-eval1
#
# NOTE: exact owner-run commands and required --out folder names are documented
# in each version's own README.md; consult the specific version's README before
# running, and use a FRESH --out folder (the runners refuse to overwrite).

Write-Host @"
This script documents owner-run commands; it does not execute them.
See the commented single-line commands above, and each version's README.md.
"@
