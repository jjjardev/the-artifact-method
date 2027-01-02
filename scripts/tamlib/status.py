"""`tam status` summary over the spec, evidence, and metrics."""
import json
import subprocess
from pathlib import Path

from . import metrics, spec
from .check import validate_project
from .config import ConfigError, load_config


def _git_state(root):
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                              capture_output=True, text=True, check=False)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=root,
                                capture_output=True, text=True, check=False)
    except OSError:
        return None, None
    if head.returncode != 0 or status.returncode != 0:
        return None, None
    return head.stdout.strip() or None, status.stdout.strip() == ""


def _read_evidence(root):
    path = Path(root) / ".tam" / "evidence.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def status_lines(root):
    root = Path(root)
    try:
        config = load_config(root)
    except ConfigError as exc:
        return [f"tam status: {exc}"], 1
    errors = []
    state, live_errors = spec.parse_live(root)
    errors.extend(live_errors)
    deltas = spec.parse_all_deltas(root, errors)
    result = validate_project(root, config)
    check_errors = list(result.get("errors") or [])
    events = metrics.read_events(root, config)
    lines = []
    open_ids = sorted(deltas)
    if open_ids:
        lines.append("current change: " + ", ".join(
            f"{cid} ({deltas[cid].tier}, open)" for cid in open_ids))
    else:
        lines.append("current change: none")
    latest_change, latest_tier = metrics.latest_change(events)
    if latest_change and latest_change not in open_ids:
        lines.append(f"last change: {latest_change} ({latest_tier})")
    evidence = _read_evidence(root)
    evidence_state = None
    if evidence is not None:
        if evidence.get("mode") != "full":
            evidence_state = "partial"
        elif evidence.get("state_hash") != spec.project_state_hash(root):
            evidence_state = "stale"
        else:
            current_change = open_ids[0] if len(open_ids) == 1 else (
                latest_change if not open_ids else None)
            if evidence.get("change") != current_change:
                evidence_state = "stale"
            else:
                head, clean = _git_state(root)
                if head is not None and (
                        evidence.get("commit") != head
                        or evidence.get("clean_tree") is not True or clean is not True):
                    evidence_state = "stale"
    if check_errors:
        lines.append(f"open blockers: {len(check_errors)}")
        for item in check_errors:
            lines.append(f"  - check: {item}")
    elif evidence is None:
        lines.append("open blockers: unknown (no verify evidence)")
    elif evidence_state == "partial":
        mode = evidence.get("mode")
        lines.append(f"open blockers: unknown (verify evidence is partial: {mode})")
    elif evidence_state == "stale":
        lines.append("open blockers: unknown (verify evidence is stale)")
    else:
        blockers = evidence.get("blockers")
        if not isinstance(blockers, list):
            blockers = []
        if blockers:
            lines.append(f"open blockers: {len(blockers)}")
            for item in blockers:
                lines.append(f"  - {item}")
        else:
            lines.append("open blockers: none")
    if evidence is None or evidence_state:
        lines.append("pending human checks: unknown")
    else:
        pending = [r.get("id") for r in evidence.get("rules", [])
                   if isinstance(r, dict) and r.get("status") == "pending"]
        lines.append("pending human checks: "
                     + ("none" if not pending else ", ".join(str(p) for p in pending)))
    pending_learn = metrics.pending_learn(events)
    if pending_learn:
        change, tier = pending_learn[-1]
        lines.append(f"pending Learn decision: {change} ({tier}) "
                     "[continue | change | stop]")
    else:
        lines.append("pending Learn decision: none")
    summary = metrics.summarize(events)

    def _value(key):
        value = summary.get(key)
        return "not metered" if value is None else str(value)

    lines.append(
        f"metrics: events={summary['events']} tokens={_value('tokens')} "
        f"human_minutes={_value('human_minutes')} "
        f"review_rounds={_value('review_rounds')} "
        f"blockers={_value('blockers')}")
    if errors and not check_errors:
        lines.append(f"spec errors: {len(errors)}")
    return lines, (1 if errors or check_errors else 0)
