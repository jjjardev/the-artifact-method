"""Draft a vNext spec from a legacy v0.x spec plus a coverage map."""
import json
import re
import shutil
from pathlib import Path

from . import spec

AC_RE = re.compile(r"^\s*(?:- )?(AC-\d+)\.\s*(.*?)\s*$")
RULE_RE = re.compile(
    r"^\s*(?:(\d+\.\d+)\.|- ((?:G|NG|PT|DC)-\d+)\.)\s*(.*?)\s*$")
TEST_TOKEN_RE = re.compile(
    r"(?:^|\s)(?:test\s+|pytest(?:\s+-q)?\s+)?"
    r"([A-Za-z0-9_./-]+\.py(?:::[A-Za-z0-9_:.-]+)?)")


class MigrateError(ValueError):
    """Migration refused due to input/output state."""


def _extract(spec_dir):
    text = (spec_dir / "spec.md").read_text(encoding="utf-8-sig")
    items = []
    for _idx, lineno, line in spec.active_lines(text):
        am = AC_RE.match(line)
        if am:
            items.append({"kind": "ac", "source_id": am.group(1),
                          "line": lineno, "text": am.group(2).strip()})
            continue
        rm = RULE_RE.match(line)
        if rm:
            source_id = rm.group(1) or rm.group(2)
            items.append({"kind": "rule", "source_id": source_id,
                          "line": lineno, "text": rm.group(3).strip()})
    return items


def _count_legacy_decisions(spec_dir):
    path = spec_dir / "decisions.md"
    if not path.is_file():
        return 0
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return 0
    return sum(1 for line in text.splitlines()
               if re.match(r"^\s*- D\d+\b", line))


def _mapping_cases(spec_dir):
    path = spec_dir / "acceptance-flows.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict) or data.get("tool") != "ac-mapping/1":
        return {}
    cases = {}
    for case in data.get("cases", []):
        if isinstance(case, dict) and isinstance(case.get("ac"), str):
            cases[case["ac"]] = case
    return cases


def _test_link_from_reason(reason):
    if not isinstance(reason, str):
        return None
    r = reason.strip()
    m = TEST_TOKEN_RE.search(r)
    if not m:
        return None
    token = m.group(1)
    starts_test = re.match(r"^(?:test\b|pytest\b)", r, re.IGNORECASE) is not None
    path_like = (token.startswith("tests/") or "/tests/" in token
                 or token.split("/")[-1].startswith("test_"))
    if not (starts_test or path_like):
        return None
    if not spec.is_safe_rel(token.partition("::")[0]):
        return None
    return token


def _slug(item):
    if item["kind"] == "ac":
        return item["source_id"].lower()
    raw = item["source_id"].lower().replace(".", "-")
    return "rule-" + raw


def _existing_flow(spec_dir, flow):
    rel = flow.partition("?")[0]
    candidate = (spec_dir / rel).resolve()
    base = spec_dir.resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        try:
            candidate.relative_to(base.parent)
        except ValueError:
            return None
    return candidate if candidate.is_file() else None


def migrate_spec(old_dir, out_dir):
    old_dir = Path(old_dir)
    out_dir = Path(out_dir)
    if not old_dir.is_dir():
        raise MigrateError(f"legacy spec directory not found: {old_dir}")
    if not (old_dir / "spec.md").is_file():
        raise MigrateError(f"{old_dir}/spec.md not found")
    if out_dir.exists():
        if not out_dir.is_dir():
            raise MigrateError(f"output path exists and is not a directory: {out_dir}")
        if any(out_dir.iterdir()):
            raise MigrateError(f"output directory is not empty: {out_dir}")
    try:
        out_dir.resolve().relative_to(old_dir.resolve())
        inside_source = True
    except ValueError:
        inside_source = False
    if inside_source:
        raise MigrateError("output directory must not be inside the legacy spec directory")
    try:
        items = _extract(old_dir)
    except (OSError, UnicodeDecodeError) as exc:
        raise MigrateError(f"cannot read legacy spec: {exc}") from None
    cases = _mapping_cases(old_dir)
    legacy_decisions = _count_legacy_decisions(old_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("features", "changes", "history", "flows"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    entries = []
    rules = []
    seen_text = {}
    flow_copies = {}
    for item in items:
        text = item["text"]
        evidence = "human owner"
        status = "needs-review"
        reason = "needs evidence review"
        if item["kind"] == "ac":
            case = cases.get(item["source_id"])
            if case:
                kind = case.get("kind")
                if kind == "manual":
                    test_link = _test_link_from_reason(case.get("reason", ""))
                    if test_link:
                        evidence = f"test {test_link}"
                        status = "mapped"
                        reason = "manual reason looked like a test link"
                    else:
                        evidence = "human owner"
                        status = "needs-review"
                        reason = "legacy manual reason not a test path"
                elif kind == "waived":
                    waiver = case.get("waiver_decision") or "legacy waiver"
                    why = str(case.get("reason") or "").strip()
                    evidence = f"waived {waiver}: {why}".strip()
                    status = "mapped"
                    reason = "legacy waiver carried over"
                elif kind == "flow":
                    flow_rel = str(case.get("flow") or "")
                    flow_path = _existing_flow(old_dir, flow_rel)
                    if flow_path:
                        dest = out_dir / "flows" / flow_path.name
                        if flow_path.name not in flow_copies:
                            shutil.copy2(flow_path, dest)
                            flow_copies[flow_path.name] = flow_path
                        reason = (f"legacy flow copied to flows/{flow_path.name}; "
                                  "add step rules annotations and re-evidence")
                    else:
                        reason = f"legacy flow {flow_rel!r} missing; re-evidence"
                    evidence = "human owner"
                    status = "needs-review"
            else:
                reason = "no legacy mapping entry"
        else:
            if "(manual)" in text:
                evidence = "human owner"
                status = "mapped"
                reason = "legacy manual rule carried as human check"
            else:
                evidence = "human owner"
                status = "needs-review"
                reason = "normative line needs a concrete evidence link"
        norm = " ".join(text.split())
        entry = {"kind": item["kind"], "source_id": item["source_id"],
                 "line": item["line"], "text": text, "status": status,
                 "evidence": evidence, "reason": reason, "target": None}
        if norm and norm in seen_text:
            entry["status"] = "merged"
            entry["target"] = seen_text[norm]
            entry["reason"] = "duplicate source text merged into existing candidate"
            entries.append(entry)
            continue
        rid = f"migrated.{_slug(item)}"
        used = {r["id"] for r in rules}
        suffix = 2
        base_rid = rid
        while rid in used:
            rid = f"{base_rid}-{suffix}"
            suffix += 1
        rule = {"id": rid, "text": norm or item["source_id"], "evidence": evidence}
        rules.append(rule)
        if norm:
            seen_text[norm] = rid
        entry["target"] = rid
        entries.append(entry)

    lines = ["# Migrated feature candidates", "",
             f"Generated mechanically from `{old_dir}`. Resolve every "
             "`needs-review` entry in `migration-coverage.json` before relying on this spec.", ""]
    for rule in rules:
        lines.append(f"- [{rule['id']}] {rule['text']}")
        lines.append(f"  check: {rule['evidence']}")
        lines.append("")
    (out_dir / "features" / "migrated.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8")
    (out_dir / "core.md").write_text(
        "# Core\n\n"
        f"Migrated candidate spec from `{old_dir}`. Review the framework, goal, "
        "users, non-goals, and shared data before using this spec.\n",
        encoding="utf-8")
    (out_dir / "decisions.md").write_text(
        "# Decisions\n\n<Only costly-to-reverse choices belong here; review "
        "the legacy decisions log manually.>\n", encoding="utf-8")
    ac_total = sum(1 for e in entries if e["kind"] == "ac")
    norm_total = sum(1 for e in entries if e["kind"] == "rule")
    summary = {
        "ac_total": ac_total,
        "normative_total": norm_total,
        "total": len(entries),
        "mapped": sum(1 for e in entries if e["status"] == "mapped"),
        "merged": sum(1 for e in entries if e["status"] == "merged"),
        "needs_review": sum(1 for e in entries if e["status"] == "needs-review"),
        "rules": len(rules),
        "legacy_decisions_total": legacy_decisions,
        "legacy_decisions_migrated": 0,
    }
    coverage = {"tool": "tam-migration/1", "source": str(old_dir),
                "summary": summary, "entries": entries,
                "legacy_decisions": {"total": legacy_decisions, "migrated": 0,
                                     "status": "manual-review"},
                "flows_copied": sorted(flow_copies)}
    (out_dir / "migration-coverage.json").write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"out": str(out_dir), "summary": summary,
            "rules": len(rules), "entries": entries}
