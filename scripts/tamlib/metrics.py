"""Stage-transition metrics log and summary helpers (stdlib only)."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

STAGES = ("frame", "prove", "build", "verify", "ship", "learn")
INT_FIELDS = ("tokens", "human_minutes", "review_rounds", "blockers")


class MetricsError(ValueError):
    """Invalid metrics input."""


def metrics_path(root, config):
    return Path(root) / config["metrics"]["file"]


def timestamp():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def append_event(root, config, change, tier, stage, **extra):
    if not change or not isinstance(change, str):
        raise MetricsError("metrics event needs a change id")
    if tier not in ("quick", "normal", "careful"):
        raise MetricsError(f"invalid metrics tier {tier!r}")
    if stage not in STAGES:
        raise MetricsError(f"invalid metrics stage {stage!r}")
    event = {"change": change, "tier": tier, "stage": stage,
             "timestamp": timestamp()}
    for key, value in extra.items():
        if value is None:
            continue
        if key in INT_FIELDS:
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise MetricsError(f"{key} must be a non-negative integer")
        if key in ("decision", "outcome") and not isinstance(value, str):
            raise MetricsError(f"{key} must be a string")
        event[key] = value
    path = metrics_path(root, config)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        os.chmod(path, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    except OSError as exc:
        raise MetricsError(f"cannot append metrics log: {exc}") from None
    return event


def read_events(root, config):
    path = metrics_path(root, config)
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    events = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("change") and obj.get("stage"):
            events.append(obj)
    return events


def record_transition(root, config, change, tier, stage, **extra):
    events = read_events(root, config)
    for event in events:
        if event.get("change") == change and event.get("stage") == stage:
            return dict(event, recorded=False)
    event = append_event(root, config, change, tier, stage, **extra)
    return dict(event, recorded=True)


def summarize(events):
    summary = {
        "events": len(events),
        "changes": sorted({e.get("change") for e in events if e.get("change")}),
        "tier": None,
        "last_stage": events[-1].get("stage") if events else None,
        "last_change": events[-1].get("change") if events else None,
    }
    for key in INT_FIELDS:
        values = [e[key] for e in events if key in e and isinstance(e[key], int)
                  and not isinstance(e[key], bool)]
        summary[key] = sum(values) if values else None
        summary[f"{key}_entries"] = len(values)
    return summary


def latest_change(events):
    for event in reversed(events):
        if event.get("change") and event["change"] != "project":
            return event.get("change"), event.get("tier")
    return None, None


def pending_learn(events):
    shipped = {}
    learned = {}
    for idx, event in enumerate(events):
        change = event.get("change")
        if not change:
            continue
        if event.get("stage") == "ship":
            shipped[change] = (idx, event.get("tier"))
        elif event.get("stage") == "learn":
            learned[change] = idx
    pending = []
    for change, (idx, tier) in shipped.items():
        if learned.get(change, -1) < idx:
            pending.append((change, tier))
    return pending
