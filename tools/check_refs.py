#!/usr/bin/env python3
"""Traceability check: reglament → specs → contract → state map.

Checks:
1. every §N.M reference in the specs, active change deltas, the PRD and the contract points to an
   existing clause of the reglament edition in force;
2. every OpenSpec requirement references a reglament clause or an owner decision (D-NN), and every
   D-NN reference in specs, active change deltas and the contract exists in owner-decisions.md;
3. every error code from ErrorCode in the contract is mapped to a reglament clause or marked as
   technical (the metadata block inside the ErrorCode description);
4. every error code mentioned in the specs (HTTP status or blockReason/cancelBlockReason) exists in
   the contract, and vice versa — every non-technical contract code is covered by at least one
   scenario;
5. every contract ErrorCode has a row in design/state-map.md §4.

Run: python3 tools/check_refs.py  (standard library only)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.reglament import active_text, points  # noqa: E402

SPECS = sorted((ROOT / "openspec" / "specs").glob("*/spec.md"))
CHANGE_SPECS = sorted((ROOT / "openspec" / "changes").glob("*/specs/*/spec.md"))
CONTRACT = ROOT / "api" / "openapi.yaml"
PRD = ROOT / "docs" / "product" / "PRD.md"
DECISIONS = ROOT / "docs" / "product" / "owner-decisions.md"
DESIGN_STATE_MAP = ROOT / "design" / "state-map.md"


def cited(text: str) -> set[str]:
    out = set()
    for m in re.finditer(r"§\s?(\d+(?:\.\d+)?)(?:\s?[–-]\s?(\d+(?:\.\d+)?))?", text):
        a, b = m.group(1), m.group(2)
        out.add(a)
        if b and "." in a and "." in b and a.split(".")[0] == b.split(".")[0]:
            for i in range(int(a.split(".")[1]), int(b.split(".")[1]) + 1):
                out.add(f"{a.split('.')[0]}.{i}")
        elif b:
            out.add(b)
    return out


def main() -> int:
    reg_id, reg_text = active_text()
    valid = points(reg_text)
    decisions_text = DECISIONS.read_text(encoding="utf-8")
    decisions = set(re.findall(r"\|\s*(D-\d+)\s*\|", decisions_text)) | set(
        re.findall(r"^\s*-\s+\*\*(D-\d+)\.", decisions_text, re.M)
    )
    errors: list[str] = []

    contract = CONTRACT.read_text(encoding="utf-8")
    for path in [*SPECS, *CHANGE_SPECS, PRD, CONTRACT]:
        for ref in sorted(cited(path.read_text(encoding="utf-8")) - valid):
            errors.append(f"{path.relative_to(ROOT)}: §{ref} is not in {reg_id}")

    for d in sorted(set(re.findall(r"\bD-\d+\b", contract)) - decisions):
        errors.append(f"api/openapi.yaml: references a missing {d}")

    spec_codes: set[str] = set()
    for spec in SPECS:
        text = spec.read_text(encoding="utf-8")
        spec_codes |= set(re.findall(r"`\d{3} ([A-Z_]+)`", text))
        spec_codes |= set(re.findall(r"`(?:blockReason|cancelBlockReason)\s*=\s*([A-Z_]+)`", text))
        for block in re.split(r"^### Requirement: ", text, flags=re.M)[1:]:
            title, body = block.split("\n", 1)
            head = body.split("#### Scenario")[0]
            refs = re.findall(r"\bD-\d+\b", head)
            if not cited(head) and not refs:
                errors.append(f"{spec.relative_to(ROOT)}: requirement «{title}» has no reglament reference")
            for d in refs:
                if d not in decisions:
                    errors.append(f"{spec.relative_to(ROOT)}: «{title}» references a missing {d}")

    for spec in CHANGE_SPECS:
        for d in sorted(set(re.findall(r"\bD-\d+\b", spec.read_text(encoding="utf-8"))) - decisions):
            errors.append(f"{spec.relative_to(ROOT)}: references a missing {d}")

    ec_match = re.search(r"(?m)^    ErrorCode:\n((?:(?:      .*)?\n)+)", contract)
    ec_block = ec_match.group(1) if ec_match else ""
    enum = re.search(r"(?m)^      enum:\n((?:        - [A-Z_]+\n)+)", ec_block)
    codes = re.findall(r"- ([A-Z_]+)", enum.group(1)) if enum else []
    desc_match = re.search(r"(?m)^      description: \|\n((?:        .*\n|\n)+)", ec_block)
    desc_block = desc_match.group(1) if desc_match else ec_block
    mapping = dict(re.findall(r"^\s+-\s+([A-Z_]+):\s*(.+)", desc_block, re.M))
    technical = {c for c, v in mapping.items() if v.strip() == "technical"}
    for code in codes:
        if code not in mapping:
            errors.append(f"api/openapi.yaml: code {code} is not mapped to a reglament clause")
        elif code not in technical:
            d_refs = re.findall(r"\bD-\d+\b", mapping[code])
            if not cited(mapping[code]) and not d_refs:
                errors.append(f"api/openapi.yaml: code {code}: «{mapping[code]}» — no § reference")
            for d in d_refs:
                if d not in decisions:
                    errors.append(f"api/openapi.yaml: code {code} references a missing {d}")
    for code in sorted(spec_codes - set(codes)):
        errors.append(f"openspec: code {code} is in a scenario but not in the contract")
    for code in sorted(set(codes) - technical - spec_codes):
        errors.append(f"api/openapi.yaml: code {code} is not covered by any OpenSpec scenario")

    if DESIGN_STATE_MAP.exists():
        sm_text = DESIGN_STATE_MAP.read_text(encoding="utf-8")
        sm_s4 = re.search(r"(?ms)^## 4\..*?(?=^## \d+\.|\Z)", sm_text)
        sm_codes = set(re.findall(r"`([A-Z][A-Z_]{3,})`", sm_s4.group(0) if sm_s4 else sm_text))
        for code in sorted(set(codes) - sm_codes):
            errors.append(f"design/state-map.md §4: contract error code {code} has no row")

    for e in errors:
        print("ERROR:", e)
    print(
        f"{reg_id}: clauses {len(valid)}; specs {len(SPECS)}; error codes {len(codes)}; "
        f"trace errors {len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())