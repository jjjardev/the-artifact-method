"""Build the minimal context view for a feature or open change."""
import re
from pathlib import Path

from . import spec


class ContextError(ValueError):
    """Unknown context target or unreadable project spec."""


def _render_decisions(decisions, features):
    relevant = set(features) | {"core"}
    selected = [d for d in decisions
                if not d.features or set(d.features) & relevant]
    lines = []
    for d in selected:
        lines.append(f"- [{d.id}] {d.text}")
        if d.features:
            lines.append(f"  features: {', '.join(d.features)}")
    return "\n".join(lines)


def _body(text):
    lines = text.rstrip().splitlines()
    if lines and lines[0].startswith("# "):
        return "\n".join(lines[1:]).lstrip("\n")
    return "\n".join(lines)


def build_context(root, target):
    root = Path(root)
    if not isinstance(target, str) or not re.match(r"^[a-z0-9][a-z0-9._-]*$", target):
        raise ContextError(f"invalid context target {target!r}")
    errors = []
    state, live_errors = spec.parse_live(root)
    errors.extend(live_errors)
    deltas = spec.parse_all_deltas(root, errors)
    if errors:
        raise ContextError("; ".join(errors))

    change_path = root / "spec" / "changes" / f"{target}.md"
    if target in deltas or change_path.is_file():
        if target not in deltas:
            raise ContextError(f"cannot parse change {target!r}")
        delta = deltas[target]
        raw_touched = set()
        for rule in delta.added + delta.modified:
            raw_touched.add(rule.feature)
        for item in delta.removed:
            raw_touched.add(item["id"].split(".", 1)[0])
        rendered = sorted(f for f in raw_touched
                          if f != "core" and f in state.feature_texts)
        blocks = [f"# Context: change {target}", "## Core", _body(state.core_text)]
        for name in rendered:
            blocks.append(f"## Feature: {name}")
            blocks.append(_body(state.feature_texts[name]))
        blocks.append(f"## Change: {target}")
        blocks.append(_body(delta.raw_text))
        decisions = _render_decisions(state.decisions, raw_touched or {"core"})
        if decisions:
            blocks.append("## Decisions")
            blocks.append(decisions)
        return "\n\n".join(blocks) + "\n"

    if target not in state.features:
        raise ContextError(f"unknown feature or change {target!r}")
    blocks = [f"# Context: feature {target}", "## Core", _body(state.core_text)]
    if target != "core":
        blocks.append(f"## Feature: {target}")
        blocks.append(_body(state.feature_texts[target]))
    for cid in sorted(deltas):
        delta = deltas[cid]
        ids = ([r.id for r in delta.added] + [r.id for r in delta.modified]
               + [item["id"] for item in delta.removed])
        if any(i.split(".", 1)[0] == target for i in ids):
            blocks.append(f"## Change: {cid}")
            blocks.append(_body(delta.raw_text))
    decisions = _render_decisions(state.decisions, {target})
    if decisions:
        blocks.append("## Decisions")
        blocks.append(decisions)
    return "\n\n".join(blocks) + "\n"
