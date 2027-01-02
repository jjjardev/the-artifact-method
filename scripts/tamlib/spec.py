"""Parser and data model for the TAM vNext spec layout.

Layout: spec/core.md, spec/features/<name>.md, spec/decisions.md,
spec/changes/<id>.md, spec/history/, and spec/flows/<name>.json.

Contract: rules are `- [feature.slug] text` blocks with exactly one indented
`check:` line; evidence links are data and are never executed from prose.
"""
import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

ID_RE = re.compile(r"^([a-z][a-z0-9_-]*)\.([a-z][a-z0-9_-]*)$")
FEATURE_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
CHANGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
DECISION_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
CHECK_KINDS = ("test", "flow", "human", "waived")
DELTA_SECTIONS = ("Why", "Tier", "Risk", "ADDED", "MODIFIED", "REMOVED", "Out of scope")
DELTA_META_KEYS = {
    "change", "tier", "owner", "user", "outcome", "stop", "riskiest_unknown",
    "test_author", "spike", "downgrade_reason", "base",
}
TIERS = ("quick", "normal", "careful")
DELTA_MAX_WORDS_NORMAL = 600
HISTORY_WORDS_RE = re.compile(
    r"\b(previously|no longer|supersedes|as of v\d+(?:\.\d+)*|amendment)\b",
    re.IGNORECASE)
RULE_START_RE = re.compile(r"^- \[([^\]]*)\]\s*(.*)$")
CHECK_LINE_RE = re.compile(r"^\s+check:\s*(.*?)\s*$")
DECISION_START_RE = re.compile(r"^- \[([^\]]*)\]\s*(.*)$")
DECISION_FEATURES_RE = re.compile(r"^\s+(?:features|applies):\s*(.*?)\s*$")
META_RE = re.compile(r"^([a-z_]+):\s*(.*?)\s*$")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")


class SpecError(ValueError):
    """Structural spec or delta error."""


@dataclass
class Rule:
    id: str
    feature: str
    text: str
    check_kind: str
    check_arg: str
    check_raw: str
    line: int
    line_start: int
    line_end: int
    source: str

    @property
    def word_count(self):
        return len(self.text.split())


@dataclass
class Decision:
    id: str
    text: str
    features: list = field(default_factory=list)
    line: int = 0


@dataclass
class Delta:
    id: str
    tier: str
    owner: str
    meta: dict
    path: Path
    raw_text: str
    sections: dict
    added: list = field(default_factory=list)
    modified: list = field(default_factory=list)
    removed: list = field(default_factory=list)
    word_count: int = 0


@dataclass
class State:
    root: Path
    core_text: str
    feature_texts: dict
    decisions_text: str
    rules: list
    rules_by_id: dict
    decisions: list
    features: list
    retired_ids: set = field(default_factory=set)


def active_lines(text):
    """Return (0-based index, 1-based line, line) outside fenced code blocks."""
    out = []
    fence = None
    for idx, line in enumerate(text.splitlines()):
        stripped = line.strip()
        m = re.match(r"(`{3,}|~{3,})", stripped)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is None:
            out.append((idx, idx + 1, line))
    return out


def is_safe_rel(value):
    if not isinstance(value, str) or not value.strip():
        return False
    if value.startswith("/") or "\\" in value or "\x00" in value:
        return False
    parts = value.split("/")
    return all(p not in ("", ".", "..") for p in parts)


def parse_evidence_value(value, where, errors):
    parts = value.strip().split(None, 1)
    if not parts:
        errors.append(f"{where}: check line needs an evidence kind")
        return "missing", ""
    kind = parts[0]
    arg = parts[1].strip() if len(parts) > 1 else ""
    if kind not in CHECK_KINDS:
        errors.append(f"{where}: unknown evidence kind {kind!r} (use test, flow, human, or waived)")
        return kind, arg
    if not arg:
        errors.append(f"{where}: {kind} evidence needs an argument")
    if kind == "test" and arg:
        path_part, sep, node = arg.partition("::")
        if not is_safe_rel(path_part):
            errors.append(f"{where}: test path must be a safe relative path: {path_part!r}")
        if sep and not node.strip():
            errors.append(f"{where}: test node name after :: is empty")
    if kind == "flow" and arg:
        if not is_safe_rel(arg) or not arg.startswith("spec/flows/") or not arg.endswith(".json"):
            errors.append(f"{where}: flow path must be spec/flows/<name>.json: {arg!r}")
    return kind, arg


def parse_rules(active, source, errors, expected_feature=None):
    rules = []
    i = 0
    while i < len(active):
        _idx, lineno, line = active[i]
        m = RULE_START_RE.match(line)
        if not m:
            i += 1
            continue
        raw_id = m.group(1).strip()
        text_parts = [m.group(2).strip()] if m.group(2).strip() else []
        check_vals = []
        last_idx = _idx
        j = i + 1
        while j < len(active):
            idx2, _ln2, l2 = active[j]
            if not l2.strip():
                break
            if not l2[0].isspace():
                break
            last_idx = idx2
            cm = CHECK_LINE_RE.match(l2)
            if cm:
                check_vals.append(cm.group(1).strip())
            else:
                text_parts.append(l2.strip())
            j += 1
        line_end = last_idx + 1
        where = f"{source}:{lineno}"
        if not ID_RE.match(raw_id):
            errors.append(f"{where}: invalid rule id {raw_id!r} (expected <feature>.<slug>)")
            i = j
            continue
        feature = raw_id.split(".", 1)[0]
        if expected_feature is not None and feature != expected_feature:
            errors.append(
                f"{where}: rule id {raw_id!r} must start with {expected_feature + '.'!r} for this file")
        text = " ".join(p for p in text_parts if p).strip()
        if not text:
            errors.append(f"{where}: rule {raw_id} has no rule text")
        if len(check_vals) != 1:
            errors.append(f"{where}: rule {raw_id} needs exactly one check line (found {len(check_vals)})")
            if not check_vals:
                kind, arg, raw_check = "missing", "", ""
            else:
                raw_check = check_vals[0]
                kind, arg = parse_evidence_value(raw_check, where, errors)
        else:
            raw_check = check_vals[0]
            kind, arg = parse_evidence_value(raw_check, where, errors)
        rules.append(Rule(raw_id, feature, text, kind, arg, raw_check,
                          lineno, _idx, line_end, source))
        i = j
    return rules


def parse_decisions(text, errors):
    active = active_lines(text)
    decisions = []
    seen = set()
    i = 0
    source = "spec/decisions.md"
    while i < len(active):
        _idx, lineno, line = active[i]
        m = DECISION_START_RE.match(line)
        if not m:
            i += 1
            continue
        raw_id = m.group(1).strip()
        text_parts = [m.group(2).strip()] if m.group(2).strip() else []
        features = []
        j = i + 1
        while j < len(active):
            _idx2, _ln2, l2 = active[j]
            if not l2.strip() or not l2[0].isspace():
                break
            fm = DECISION_FEATURES_RE.match(l2)
            if fm:
                vals = [v for v in re.split(r"[,\s]+", fm.group(1).strip()) if v]
                for v in vals:
                    if not FEATURE_RE.match(v):
                        errors.append(f"{source}:{_ln2}: invalid feature name {v!r} in decision {raw_id}")
                    elif v not in features:
                        features.append(v)
            elif l2.strip().startswith(("check:", "features:", "applies:")):
                errors.append(f"{source}:{_ln2}: malformed decision metadata line")
            else:
                text_parts.append(l2.strip())
            j += 1
        where = f"{source}:{lineno}"
        if not DECISION_ID_RE.match(raw_id):
            errors.append(f"{where}: invalid decision id {raw_id!r}")
            i = j
            continue
        if raw_id in seen:
            errors.append(f"{where}: duplicate decision id {raw_id!r}")
        seen.add(raw_id)
        body = " ".join(p for p in text_parts if p).strip()
        if not body:
            errors.append(f"{where}: decision {raw_id} has no text")
        decisions.append(Decision(raw_id, body, features, lineno))
        i = j
    return decisions


def scan_retired_ids(root, errors):
    retired = set()
    history = Path(root) / "spec" / "history"
    if not history.is_dir():
        return retired
    for path in sorted(history.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{path.name}: cannot read history file: {exc}")
            continue
        in_removed = False
        for _idx, lineno, line in active_lines(text):
            hm = HEADING_RE.match(line)
            if hm:
                in_removed = hm.group(1).strip() == "REMOVED"
                continue
            if not in_removed:
                continue
            rm = RULE_START_RE.match(line)
            if rm:
                rid = rm.group(1).strip()
                if ID_RE.match(rid):
                    retired.add(rid)
                else:
                    errors.append(f"spec/history/{path.name}:{lineno}: invalid removed rule id {rid!r}")
    return retired


def parse_live(root):
    root = Path(root)
    errors = []
    core_path = root / "spec" / "core.md"
    decisions_path = root / "spec" / "decisions.md"
    core_text = ""
    decisions_text = ""
    if not core_path.is_file():
        errors.append("spec/core.md missing")
    else:
        try:
            core_text = core_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"spec/core.md unreadable: {exc}")
    if not decisions_path.is_file():
        errors.append("spec/decisions.md missing")
    else:
        try:
            decisions_text = decisions_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"spec/decisions.md unreadable: {exc}")

    rules = parse_rules(active_lines(core_text), "spec/core.md", errors, expected_feature="core")
    feature_texts = {}
    features_dir = root / "spec" / "features"
    if features_dir.is_dir():
        for path in sorted(features_dir.glob("*.md")):
            name = path.stem
            if not FEATURE_RE.match(name):
                errors.append(f"spec/features/{path.name}: invalid feature filename")
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"spec/features/{path.name} unreadable: {exc}")
                continue
            feature_texts[name] = text
            rules.extend(parse_rules(active_lines(text), f"spec/features/{path.name}",
                                     errors, expected_feature=name))
    decisions = parse_decisions(decisions_text, errors)
    retired = scan_retired_ids(root, errors)

    rules_by_id = {}
    for rule in rules:
        if rule.id in rules_by_id:
            errors.append(f"{rule.source}:{rule.line}: duplicate rule id {rule.id!r} "
                          f"(also in {rules_by_id[rule.id].source}:{rules_by_id[rule.id].line})")
            continue
        if rule.id in retired:
            errors.append(f"{rule.source}:{rule.line}: rule id {rule.id!r} was retired and cannot be reused")
        rules_by_id[rule.id] = rule
    features = ["core"] + sorted(feature_texts)
    return State(root, core_text, feature_texts, decisions_text, rules, rules_by_id,
                 decisions, features, retired), errors


def parse_delta(root, change_id, errors):
    root = Path(root)
    if not CHANGE_ID_RE.match(change_id):
        errors.append(f"invalid change id {change_id!r}")
        return None
    path = root / "spec" / "changes" / f"{change_id}.md"
    rel = f"spec/changes/{change_id}.md"
    if not path.is_file():
        errors.append(f"{rel} not found")
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{rel} unreadable: {exc}")
        return None
    active = active_lines(text)
    meta = {}
    sections = {}
    current = None
    header_done = False
    last_section_index = -1
    for _idx, lineno, line in active:
        hm = HEADING_RE.match(line)
        if hm:
            header_done = True
            name = hm.group(1).strip()
            if name not in DELTA_SECTIONS:
                errors.append(f"{rel}:{lineno}: unknown delta section {name!r}")
                current = None
                continue
            if name in sections:
                errors.append(f"{rel}:{lineno}: duplicate delta section {name!r}")
            idx = DELTA_SECTIONS.index(name)
            if idx < last_section_index:
                errors.append(f"{rel}:{lineno}: delta section {name!r} is out of order")
            last_section_index = max(last_section_index, idx)
            sections[name] = []
            current = name
            continue
        if not header_done:
            if not line.strip() or line.startswith("# "):
                continue
            mm = META_RE.match(line)
            if not mm:
                errors.append(f"{rel}:{lineno}: expected delta metadata 'key: value'")
                continue
            key = mm.group(1)
            if key not in DELTA_META_KEYS:
                errors.append(f"{rel}:{lineno}: unknown delta metadata key {key!r}")
            if key in meta:
                errors.append(f"{rel}:{lineno}: duplicate metadata key {key!r}")
            meta[key] = mm.group(2).strip()
        else:
            if current is not None:
                sections[current].append((_idx, lineno, line))
    for sec in DELTA_SECTIONS:
        if sec not in sections:
            errors.append(f"{rel}: missing delta section ## {sec}")
    if meta.get("change") != change_id:
        errors.append(f"{rel}: metadata change must equal filename stem {change_id!r}")
    tier = meta.get("tier", "")
    if tier not in TIERS:
        errors.append(f"{rel}: tier must be quick, normal, or careful (got {tier!r})")
    if not meta.get("owner"):
        errors.append(f"{rel}: owner is required")
    if tier in ("normal", "careful"):
        for key in ("user", "outcome", "stop", "riskiest_unknown", "test_author"):
            if not meta.get(key):
                errors.append(f"{rel}: {key} is required for tier {tier}")
    if meta.get("base"):
        if not re.match(r"^[0-9a-f]{64}$", meta["base"]):
            errors.append(f"{rel}: base must be a 64-character lowercase sha256")
    if "Why" in sections and not any(ln.strip() for _, _, ln in sections["Why"]):
        errors.append(f"{rel}: Why section must not be empty")
    if tier == "careful" and "Risk" in sections \
            and not any(ln.strip() for _, _, ln in sections["Risk"]):
        errors.append(f"{rel}: Risk section must describe the failure/threat model for careful")

    added = parse_rules(sections.get("ADDED", []), f"{rel}#ADDED", errors)
    modified = parse_rules(sections.get("MODIFIED", []), f"{rel}#MODIFIED", errors)
    for sec_name, rules in (("ADDED", added), ("MODIFIED", modified)):
        consumed = set()
        for r in rules:
            consumed.update(range(r.line_start, r.line_end))
        for idx, lineno, line in sections.get(sec_name, []):
            if line.strip() and idx not in consumed:
                errors.append(f"{rel}:{lineno}: unexpected non-rule line in {sec_name} section")
    removed = []
    for _idx, lineno, line in sections.get("REMOVED", []):
        if not line.strip():
            continue
        rm = RULE_START_RE.match(line)
        if not rm or not line.startswith("- ["):
            errors.append(f"{rel}:{lineno}: REMOVED lines must be rule ids like '- [feature.slug]'")
            continue
        rid = rm.group(1).strip()
        if not ID_RE.match(rid):
            errors.append(f"{rel}:{lineno}: invalid removed rule id {rid!r}")
        removed.append({"id": rid, "line": lineno, "line_start": _idx})
    delta = Delta(change_id, tier, meta.get("owner", ""), meta, path, text,
                  sections, added, modified, removed, len(text.split()))
    return delta


def parse_all_deltas(root, errors):
    deltas = {}
    changes_dir = Path(root) / "spec" / "changes"
    if not changes_dir.is_dir():
        return deltas
    for path in sorted(changes_dir.glob("*.md")):
        cid = path.stem
        delta = parse_delta(root, cid, errors)
        if delta is not None:
            deltas[cid] = delta
    return deltas


def compute_live_hash(root):
    root = Path(root)
    entries = []
    paths = [Path("spec/core.md")]
    features_dir = root / "spec" / "features"
    if features_dir.is_dir():
        paths.extend(Path("spec/features") / p.name for p in sorted(features_dir.glob("*.md")))
    for rel in paths:
        full = root / rel
        data = full.read_bytes() if full.is_file() else b""
        entries.append(str(rel).replace("\\", "/").encode("utf-8") + b"\0" + data + b"\0")
    return hashlib.sha256(b"".join(entries)).hexdigest()


def change_fingerprint(root, change_id, raw_text=None):
    """State fingerprint for approvals: live spec + change identity + open delta."""
    live = compute_live_hash(root)
    delta = hashlib.sha256(raw_text.encode("utf-8")).hexdigest() if raw_text is not None else ""
    payload = f"{change_id or 'project'}\0{live}\0{delta}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def project_state_hash(root):
    """Hash project files that affect verify evidence (excludes runtime state)."""
    root = Path(root)
    entries = []
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs
                         if not d.startswith(".") and d not in {
                             "__pycache__", "node_modules", "dist", "build",
                             "target", "verify"})
        for name in sorted(files):
            full = Path(base) / name
            rel = full.relative_to(root).as_posix()
            if rel in (".gitignore",):
                pass
            try:
                data = full.read_bytes()
            except OSError:
                continue
            entries.append(rel.encode("utf-8") + b"\0" + data + b"\0")
    return hashlib.sha256(b"".join(entries)).hexdigest()


def load_flow_steps(root, rel):
    """Return (steps, error) for a flow path already validated as spec/flows/*.json."""
    path = Path(root) / rel
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"cannot read flow {rel}: {exc}"
    if not isinstance(data, list) or not data:
        return None, f"flow {rel} must be a non-empty JSON list of steps"
    for i, step in enumerate(data):
        if not isinstance(step, dict):
            return None, f"flow {rel} step {i}: must be an object"
        if not isinstance(step.get("cmd"), str) or not step.get("cmd"):
            return None, f"flow {rel} step {i}: missing cmd"
        rules = step.get("rules")
        if rules is not None:
            if not isinstance(rules, list) or not rules \
                    or not all(isinstance(r, str) and ID_RE.match(r) for r in rules):
                return None, f"flow {rel} step {i}: rules must be a non-empty list of rule ids"
    return data, None


def render_rule(rule):
    lines = [f"- [{rule.id}] {rule.text}"]
    lines.append(f"  check: {rule.check_raw}")
    return lines


def file_rel_for_rule(rule_id):
    feature = rule_id.split(".", 1)[0]
    if feature == "core":
        return "spec/core.md"
    return f"spec/features/{feature}.md"


def apply_delta_to_texts(state, delta):
    """Return {relpath: new_text} for files touched by delta; raises SpecError.

    Preconditions (live IDs exist, ADDED IDs are new) are validated by check;
    merge revalidates them before calling this.
    """
    texts = {"spec/core.md": state.core_text}
    for name, text in state.feature_texts.items():
        texts[f"spec/features/{name}.md"] = text
    touched = set()
    for rule in delta.modified:
        existing = state.rules_by_id.get(rule.id)
        if existing is None:
            raise SpecError(f"unknown modified rule id {rule.id!r}")
        touched.add(existing.source)
    for item in delta.removed:
        existing = state.rules_by_id.get(item["id"])
        if existing is None:
            raise SpecError(f"unknown removed rule id {item['id']!r}")
        touched.add(existing.source)

    edits = {}
    for rule in delta.modified:
        existing = state.rules_by_id[rule.id]
        edits.setdefault(existing.source, []).append(
            (existing.line_start, existing.line_end, render_rule(rule)))
    for item in delta.removed:
        existing = state.rules_by_id[item["id"]]
        edits.setdefault(existing.source, []).append(
            (existing.line_start, existing.line_end, []))

    out = {}
    for rel in sorted(touched):
        lines = texts.get(rel, "").splitlines()
        for start, end, replacement in sorted(edits[rel], key=lambda e: e[0], reverse=True):
            lines[start:end] = replacement
        out[rel] = "\n".join(lines) + "\n" if lines else ""

    additions = {}
    for rule in delta.added:
        additions.setdefault(file_rel_for_rule(rule.id), []).append(rule)
    for rel, rules in sorted(additions.items()):
        base = out.get(rel, texts.get(rel, ""))
        if not base.strip():
            feature = rel.rsplit("/", 1)[-1][:-3]
            base = f"# Feature: {feature}\n" if feature != "core" else ""
        block = "\n\n".join("\n".join(render_rule(r)) for r in rules)
        out[rel] = base.rstrip("\n") + "\n\n" + block + "\n"
    return out
