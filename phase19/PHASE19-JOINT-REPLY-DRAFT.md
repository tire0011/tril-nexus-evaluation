# Phase 19 — proposed joint reply on NEXUS-170-DESIGN-B-R2 (DRAFT, not sent)

Subject: R2 M1 candidate review — recommend accept; two clarifications

Hi Dragos,

We completed the independent evaluator-side review of NEXUS-170-DESIGN-B-R2
(@ 9b74b619). We verified the package against the pinned commit at git-object
level (all manifest hashes match; the commit is design-only relative to the
5334647 native baseline), re-ran the public non-cognitive checks evaluator-side
(88/88 pass: R2 fixtures, 63 migrated R1R1 counterparts, legacy 63/63
against frozen R1R1 schemas, lifecycle cases L01–L11, vectors V01–V12), and
independently reproduced the TRIL-CJ-1 canonical digests with the Trail of
Bits rfc8785 v0.1.4 implementation rather than the upstream serializer — V01–V06
match exactly, and the V07–V10 rejections (duplicate keys, NaN, unsafe
integers, lone surrogates) behave as specified. The separate transport
request_id / educational event_id model is correct as proposed; we confirmed a
retry with a new request_id yields an identical tril-event-v1 event digest.

Recommendation: **accept R2 (0.4-proposed-joint-m1 / m1-candidate-r2) as the
joint M1 candidate**. We found no blocking issue. Two clarifications, both
minor: (1) please publish the exact recipe behind the R1R1 tree_digest_sha256
(per-file hashes all verify; the aggregate digest was computed over the owner
working tree and is line-ending sensitive — evaluators verifying on Windows
should hash git blob bytes or disable autocrlf); (2) confirm the mechanism
by which budgets are declared cumulative vs per-event in the M1 adapter config.

We agree with the honest boundaries: raw-language examination and autonomous
reconsideration stay unsupported, feedback remains evidence-only, schema
validation is not lifecycle or cognitive validation, and Tier 4/5 remain
NOT_RUN. Our SYSTEM-LEARNING-R1 evidence (0/32 cold, 32/32 staged, 24/32
matched-shuffled with the H3 order confound, 32/32 fresh-subprocess reload;
single seed) is consistent with the staged-order requirement and we make no
full-system-learning claim.

With your approval of the register rows marked REQUIRES_JOINT_APPROVAL
(1, 3, 4, 5, 6, 7, 13, 18), we can proceed directly to the minimal M1 adapter
scoped to the eight mapped operations — no further research phases needed.

— René (evaluator side)
