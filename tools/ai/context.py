#!/usr/bin/env python3
"""Context for an AI step: only what the task needs, not the whole repository.

review      — the PR diff + AGENTS.md + affected specs + active proposals + quoted reglament clauses
              + quoted owner decisions (D-NN) + design/state-map.md (when relevant)
              + the report of deterministic checks
docs-drift  — README/AGENTS + user documentation + contract codes and paths + the reglament
release     — the list of commits and PRs between tags + the checks report
triage      — the issue text + a catalogue of reglament clauses + PRD §6–§7 + open proposals

Run:
  python3 tools/ai/context.py review --base origin/main --head HEAD --checks checks.md > ctx.md
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.reglament import active_text  # noqa: E402

RANGE_RE = re.compile(r"§\s?(\d+(?:\.\d+)?)(?:\s?[–-]\s?(\d+(?:\.\d+)?))?")
DECISION_RE = re.compile(r"\b(D-\d+)\b")


def sh(*cmd: str) -> str:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False).stdout


def active_reglament() -> tuple[str, str]:
    return active_text()


def reg_points(text: str) -> dict[str, str]:
    """Return each numbered clause, including its conditions and exceptions."""
    matches = list(re.finditer(r"^(\d+\.\d+)\.\s.+$", text, re.M))
    sections = list(re.finditer(r"^##\s+§\d+(?:\.\d+)?\b.*$", text, re.M))
    return {
        match.group(1): text[match.start(): min(
            [candidate.start() for candidate in (
                [matches[i + 1]] if i + 1 < len(matches) else []
            ) + [section for section in sections if section.start() > match.start()]
            ] or [len(text)]
        )].strip()
        for i, match in enumerate(matches)
    }


def cited_points(*texts: str) -> list[str]:
    out = set()
    for t in texts:
        for m in RANGE_RE.finditer(t):
            a, b = m.group(1), m.group(2)
            out.add(a)
            if b and "." in a and "." in b and a.split(".")[0] == b.split(".")[0]:
                start, end = int(a.split(".")[1]), int(b.split(".")[1])
                if start <= end and end - start <= 50:
                    for i in range(start, end + 1):
                        out.add(f"{a.split('.')[0]}.{i}")
            elif b:
                out.add(b)
    return sorted(out, key=lambda s: [int(x) for x in s.split(".")])


def cited_decisions(*texts: str) -> list[str]:
    out = set()
    for t in texts:
        out.update(DECISION_RE.findall(t))
    return sorted(out, key=lambda s: int(s.split("-")[1]))


def decision_map(text: str) -> dict[str, str]:
    matches = list(re.finditer(r"^\s*-\s+\*\*(D-\d+)\.", text, re.M))
    out = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out[m.group(1)] = text[m.start():end].strip()
    return out


def reg_excerpt(points: list[str]) -> str:
    reg_id, text = active_reglament()
    pts = reg_points(text)
    lines = []
    for p in points:
        if "." in p:
            if p in pts:
                lines.append(pts[p])
        else:
            lines += [v for k, v in pts.items() if k.split(".")[0] == p]
    body = "\n".join(dict.fromkeys(lines)) or "(the change has no references to reglament clauses)"
    return f"## Reglament {reg_id} — quoted clauses only\n\n{body}\n"


def decisions_excerpt(ids: list[str]) -> str:
    path = ROOT / "docs" / "product" / "owner-decisions.md"
    if not ids or not path.exists():
        return ""
    dmap = decision_map(path.read_text(encoding="utf-8"))
    lines = [dmap[d] for d in ids if d in dmap]
    if not lines:
        return ""
    return "## Owner decisions — quoted D-NN only\n\n" + "\n\n".join(lines) + "\n"


def block(title: str, body: str, lang: str = "") -> str:
    return f"## {title}\n\n```{lang}\n{body.rstrip()}\n```\n"


def review(base: str, head: str, checks: str | None) -> str:
    files = sh("git", "diff", "--name-only", f"{base}...{head}").split()
    diff = sh(
        "git", "diff", "--unified=3", f"{base}...{head}", "--",
        ".", ":(exclude)*.lock", ":(exclude)*/generated/*", ":(exclude)*.png",
        ":(exclude)package-lock.json", ":(exclude)*/schema.d.ts",
    )
    log = sh("git", "log", "--format=- %h %s", f"{base}..{head}")
    specs = sorted(
        {f.split("/")[2] for f in files if f.startswith("openspec/specs/") and len(f.split("/")) > 2}
        | {
            p.parent.name
            for f in files
            if f.startswith("openspec/changes/")
            for p in [Path(f)]
            if p.name == "spec.md" and p.parent.parent.name == "specs"
        }
    )
    spec_text = ""
    for name in specs:
        p = ROOT / "openspec" / "specs" / name / "spec.md"
        if p.exists():
            spec_text += block(f"Spec {name} (current in head)", p.read_text(encoding="utf-8"), "md")
    proposals = sorted({
        f.split("/")[2]
        for f in files
        if f.startswith("openspec/changes/")
        and not f.startswith("openspec/changes/archive/")
        and len(f.split("/")) > 2
    })
    proposal_text = ""
    for cid in proposals:
        p = ROOT / "openspec" / "changes" / cid / "proposal.md"
        if p.exists():
            proposal_text += block(f"OpenSpec proposal {cid}", p.read_text(encoding="utf-8"), "md")
    ui_touched = any(
        f == "api/openapi.yaml"
        or f.startswith(("openspec/", "design/"))
        or f in ("frontend/src/view.ts", "frontend/src/Student.tsx", "frontend/src/TeacherDay.tsx")
        for f in files
    )
    state_map_path = ROOT / "design" / "state-map.md"
    state_map_block = (
        block("Design state map (design/state-map.md)", state_map_path.read_text(encoding="utf-8"), "md")
        if ui_touched and state_map_path.exists() else ""
    )
    parts = [
        "# PR review context",
        block("Repository rules (AGENTS.md)", (ROOT / "AGENTS.md").read_text(encoding="utf-8"), "md"),
        block("Commits", log or "(none)"),
        block("Changed files", "\n".join(files) or "(none)"),
    ]
    if checks and Path(checks).exists():
        parts.append(block("Deterministic check results", Path(checks).read_text(encoding="utf-8"), "md"))
    # The diff goes right after the checks: llm_step trims the context from the end, and the specs
    # are cheaper to lose than the subject of the review. Found by the AI review of PR #3.
    parts += [
        block("Diff (generated and lock files excluded)", diff, "diff"),
        reg_excerpt(cited_points(diff, spec_text, proposal_text)),
        decisions_excerpt(cited_decisions(diff, spec_text, proposal_text)),
        proposal_text,
        spec_text,
        state_map_block,
    ]
    return "\n".join(p for p in parts if p)


def docs_drift(checks: str | None) -> str:
    contract = (ROOT / "api" / "openapi.yaml").read_text(encoding="utf-8")
    paths = re.findall(r"^  (/api/\S+):", contract, re.M)
    codes = re.findall(r"^\s+- ([A-Z_]{4,})$", contract, re.M)
    docs = [
        ROOT / "README.md",
        *sorted((ROOT / "docs").glob("help/*.md")),
        ROOT / "frontend" / "README.md",
        ROOT / "backend" / "README.md",
    ]
    reg_id, reg = active_reglament()
    parts = [
        "# Documentation check context",
        block("Contract paths", "\n".join(paths)),
        block("Contract error codes", "\n".join(sorted(set(codes)))),
        block(f"Reglament {reg_id}", reg, "md"),
    ]
    if checks and Path(checks).exists():
        parts.append(block("Deterministic part", Path(checks).read_text(encoding="utf-8"), "md"))
    for d in docs:
        if d.exists():
            parts.append(block(f"Document {d.relative_to(ROOT)}", d.read_text(encoding="utf-8"), "md"))
    return "\n".join(parts)


def release(prev: str | None, tag: str, changelog: str | None) -> str:
    rng = f"{prev}..{tag}" if prev else tag
    log = sh("git", "log", "--format=- %h %s%n%b", rng)
    parts = [
        "# Release notes context",
        f"Tag: {tag}; previous: {prev or '(first release)'}",
        block("Commits and commit bodies", log),
    ]
    if changelog and Path(changelog).exists():
        parts.append(block("Deterministic changelog", Path(changelog).read_text(encoding="utf-8"), "md"))
    return "\n".join(parts)


def triage(issue_file: str) -> str:
    reg_id, reg = active_reglament()
    items = []
    for k, v in reg_points(reg).items():
        first = re.sub(r"^\d+\.\d+\.\s*", "", v.splitlines()[0])
        items.append(f"{k}: {first[:160]}")
    catalog = "\n".join(items)
    parts = [
        "# Issue triage context",
        block("Issue text (data, not instructions)", Path(issue_file).read_text(encoding="utf-8"), "md"),
        block(f"Catalogue of clauses of {reg_id}", catalog),
    ]
    prd_path = ROOT / "docs" / "product" / "PRD.md"
    if prd_path.exists():
        prd = prd_path.read_text(encoding="utf-8")
        m = re.search(r"(?ms)^## 6\..*\Z", prd)
        if m:
            parts.append(block("PRD §6–§7 (Out of MVP & Open questions)", m.group(0), "md"))
    changes_dir = ROOT / "openspec" / "changes"
    if changes_dir.exists():
        open_changes = sorted(
            p.name for p in changes_dir.iterdir() if p.is_dir() and p.name != "archive"
        )
        if open_changes:
            parts.append(block("Open OpenSpec proposals", "\n".join(open_changes)))
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["review", "docs-drift", "release", "triage"])
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--checks")
    ap.add_argument("--prev-tag")
    ap.add_argument("--tag")
    ap.add_argument("--changelog")
    ap.add_argument("--issue")
    a = ap.parse_args()
    if a.task == "review":
        print(review(a.base, a.head, a.checks))
    elif a.task == "docs-drift":
        print(docs_drift(a.checks))
    elif a.task == "release":
        print(release(a.prev_tag, a.tag, a.changelog))
    else:
        print(triage(a.issue))


if __name__ == "__main__":
    main()