## What

<!-- In one or two sentences: what this PR changes for a user or for the team. -->

## Why

<!-- Where the task comes from: an issue, a review or design finding, a reglament clause (§N.M), an owner decision (D-NN). -->

## Spec change

- OpenSpec change: `openspec/changes/<id>/` (or «behaviour does not change»)
- Contract `api/openapi.yaml`: <!-- fields, codes, version; «unchanged» -->
- Generated code regenerated: <!-- backend/scripts/gen.sh, the frontend client -->
- Design / state map: `design/state-map.md` (updated / unchanged; distinct states per `blockReason`)
- API changes (if breaking): <!-- list breaking changes and client impact, or «none» -->
- Owner decisions / open questions: <!-- D-NN, or link to docs/product/PRD.md §7 -->

## How it was verified

- [ ] `python3 tools/check_refs.py`
- [ ] `python3 design/check_contrast.py && python3 design/check_tokens.py`
- [ ] `python3 tools/ai/docs_check.py --out /tmp/docs_check.md`
- [ ] `python3 tools/mcp/selftest.py`
- [ ] `npx -y @fission-ai/openspec@2.2.0 validate --all --strict`
- [ ] `npx -y @redocly/cli@2.85.0 lint api/openapi.yaml`
- [ ] `cd backend && uv run pytest -q` — <!-- the test count; which ones are new; was there a red run before the implementation -->
- [ ] `(cd frontend && npm run typecheck && npm run lint && npm test)` (and `npm run e2e` for UI/API changes)
- [ ] A mutation or a manual boundary check: <!-- what was broken and what went red -->

## Not done / risks

<!-- What is explicitly out of scope (not implemented), left for the next PR, or touches other parts (frontend, migration/demo DB, documentation). -->

<!-- Rules: AGENTS.md. One PR — one change; a defect fix and a new feature go in separate PRs. -->