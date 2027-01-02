"""`tam status` summary over the spec, evidence, and metrics."""
import json
from pathlib import Path

from . import metrics, spec
from .config import ConfigError, load_config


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
        return [f"tam status: {exc}"]
    errors = []
    state, live_errors = spec.parse_live(root)
    errors.extend(live_errors)
    deltas = spec.parse_all_deltas(root, errors)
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
    if evidence is None:
        lines.append("open blockers: none (no verify evidence)")
        lines.append("pending human checks: none")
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
    if errors:
        lines.append(f"spec errors: {len(errors)}")
    return lines
