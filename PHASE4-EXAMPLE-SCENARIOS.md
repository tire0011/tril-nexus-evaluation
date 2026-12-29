# Phase 4 — Example interaction scenarios & instructions

## Launch
```powershell
cd <WORKSPACE>
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-CognitivePlayground.ps1
# open http://127.0.0.1:8137/   (or add -OpenBrowser; -Port 9000 to change port)
```
The page banner states this is a **component-level** playground (not the integrated Engine) and labels **native** (green) vs **adapter** (amber) functionality.

## Scenario 1 — Native language parsing (chat mode)
Mode: **Chat / parse (native)**.
- `the daxu contains 3 apples.` → native parser binds the **OOV** word `daxu` into a containment frame (`owner=daxu, item=apples, quantity=3`). Shows dynamic entity binding on an unseen word.
- `grace has 9 oranges.` → possession frame with unseen entities bound.
- `there are not 15 marbles in the barrel.` → negative containment (`@there_in`, `@negative`).
- `what is 2+2?` → flagged **unsupported** (outside the parser's contract) — no fabricated parse.

## Scenario 2 — Teach a new concept, then test inheritance (structured mode)
Mode: **Teach (structured)**, then **Ask (structured)**. Watch the **Concepts** and **Provenance** inspectors.
1. Teach `isa(daxu, container)` — register unknown concept + associate with existing `container`.
2. Teach `can(container, contain)` — existing competency on the class.
3. Teach `instance(fido, daxu)` — class vs instance.
4. Teach `contains(fido, apples, 3)` — instance-level fact.
5. Ask `isa?(daxu, container)` → adapter **True** (direct); native memory **True** (exact retrieval).
6. Ask `can?(daxu, contain)` → **adapter True (inherited)**; **native memory abstains** ("no native inheritance"). ← the Phase 4 finding, live.
7. Ask `isa?(fido, container)` → adapter **True** (fido→daxu→container); native abstains.
8. Ask `contains?(fido, apples)` → both **True** (directly stored).

## Scenario 3 — Transfer + negative controls
1. Teach `isa(wug, daxu)`.
2. Ask `isa?(wug, container)` → adapter **True** (transitive wug→daxu→container); native abstains.
3. Ask `isa?(daxu, vehicle)` → **abstain** (untaught; no false generalization).
4. Ask `can?(daxu, fly)` → **abstain**.
5. Ask `isa?(gronk, container)` → **abstain** (unknown entity; no fabrication).

## Scenario 4 — Contradiction / correction
1. (after Scenario 2) Teach `not_isa(daxu, container)` — a correction.
2. Ask `isa?(daxu, container)` → adapter **False/uncertain** (retracted, provenance kept); **native memory still True** (it cannot reconsider). ← contradiction-handling contrast.
3. Inspect **Provenance** — both the original assertion and the retraction are logged.

## Scenario 5 — Native formal VM (competencies)
Mode: **Formal VM (native)**.
- `3 * 4` → `12` (native nexus015g executes acquired procedure `mul`, which composes `add`).
- `5 + 6` → `11`.
- Inspect **Competencies** — lists native VM procedures (`add, dub, iszero, mul`).
- A missing procedure (e.g. an unacquired operator) → VM **abstains (None)** rather than fabricating.

## Scenario 6 — Session persistence & reset
- **Save**, then **Reload** → taught concepts/facts persist (native memory + adapter store).
- **New test session** → fresh isolated session.
- **Reset** → clears learned concepts/memory/trace; asking `isa?(daxu, container)` now **abstains**.

## Notes
- Concept teaching is **structured-input only**: the native parser does not understand "X is a Y" concept statements, so natural-language concept acquisition is **unsupported** and disclosed as such.
- The **concept store is adapter code** (Phase 4 System C reference), included to show what genuine concept learning requires — it is **not** a demonstrated native TRIL capability.
