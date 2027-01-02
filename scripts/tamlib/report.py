"""Single optional generated report (`tam report`)."""
import json
import re
from pathlib import Path

from . import metrics, spec
from .check import validate_project
from .config import ConfigError, load_config

SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"authorization:\s*bearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE),
    re.compile(
        r"\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?"
        r"[A-Za-z0-9._~+/=-]{6,}", re.IGNORECASE),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)
REGULAR_FIELDS = ("human_minutes", "tokens", "review_rounds", "blockers")


def _redact(text):
    for pattern in SECRET_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text


def build_report(root):
    root = Path(root)
    try:
        config = load_config(root)
    except ConfigError as exc:
        return None, [str(exc)]
    result = validate_project(root, config)
    lines = ["# TAM run report", ""]
    lines.append(f"- Spec rules: {result['summary'].get('rules', 0)}")
    lines.append(f"- Features: {result['summary'].get('features', 0)}")
    lines.append(f"- Decisions: {result['summary'].get('decisions', 0)}")
    lines.append(f"- Open changes: {result['summary'].get('open_changes', 0)}")
    lines.append(f"- Check status: {'ok' if result['ok'] else 'FAIL'}")
    for err in result["errors"]:
        lines.append(f"  - {err}")
    ev_path = root / ".tam" / "evidence.json"
    lines += ["", "## Evidence", ""]
    if ev_path.is_file():
        try:
            ev = json.loads(ev_path.read_text(encoding="utf-8"))
            lines.append(f"- Mode: {ev.get('mode')} (release: {ev.get('release')})")
            lines.append(f"- Change: {ev.get('change')} (tier {ev.get('tier')})")
            lines.append(f"- Commit: {ev.get('commit')}")
            lines.append(f"- Spec hash: {ev.get('spec_hash')}")
            summary = ev.get("summary") or {}
            lines.append(
                f"- Rules: {summary.get('pass', 0)} pass, {summary.get('fail', 0)} fail, "
                f"{summary.get('pending', 0)} pending, {summary.get('waived', 0)} waived")
            blockers = ev.get("blockers") or []
            lines.append("- Blockers: " + ("none" if not blockers else "; ".join(map(str, blockers))))
            approvals = ev.get("approvals") or {}
            lines.append("- Approvals: rules=" + (",".join(approvals.get("rules") or []) or "none")
                         + "; gates=" + (",".join(approvals.get("gates") or []) or "none"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            lines.append(f"- Evidence unreadable: {exc}")
    else:
        lines.append("- No verify evidence yet.")
    events = metrics.read_events(root, config)
    summary = metrics.summarize(events)
    lines += ["", "## Metrics", ""]
    for key in REGULAR_FIELDS:
        value = summary.get(key)
        lines.append(f"- {key}: {'not metered' if value is None else value}")
    lines.append(f"- events: {summary.get('events', 0)}")
    pending = metrics.pending_learn(events)
    lines += ["", "## Learn", ""]
    if pending:
        change, tier = pending[-1]
        lines.append(f"- Pending Learn decision: {change} ({tier})")
    else:
        lines.append("- Pending Learn decision: none")
    learned = [e for e in events if e.get("stage") == "learn"]
    if learned:
        last = learned[-1]
        lines.append(f"- Last decision: {last.get('decision')} — {last.get('outcome')}")
    else:
        lines.append("- No Learn decision recorded yet.")
    lines += ["", "## Open loops", ""]
    deltas = spec.parse_all_deltas(root, [])
    if deltas:
        lines.append("- Open deltas: " + ", ".join(sorted(deltas)))
    if result["errors"]:
        lines.append("- Spec check errors must be resolved.")
    lines.append("- Unknown values stay `not metered`; untested targets stay open loops.")
    return _redact("\n".join(lines) + "\n"), []
