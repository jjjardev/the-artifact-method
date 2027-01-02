"""Validation engine behind `tam check` (structure, links, budgets, deltas)."""
from pathlib import Path

from . import spec
from .config import ConfigError, load_config


def _words(text):
    return len(text.split())


def _validate_test_link(root, rule, errors, where):
    path_part = rule.check_arg.partition("::")[0]
    if not spec.is_safe_rel(path_part):
        return
    if not (root / path_part).is_file():
        errors.append(f"{where}: test path not found: {path_part}")


def _validate_rule_links(root, rule, where, errors, flow_steps):
    if rule.check_kind == "test":
        _validate_test_link(root, rule, errors, where)
    elif rule.check_kind == "flow":
        if not spec.is_safe_rel(rule.check_arg):
            return
        if rule.check_arg not in flow_steps:
            errors.append(f"{where}: flow file not found: {rule.check_arg}")
            return
        steps, err = flow_steps[rule.check_arg]
        if steps is None:
            if err:
                errors.append(f"{where}: {err}")
            return
        named = False
        for step in steps:
            if rule.id in (step.get("rules") or []):
                named = True
                break
        if not named:
            errors.append(f"{where}: flow {rule.check_arg} has no step naming rule {rule.id}")


def _check_live_budgets(root, state, config, flow_count, errors):
    budgets = config["budgets"]
    core_words = _words(state.core_text)
    if core_words > budgets["core_words"]:
        errors.append(f"spec/core.md: {core_words} words exceeds core_words budget "
                      f"{budgets['core_words']}")
    for name, text in sorted(state.feature_texts.items()):
        count = _words(text)
        if count > budgets["feature_words"]:
            errors.append(f"spec/features/{name}.md: {count} words exceeds feature_words "
                          f"budget {budgets['feature_words']}")
    for rule in state.rules:
        if rule.word_count > budgets["rule_words"]:
            errors.append(f"{rule.source}:{rule.line}: rule {rule.id} has {rule.word_count} "
                          f"words (budget {budgets['rule_words']})")
    if len(state.decisions) > budgets["decisions"]:
        errors.append(f"spec/decisions.md: {len(state.decisions)} active decisions exceeds "
                      f"budget {budgets['decisions']}")
    humans = sum(1 for r in state.rules if r.check_kind == "human")
    if humans > budgets["human_checks"]:
        errors.append(f"spec: {humans} human checks exceeds budget {budgets['human_checks']}")
    if flow_count > budgets["flows"]:
        errors.append(f"spec/flows: {flow_count} flows exceeds budget {budgets['flows']}")


def _effective_rules(state, delta):
    rules = dict(state.rules_by_id)
    for rule in delta.modified:
        rules[rule.id] = rule
    for item in delta.removed:
        rules.pop(item["id"], None)
    for rule in delta.added:
        rules[rule.id] = rule
    return rules


def _check_delta(root, state, config, delta, errors, warnings, flow_count, flow_steps):
    rel = f"spec/changes/{delta.id}.md"
    for r in delta.added:
        where = f"{rel}#ADDED:{r.line}"
        _validate_rule_links(root, r, where, errors, flow_steps)
    for r in delta.modified:
        where = f"{rel}#MODIFIED:{r.line}"
        _validate_rule_links(root, r, where, errors, flow_steps)

    if delta.tier == "normal" and delta.word_count > spec.DELTA_MAX_WORDS_NORMAL:
        errors.append(f"{rel}: delta has {delta.word_count} words; normal tier max is "
                      f"{spec.DELTA_MAX_WORDS_NORMAL}")
    if config["risk"]["flags"] and delta.tier != "careful" \
            and not delta.meta.get("downgrade_reason"):
        errors.append(f"{rel}: risk flags {', '.join(config['risk']['flags'])} require careful "
                      "tier unless downgrade_reason is recorded")
    if delta.meta.get("base"):
        if delta.meta["base"] != spec.compute_live_hash(root):
            errors.append(f"{rel}: stale delta: base hash does not match the live spec")

    ids_ok = True
    used_ids = ([r.id for r in delta.added] + [r.id for r in delta.modified]
                + [item["id"] for item in delta.removed])
    for rid in used_ids:
        if used_ids.count(rid) > 1:
            errors.append(f"{rel}: rule id {rid!r} appears more than once in the delta")
            ids_ok = False
            break
    for rid in [r.id for r in delta.added]:
        if rid in state.rules_by_id:
            errors.append(f"{rel}: ADDED rule {rid!r} already exists in the live spec")
            ids_ok = False
        if rid in state.retired_ids:
            errors.append(f"{rel}: ADDED rule {rid!r} reuses a retired rule id")
            ids_ok = False
    for r in delta.modified:
        if r.id not in state.rules_by_id:
            errors.append(f"{rel}: unknown modified rule id {r.id!r} (stale or unknown)")
            ids_ok = False
    for item in delta.removed:
        if item["id"] not in state.rules_by_id:
            errors.append(f"{rel}: unknown removed rule id {item['id']!r} (stale or unknown)")
            ids_ok = False

    if delta.tier != "quick":
        budgets = config["budgets"]
        for r in delta.added + delta.modified:
            if r.word_count > budgets["rule_words"]:
                errors.append(f"{rel}: rule {r.id} has {r.word_count} words "
                              f"(budget {budgets['rule_words']})")
        effective = _effective_rules(state, delta)
        humans = sum(1 for r in effective.values() if r.check_kind == "human")
        if humans > budgets["human_checks"]:
            errors.append(f"{rel}: projected {humans} human checks exceeds budget "
                          f"{budgets['human_checks']}")
        if flow_count > budgets["flows"]:
            errors.append(f"{rel}: {flow_count} flows exceeds budget {budgets['flows']}")
        if ids_ok:
            try:
                projected = spec.apply_delta_to_texts(state, delta)
            except spec.SpecError:
                projected = None
            if projected is not None:
                core_text = projected.get("spec/core.md", state.core_text)
                if _words(core_text) > budgets["core_words"]:
                    errors.append(f"{rel}: projected spec/core.md has {_words(core_text)} "
                                  f"words exceeding budget {budgets['core_words']}")
                projected_features = {}
                for relpath, text in list(projected.items()):
                    if relpath.startswith("spec/features/") and relpath.endswith(".md"):
                        projected_features[relpath.rsplit("/", 1)[-1][:-3]] = text
                for name, text in sorted(state.feature_texts.items()):
                    if name not in projected_features:
                        projected_features[name] = text
                for name, text in sorted(projected_features.items()):
                    if _words(text) > budgets["feature_words"]:
                        errors.append(f"{rel}: projected spec/features/{name}.md has "
                                      f"{_words(text)} words exceeding budget "
                                      f"{budgets['feature_words']}")


def validate_project(root, config, only_change=None):
    root = Path(root)
    errors = []
    warnings = []
    state, live_errors = spec.parse_live(root)
    errors.extend(live_errors)

    flow_count = 0
    flow_steps = {}
    flows_dir = root / "spec" / "flows"
    flow_paths = sorted(flows_dir.glob("*.json")) if flows_dir.is_dir() else []
    flow_count = len(flow_paths)
    known_ids = set(state.rules_by_id)
    if only_change is None:
        deltas = spec.parse_all_deltas(root, errors)
    else:
        deltas = {}
        if not spec.CHANGE_ID_RE.match(only_change):
            errors.append(f"invalid change id {only_change!r}")
        else:
            delta = spec.parse_delta(root, only_change, errors)
            if delta is not None:
                deltas[only_change] = delta
    for delta in deltas.values():
        for r in delta.added + delta.modified:
            known_ids.add(r.id)

    for path in flow_paths:
        rel = f"spec/flows/{path.name}"
        steps, err = spec.load_flow_steps(root, rel)
        flow_steps[rel] = (steps, err)
        if err:
            errors.append(f"spec/flows/{path.name}: {err}")
            continue
        for i, step in enumerate(steps):
            for rid in step.get("rules") or []:
                if rid not in known_ids:
                    errors.append(f"{rel} step {i}: unknown rule id {rid!r} in rules annotation")
        if steps is not None:
            flow_steps[rel] = (steps, None)

    for rule in state.rules:
        where = f"{rule.source}:{rule.line}"
        _validate_rule_links(root, rule, where, errors, flow_steps)
        m = spec.HISTORY_WORDS_RE.search(rule.text)
        if m:
            warnings.append(f"{where}: rule {rule.id} uses history language {m.group(0)!r}")

    enforce_live = (not deltas) or any(d.tier != "quick" for d in deltas.values())
    if enforce_live:
        _check_live_budgets(root, state, config, flow_count, errors)
    else:
        for rule in state.rules:
            if rule.word_count > config["budgets"]["rule_words"]:
                warnings.append(f"{rule.source}:{rule.line}: quick tier bypasses budget for "
                                f"rule {rule.id} ({rule.word_count} words)")
    for delta in deltas.values():
        _check_delta(root, state, config, delta, errors, warnings, flow_count, flow_steps)

    summary = {
        "rules": len(state.rules),
        "features": len(state.features),
        "decisions": len(state.decisions),
        "flows": flow_count,
        "open_changes": len(deltas),
    }
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "summary": summary, "state": state, "deltas": deltas}


def run_check(root):
    try:
        config = load_config(root)
    except ConfigError as exc:
        return {"ok": False, "errors": [str(exc)], "warnings": [],
                "summary": {}, "state": None, "deltas": {}}
    return validate_project(root, config)
