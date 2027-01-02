"""Run evidence checks and write .tam/evidence.json for `tam verify`."""
import json
import os
import shlex
import tempfile
import subprocess
import time
from pathlib import Path

from . import approvals, flows, metrics, spec, testrun
from .check import validate_project
from .config import ConfigError, load_config

TEXT_EXTENSIONS = {
    ".py", ".md", ".txt", ".toml", ".json", ".jsonl", ".yaml", ".yml",
    ".ini", ".cfg", ".sh", ".js", ".jsx", ".ts", ".tsx", ".css", ".scss",
    ".html", ".htm", ".dart", ".java", ".kt", ".kts", ".swift", ".c", ".h",
    ".cc", ".cpp", ".hpp", ".go", ".rs", ".rb", ".php", ".sql", ".xml",
    ".gradle", ".properties",
}
SKIP_DIRS = {".git", ".tam", ".webtap", ".uitap", "__pycache__",
             ".ruff_cache", ".venv", "node_modules", "dist", "build",
             "target", ".dart_tool"}
TIER_RANK = {"quick": 0, "normal": 1, "careful": 2}


def _git_state(root):
    try:
        commit_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
            text=True, check=False)
        status_proc = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root, capture_output=True,
            text=True, check=False)
    except OSError:
        return None, None
    if commit_proc.returncode != 0 or status_proc.returncode != 0:
        return None, None
    return commit_proc.stdout.strip() or None, status_proc.stdout.strip() == ""


def _determine_change(root, deltas, events):
    if deltas:
        ids = sorted(deltas)
        latest = ids[0]
        tier = deltas[latest].tier
        fingerprint = spec.change_fingerprint(root, latest, deltas[latest].raw_text)
        return latest, tier, ids, fingerprint
    change, _hist_tier = metrics.latest_change(events)
    if change:
        return change, "normal", [], spec.change_fingerprint(root, change)
    return None, "normal", [], spec.change_fingerprint(root, "project")


def _effective_rules(state, deltas):
    rules = {r.id: r for r in state.rules}
    for delta in sorted(deltas.values(), key=lambda d: d.id):
        for rule in delta.modified:
            if rule.id in rules:
                rules[rule.id] = rule
        for item in delta.removed:
            rules.pop(item["id"], None)
        for rule in delta.added:
            rules[rule.id] = rule
    return list(rules.values())


def _select_rules(effective, deltas, mode):
    if mode == "full":
        return effective
    touched = set()
    for delta in deltas.values():
        touched.update(r.id for r in delta.added)
        touched.update(r.id for r in delta.modified)
    return [r for r in effective if r.feature == "core" or r.id in touched]


def _structure_gate(root, config, tier):
    structure = {"checked": False, "enabled": False, "files_over_limit": [],
                 "lint_command": None, "lint_exit": None}
    if tier == "quick":
        return structure, []
    structure["checked"] = True
    structure["enabled"] = True
    issues = []
    max_lines = config["structure"]["max_lines"]
    over = []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs
                         if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            path = Path(base) / name
            if path.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            count = len(text.splitlines())
            if count > max_lines:
                rel = path.relative_to(root).as_posix()
                over.append({"file": rel, "lines": count})
    structure["files_over_limit"] = over
    for item in over:
        issues.append(f"structure: {item['file']} has {item['lines']} lines "
                      f"(max {max_lines})")
    lint_cmd = config["commands"]["lint"].strip()
    if lint_cmd:
        structure["lint_command"] = lint_cmd
        try:
            argv = shlex.split(lint_cmd)
        except ValueError as exc:
            structure["lint_exit"] = 127
            issues.append(f"structure: invalid lint command: {exc}")
        else:
            try:
                proc = subprocess.run(argv, cwd=root, capture_output=True,
                                      text=True, timeout=300, check=False)
                structure["lint_exit"] = proc.returncode
                if proc.returncode != 0:
                    issues.append(f"structure: lint command failed (exit {proc.returncode})")
            except subprocess.TimeoutExpired:
                structure["lint_exit"] = 124
                issues.append("structure: lint command timed out")
            except OSError as exc:
                structure["lint_exit"] = 127
                issues.append(f"structure: cannot run lint command: {exc}")
    return structure, issues


def _normalize_evidence_path(root, value):
    if not value:
        return value
    try:
        p = Path(value)
        if p.is_absolute():
            return p.resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        pass
    return value


def run_verify(root, mode="full", release=False, tokens=None, human_minutes=None,
               review_rounds=None):
    root = Path(root)
    started = time.monotonic()
    try:
        config = load_config(root)
    except ConfigError as exc:
        return {"exit": 1, "lines": [f"tam verify: FAIL ({exc})"], "evidence": None}
    check_res = validate_project(root, config)
    if not check_res["ok"]:
        lines = ["tam verify: FAIL (tam check errors)"]
        lines.extend(f"  - {e}" for e in check_res["errors"])
        return {"exit": 1, "lines": lines, "evidence": None}
    state = check_res["state"]
    deltas = check_res["deltas"]
    if release and mode != "full":
        return {"exit": 2, "lines": ["ERROR: --release requires --full"],
                "evidence": None}
    commit, clean = _git_state(root)
    if release and clean is not True:
        return {"exit": 1, "lines": [
            "tam verify: FAIL (--release requires a clean git tree)"],
            "evidence": None}
    events = metrics.read_events(root, config)
    change, tier, open_changes, change_fp = _determine_change(root, deltas, events)
    effective = _effective_rules(state, deltas)
    selected = _select_rules(effective, deltas, mode)

    try:
        approval_data = approvals.load_approvals(root)
        approval_error = None
    except approvals.ApprovalError as exc:
        approval_data = {"rules": {}, "gates": {}}
        approval_error = str(exc)

    structure, structure_issues = _structure_gate(root, config, tier)
    results = []
    test_cache = {}
    flow_cache = {}
    flow_runner = flows.FlowRunner(root, config, use_cache=not release)
    flow_file_cache = {}
    try:
        for rule in selected:
            if rule.check_kind == "test":
                key = rule.check_arg
                if key not in test_cache:
                    test_cache[key] = testrun.run_test_node(root, config, key)
                res = dict(test_cache[key])
                results.append({
                    "id": rule.id, "kind": "test", "check": rule.check_raw,
                    "status": res["status"], "command": res.get("command"),
                    "duration_s": res.get("duration_s", 0.0),
                    "cached": False, "error": res.get("error"),
                    "evidence": None,
                })
            elif rule.check_kind == "flow":
                flow_rel = rule.check_arg
                if flow_rel not in flow_file_cache:
                    steps, err = spec.load_flow_steps(root, flow_rel)
                    flow_file_cache[flow_rel] = (steps, err)
                steps, load_err = flow_file_cache[flow_rel]
                if steps is None:
                    results.append({
                        "id": rule.id, "kind": "flow", "check": rule.check_raw,
                        "status": "fail", "command": None, "duration_s": 0.0,
                        "cached": False, "error": load_err,
                        "evidence": None, "flow": flow_rel,
                    })
                    continue
                if flow_rel not in flow_cache:
                    flow_cache[flow_rel] = flow_runner.run_flow(flow_rel, steps)
                flow_res = flow_cache[flow_rel]
                status, err = flows.rule_flow_status(flow_res, steps, rule.id)
                results.append({
                    "id": rule.id, "kind": "flow", "check": rule.check_raw,
                    "status": status, "command": flow_res.get("command"),
                    "duration_s": flow_res.get("duration_s", 0.0),
                    "cached": bool(flow_res.get("cached")),
                    "error": err, "evidence": _normalize_evidence_path(
                        root, flow_res.get("evidence")),
                    "flow": flow_rel,
                })
            elif rule.check_kind == "human":
                approved = approvals.rule_approved(approval_data, rule)
                results.append({
                    "id": rule.id, "kind": "human", "check": rule.check_raw,
                    "status": "pass" if approved else "pending",
                    "command": None, "duration_s": 0.0, "cached": False,
                    "error": None if approved else "pending owner approval",
                    "evidence": f"human {rule.check_arg}",
                })
            elif rule.check_kind == "waived":
                results.append({
                    "id": rule.id, "kind": "waived", "check": rule.check_raw,
                    "status": "waived", "command": None, "duration_s": 0.0,
                    "cached": False, "error": None,
                    "evidence": rule.check_raw,
                })
    finally:
        flow_runner.close()

    blockers = []
    for res in results:
        if res["status"] == "fail":
            blockers.append(f"rule {res['id']}: fail"
                            + (f" ({res['error']})" if res.get("error") else ""))
    blockers.extend(structure_issues)
    commit_after = commit
    clean_after = clean
    if release:
        commit_after, clean_after = _git_state(root)
        if clean_after is not True or commit_after != commit:
            blockers.append("release: working tree changed during verify")
        for res in results:
            if res["status"] == "pending":
                blockers.append(f"rule {res['id']}: pending human check")
        if approval_error:
            blockers.append(f"approvals: {approval_error}")
        else:
            required = [g for g in approvals.GATES
                        if g != "security-review"]
            if config["risk"]["flags"]:
                required.append("security-review")
            for gate in required:
                if not approvals.gate_approved(approval_data, gate, change_fp):
                    blockers.append(f"approval:{gate} missing or stale")
    summary = {
        "rules": len(results),
        "pass": sum(1 for r in results if r["status"] == "pass"),
        "fail": sum(1 for r in results if r["status"] == "fail"),
        "pending": sum(1 for r in results if r["status"] == "pending"),
        "waived": sum(1 for r in results if r["status"] == "waived"),
        "blockers": len(blockers),
    }
    duration = round(time.monotonic() - started, 3)
    evidence = {
        "tool": "tam-evidence/1",
        "change": change,
        "changes": open_changes,
        "tier": tier,
        "mode": mode,
        "release": release,
        "commit": commit_after,
        "clean_tree": clean_after,
        "spec_hash": spec.compute_live_hash(root),
        "state_hash": spec.project_state_hash(root),
        "change_fingerprint": change_fp,
        "timestamp": metrics.timestamp(),
        "duration_s": duration,
        "cache": {"disabled": bool(release), "used": any(r.get("cached") for r in results)},
        "summary": summary,
        "blockers": blockers,
        "rules": results,
        "structure": structure,
        "approvals": {
            "rules": sorted(approval_data.get("rules", {})),
            "gates": sorted(approval_data.get("gates", {})),
        },
    }
    try:
        target = root / ".tam" / "evidence.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tam-", dir=str(target.parent))
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, target)
    except OSError as exc:
        return {"exit": 1, "lines": [f"tam verify: FAIL (cannot write evidence: {exc})"],
                "evidence": evidence}
    ok = not blockers and (not release or summary["pending"] == 0)
    if ok:
        metrics_change = change or "project"
        try:
            metrics.record_transition(
                root, config, metrics_change, tier, "verify",
                tokens=tokens, human_minutes=human_minutes,
                review_rounds=review_rounds, blockers=len(blockers))
        except metrics.MetricsError as exc:
            return {"exit": 1, "lines": [f"tam verify: FAIL (cannot record metrics: {exc})"],
                    "evidence": evidence}
    verdict = "PASS" if ok else "FAIL"
    lines = [
        f"tam verify: {verdict} ({summary['rules']} rules: {summary['pass']} pass, "
        f"{summary['fail']} fail, {summary['pending']} pending, "
        f"{summary['waived']} waived; mode={mode}"
        + (", release" if release else "") + ")"
    ]
    for block in blockers:
        lines.append(f"  blocker: {block}")
    return {"exit": 0 if ok else 1, "lines": lines, "evidence": evidence}
