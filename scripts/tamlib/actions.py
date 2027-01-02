"""Scaffolding, approvals, and Learning-loop actions for the tam CLI."""
from pathlib import Path

from . import approvals, metrics, spec
from .config import ConfigError, load_config

DECISIONS = ("continue", "change", "stop")


class ActionError(ValueError):
    """Action refused due to invalid state or input."""


def propose_tier(config):
    return "careful" if config["risk"]["flags"] else "normal"


def _current_change(root, config, events=None):
    errors = []
    state, live_errors = spec.parse_live(root)
    errors.extend(live_errors)
    deltas = spec.parse_all_deltas(root, errors)
    if deltas:
        latest = max(sorted(deltas), key=lambda cid: (
            deltas[cid].path.stat().st_mtime_ns, cid))
        return latest, deltas[latest].tier, state, deltas, errors
    events = metrics.read_events(root, config) if events is None else events
    change, tier = metrics.latest_change(events)
    return change, tier or "normal", state, deltas, errors


def start_change(root, change_id, tier=None, owner=None, downgrade_reason=None):
    root = Path(root)
    if not spec.CHANGE_ID_RE.match(change_id or ""):
        raise ActionError(f"invalid change id {change_id!r}")
    config = _load_config_action(root)
    proposed = propose_tier(config)
    chosen = tier or proposed
    if chosen not in spec.TIERS:
        raise ActionError(f"tier must be quick, normal, or careful (got {chosen!r})")
    if config["risk"]["flags"] and chosen != "careful" and not downgrade_reason:
        raise ActionError("risk flags require careful tier; pass --downgrade-reason "
                          "to record an owner override")
    target = root / "spec" / "changes" / f"{change_id}.md"
    if target.exists():
        raise ActionError(f"change {change_id!r} already exists")
    header = [f"# Change: {change_id}", f"change: {change_id}",
              f"tier: {chosen}", f"owner: {owner or 'owner'}"]
    if chosen in ("normal", "careful"):
        header.extend(["user:", "outcome:", "stop:", "riskiest_unknown:", "test_author:"])
    if downgrade_reason:
        header.append(f"downgrade_reason: {downgrade_reason}")
    header.append(f"base: {spec.compute_live_hash(root)}")
    body = "\n".join(header)
    for name, content in (
            ("Why", ""), ("Tier", f"Proposed: {proposed}; selected: {chosen}."),
            ("Risk", ""), ("ADDED", ""), ("MODIFIED", ""), ("REMOVED", ""),
            ("Out of scope", "")):
        body += f"\n\n## {name}\n{content}"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body + "\n", encoding="utf-8")
    except OSError as exc:
        raise ActionError(f"cannot write {target}: {exc}") from None
    try:
        metrics.append_event(root, config, change_id, chosen, "frame")
    except metrics.MetricsError as exc:
        raise ActionError(str(exc)) from None
    return {"change": change_id, "tier": chosen, "proposed": proposed,
            "path": str(target.relative_to(root))}


def _load_config_action(root):
    try:
        return load_config(root)
    except ConfigError as exc:
        raise ActionError(str(exc)) from None


def approve_items(root, rule_ids=(), gates=()):
    root = Path(root)
    if not rule_ids and not gates:
        raise ActionError("pass at least one rule id or --scope/--acceptance/--release")
    state, errors = spec.parse_live(root)
    if errors:
        raise ActionError("; ".join(errors))
    deltas = spec.parse_all_deltas(root, [])
    effective = {r.id: r for r in state.rules}
    for delta in deltas.values():
        for rule in delta.modified:
            effective[rule.id] = rule
        for item in delta.removed:
            effective.pop(item["id"], None)
        for rule in delta.added:
            effective[rule.id] = rule
    for rid in rule_ids:
        rule = effective.get(rid)
        if rule is None:
            raise ActionError(f"unknown rule id {rid!r}")
        if rule.check_kind != "human":
            raise ActionError(f"rule {rid!r} is not a human check (it is {rule.check_kind})")
    try:
        data = approvals.approve(root, rule_ids, gates)
    except approvals.ApprovalError as exc:
        raise ActionError(str(exc)) from None
    return {"rules": list(rule_ids), "gates": list(gates),
            "rules_total": len(data["rules"]), "gates_set": sorted(data["gates"])}


def record_learn(root, decision, outcome):
    root = Path(root)
    if decision not in DECISIONS:
        raise ActionError(f"decision must be one of {', '.join(DECISIONS)}")
    if not isinstance(outcome, str) or not outcome.strip():
        raise ActionError("--outcome must be a non-empty string")
    config = _load_config_action(root)
    events = metrics.read_events(root, config)
    change, tier, _state, _deltas, _errors = _current_change(root, config, events)
    change = change or "project"
    try:
        event = metrics.append_event(root, config, change, tier, "learn",
                                     decision=decision, outcome=outcome.strip())
    except metrics.MetricsError as exc:
        raise ActionError(str(exc)) from None
    return {"change": change, "tier": tier, "event": event}
