---
name: rule-change
description: How to change a window lifecycle, booking, cancellation or attendance rule in Sdacha Queue — from the active reglament clause or owner decision to code, contract, state map and tests.
triggers:
  - the task changes a window lifecycle, booking, cancellation or attendance rule
  - a window status, close/reopen rule, threshold, refusal code or check order changes in backend/app/rules.py
  - a change to api/openapi.yaml, Slot.blockReason, Booking.cancelBlockReason or DayEntry that follows from a reglament clause or D-NN
checks:
  - python3 tools/check_refs.py
  - python3 design/check_contrast.py
  - python3 design/check_tokens.py
  - python3 tools/ai/docs_check.py --out /tmp/docs_check.md
  - python3 tools/mcp/selftest.py
  - npx -y @fission-ai/openspec@2.2.0 validate --all --strict
  - npx -y @redocly/cli@2.85.0 lint api/openapi.yaml
  - (cd backend && uv run pytest -q && uv run ruff check . && uv run ruff format --check .)
  - (cd frontend && npm run typecheck && npm run lint && npm test)
  - 'git show origin/main:api/openapi.yaml > /tmp/base-openapi.yaml && docker run --rm -v "$PWD:/w" -v /tmp/base-openapi.yaml:/base-openapi.yaml:ro -w /w tufin/oasdiff breaking /base-openapi.yaml api/openapi.yaml --fail-on ERR'
---

# Skill: change a booking or window rule

## Input

- A clause of the reglament edition in force (`status: active`, currently `docs/reglament/REG-QUEUE-2.md`, §N.M) or an owner decision `D-NN` from `docs/product/owner-decisions.md`.
- Existing open proposals in `openspec/changes/` (excluding `archive/`) and unresolved questions in `docs/product/PRD.md` §7.
- The change spec in `openspec/changes/<id>/`: proposal, spec delta (`specs/<spec>/spec.md`), tasks.
- If the clause or decision is not in the reglament or `docs/product/owner-decisions.md` — stop, record the open question in `docs/product/PRD.md` §7 or the issue, and ask the owner. Interpreting the rule yourself is not allowed.

## Change

- `backend/app/db.py` — table constraints and explicit migration or demo DB reset notes if the schema changes (no migrations exist);
- `backend/app/rules.py` — pure rule functions, no database and no clock;
- `backend/app/service.py` — `day_schedule` filters, `BOOKING_ERRORS` / `CANCEL_ERRORS`, and check order;
- `backend/tests/test_boundaries.py` — threshold boundaries (and `test_spec_*.py` for scenario coverage);
- `api/openapi.yaml` — response shape, refusal code, `info.version`;
- `design/state-map.md` and `design/DESIGN.md` — distinct state rows and copy per `blockReason` / `cancelBlockReason`;
- `frontend/src/view.ts`, `frontend/src/view.test.ts` and `frontend/e2e/flows.spec.ts` — state rows per `design/state-map.md` and live flows (plus affected screen components such as `Student.tsx` / `TeacherDay.tsx` when controls or legends change).

## Do not change

- `backend/app/generated/models.py` and `frontend/src/api/schema.d.ts` — generated from the contract: `sh backend/scripts/gen.sh` and `npm run gen` in `frontend/`.
- `docs/reglament/**` — the owner changes the reglament.
- Expectations of already written tests.

## Steps

1. Take the reglament edition in force by metadata (`status: active`, `effective_from`), not by the highest number: `REG-QUEUE-3` is a draft.
2. Check `docs/product/PRD.md` §7 and open folders in `openspec/changes/` (excluding `archive/`) for unresolved owner questions or overlapping proposals (such as `keep-window-cancel-reason` or `day-schedule-shows-cancelled`).
3. Write a given → when → then scenario into the OpenSpec change (`openspec/changes/<id>/specs/<spec>/spec.md`) and cite the reglament clause or the `D-NN`. Include boundary cases, refusals, and the effect on existing bookings/records.
4. If a new refusal code or response shape appeared, add the code to `api/openapi.yaml` `ErrorCode` with the clause or `D-NN` it rests on, bump `info.version`, and check how existing `Window` / `DayEntry` consumers behave (avoid breaking `Window.status` filters in `day_schedule`). Order of edits: spec → design/state map and contract → code. Regenerate backend and frontend models/types.
5. Fix the rule in `backend/app/rules.py` (and `db.py` / `service.py` where needed). One function decides, and both the POST and the availability flags call it (see `booking_block`), so the flag in GET and the POST response never disagree at the same moment. Document and test check precedence in `booking_block` (e.g. window closed vs `FORBIDDEN`, `NO_SHOW_LIMIT`, `WINDOW_CANCELLED`, `SLOT_TAKEN`, `TOO_LATE`).
6. Put the threshold boundary in `backend/tests/test_boundaries.py`: three cases — a second before the threshold, exactly at it, a second after. Example: `LEAD_CASES = [(7201, 201), (7200, 201), (7199, 409)]`.
7. Update `design/state-map.md` (and `design/DESIGN.md` if component variants or rules change), then update `frontend/src/view.ts`, `frontend/src/view.test.ts` and `frontend/e2e/flows.spec.ts` as needed. Distinguish visible states by `blockReason` / `cancelBlockReason` — do not merge distinct refusal reasons into a single label or legend.

## Never

- Edit a test expectation to get a green run.
- Change the reglament to fit the code.
- Interpret a disputable rule yourself: stop and ask the owner.
- Merge distinct `Slot.blockReason` values into a single visual state or legend.
- Implement out-of-scope features (bulk operations, notifications, approvals, booking transfer) — see `docs/product/PRD.md` §6 and the issue's Out of scope.
- Hand-edit generated files.
- Say «done» until every command in `checks` has passed.