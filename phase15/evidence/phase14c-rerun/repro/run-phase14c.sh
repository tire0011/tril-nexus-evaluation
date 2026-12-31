#!/usr/bin/env bash
# Phase 14C draft v0.1 reproduction (review branch layout; no push, no upstream edits).
# Run from the repository root:  bash phase14c/repro/run-phase14c.sh
# Requires: python3 with jsonschema 4.25.1 + referencing (Draft 2020-12).
set -euo pipefail
cd "$(dirname "$0")/../.."
PY="${PY:-python3}"

echo "== 1. Regenerate Phase 14C fixtures (deterministic, synthetic content only) =="
"$PY" phase14c/fixtures/make_fixtures.py   # expect: 8 valid, 15 negative

echo "== 2. Run v0.1-draft protocol conformance (syntax + lifecycle tiers) =="
"$PY" phase14c/tests/run_conformance.py     # expect: 41 pass, 0 fail, 1 skipped (tier 3)
echo "exit=$?"

echo "== 3. Machine-readable results =="
cat phase14c/results.json

echo "== 4. Phase 14B pilot reference (6/6) - needs COGS train/dev placed beside scripts =="
echo "   See phase14c/phase14b-reference/README.md for provenance + download commands."
echo "   Then: python3 phase14c/phase14b-reference/make_pilot.py && python3 phase14c/phase14b-reference/test_pilot.py"

echo "== 5. Babel/FCG readiness - READ-ONLY metadata only (no execution) =="
# Executing SBCL project scripts remains BLOCKED by owner approval policy (Phase 14B);
# dependency downloads remain unauthorized. See PHASE14C-EDUCATIONAL-CONTRACT-REVIEW.md section C.
