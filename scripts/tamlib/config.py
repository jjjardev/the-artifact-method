"""tam.toml subset parser and validated defaults (stdlib only, Python 3.10+).

The parser intentionally supports a small TOML subset: [section] tables,
string/integer/boolean values, and single- or multi-line arrays. Unknown
sections or keys fail validation so typos cannot silently disable a command.

Contract: commands come only from tam.toml; spec prose is never executed.
"""
import re
from pathlib import Path

SECTION_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+$")
SECTION_RE = re.compile(r"^\[([A-Za-z0-9_.-]+)\]$")
BUDGET_KEYS = ("core_words", "feature_words", "rule_words",
               "decisions", "human_checks", "flows")
RISK_FLAGS = ("security", "auth", "money", "migrations", "untrusted-input")

DEFAULTS = {
    "project": {"name": "", "stack": ""},
    "commands": {"test": "", "lint": "", "release": ""},
    "tests": {"runner": "unittest", "command": "", "timeout_s": 300},
    "flows": {"driver": "", "driver_path": "", "driver_options": [], "timeout_s": 300},
    "metrics": {"file": ".tam/metrics.jsonl"},
    "budgets": {
        "core_words": 1500, "feature_words": 2000, "rule_words": 50,
        "decisions": 30, "human_checks": 15, "flows": 10,
    },
    "structure": {"max_lines": 800},
    "risk": {"flags": []},
}


class ConfigError(ValueError):
    """Invalid or missing tam.toml."""


def _strip_comment(line):
    out = []
    quote = None
    escaped = False
    for ch in line:
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if quote:
            out.append(ch)
            if ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out)


def _bracket_depth(text):
    depth = 0
    quote = None
    escaped = False
    for ch in text:
        if escaped:
            escaped = False
            continue
        if quote:
            if ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
    return depth


def _parse_string(raw):
    quote = raw[0]
    if len(raw) < 2 or raw[-1] != quote:
        raise ValueError("unterminated or malformed string")
    body = raw[1:-1]
    if quote == "'":
        return body
    out = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        i += 1
        if i >= len(body):
            raise ValueError("dangling escape in string")
        esc = body[i]
        mapping = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
        if esc not in mapping:
            raise ValueError(f"unsupported escape \\{esc}")
        out.append(mapping[esc])
        i += 1
    return "".join(out)


def _split_array(body):
    parts = []
    cur = []
    quote = None
    escaped = False
    depth = 0
    for ch in body:
        if escaped:
            cur.append(ch)
            escaped = False
            continue
        if quote:
            cur.append(ch)
            if ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            cur.append(ch)
        elif ch in "[{":
            depth += 1
            cur.append(ch)
        elif ch in "]}":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if quote or depth:
        raise ValueError("malformed array")
    last = "".join(cur).strip()
    if last:
        parts.append(last)
    if any(not p for p in parts[:-1]):
        raise ValueError("empty array element")
    return parts


def _parse_value(raw):
    raw = raw.strip()
    if not raw:
        raise ValueError("missing value")
    if raw[0] in ('"', "'"):
        return _parse_string(raw)
    if raw.startswith("["):
        if not raw.endswith("]"):
            raise ValueError("unterminated array")
        body = raw[1:-1]
        if not body.strip():
            return []
        return [_parse_value(part) for part in _split_array(body)]
    if raw == "true":
        return True
    if raw == "false":
        return False
    if re.match(r"^-?\d+$", raw):
        return int(raw)
    raise ValueError(f"unsupported value {raw!r}")


def parse_toml(text):
    root = {}
    current = root
    pending = ""
    pending_line = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw).strip()
        if not pending and not line:
            continue
        if pending:
            pending += " " + line
            if _bracket_depth(pending) > 0:
                continue
            combined, pending = pending, ""
            lineno_use = pending_line
            line = combined
        elif _bracket_depth(line) > 0:
            pending = line
            pending_line = lineno
            continue
        else:
            lineno_use = lineno
        m = SECTION_RE.match(line)
        if m:
            name = m.group(1)
            parts = name.split(".")
            target = root
            for part in parts:
                if not SECTION_KEY_RE.match(part):
                    raise ConfigError(f"tam.toml:{lineno_use}: invalid section {name!r}")
                existing = target.get(part)
                if existing is None:
                    existing = {}
                    target[part] = existing
                elif not isinstance(existing, dict):
                    raise ConfigError(f"tam.toml:{lineno_use}: section conflicts with key {part!r}")
                target = existing
            current = target
            continue
        if "=" not in line:
            raise ConfigError(f"tam.toml:{lineno_use}: expected key = value")
        key, value = line.split("=", 1)
        key = key.strip()
        if not SECTION_KEY_RE.match(key):
            raise ConfigError(f"tam.toml:{lineno_use}: invalid key {key!r}")
        try:
            parsed = _parse_value(value)
        except ValueError as exc:
            raise ConfigError(f"tam.toml:{lineno_use}: {exc}") from None
        if key in current:
            raise ConfigError(f"tam.toml:{lineno_use}: duplicate key {key!r}")
        current[key] = parsed
    if pending:
        raise ConfigError(f"tam.toml:{pending_line}: unterminated array")
    return root


def _merge_known(raw, defaults, allowed, label):
    if not isinstance(raw, dict):
        raise ConfigError(f"tam.toml: [{label}] must be a table")
    unknown = sorted(set(raw) - set(allowed))
    if unknown:
        raise ConfigError(f"tam.toml: unknown key(s) in [{label}]: {', '.join(unknown)}")
    out = dict(defaults)
    out.update(raw)
    return out


def _safe_rel(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"tam.toml: {label} must be a non-empty relative path")
    if value.startswith("/") or "\\" in value or "\x00" in value:
        raise ConfigError(f"tam.toml: {label} must be a relative POSIX path")
    parts = value.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ConfigError(f"tam.toml: {label} must not traverse or contain empty segments")
    return value


def _require_type(value, typ, label):
    if typ is int:
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ConfigError(f"tam.toml: {label} must be a positive integer")
    elif typ is str:
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"tam.toml: {label} must be a non-empty string")
    elif typ is list:
        if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
            raise ConfigError(f"tam.toml: {label} must be a list of non-empty strings")


def validate_config(raw):
    if not isinstance(raw, dict):
        raise ConfigError("tam.toml: root must be a table")
    unknown_sections = sorted(set(raw) - set(DEFAULTS))
    if unknown_sections:
        raise ConfigError(f"tam.toml: unknown section(s): {', '.join(unknown_sections)}")
    cfg = {}
    for section, defaults in DEFAULTS.items():
        section_raw = raw.get(section, {})
        cfg[section] = _merge_known(section_raw, defaults, defaults.keys(), section)

    for key in ("name", "stack"):
        if cfg["project"][key] != "":
            _require_type(cfg["project"][key], str, f"project.{key}")
    for key in ("test", "lint", "release"):
        if not isinstance(cfg["commands"][key], str):
            raise ConfigError(f"tam.toml: commands.{key} must be a string")
    runner = cfg["tests"]["runner"]
    if runner not in ("pytest", "unittest", "command"):
        raise ConfigError("tam.toml: tests.runner must be pytest, unittest, or command")
    if not isinstance(cfg["tests"]["command"], str):
        raise ConfigError("tam.toml: tests.command must be a string")
    _require_type(cfg["tests"]["timeout_s"], int, "tests.timeout_s")
    driver = cfg["flows"]["driver"]
    if driver not in ("", "uitap", "webtap"):
        raise ConfigError("tam.toml: flows.driver must be '', uitap, or webtap")
    if cfg["flows"]["driver_path"]:
        _safe_rel(cfg["flows"]["driver_path"], "flows.driver_path")
    _require_type(cfg["flows"]["driver_options"], list, "flows.driver_options")
    _require_type(cfg["flows"]["timeout_s"], int, "flows.timeout_s")
    _safe_rel(cfg["metrics"]["file"], "metrics.file")
    for key in BUDGET_KEYS:
        _require_type(cfg["budgets"][key], int, f"budgets.{key}")
    _require_type(cfg["structure"]["max_lines"], int, "structure.max_lines")
    _require_type(cfg["risk"]["flags"], list, "risk.flags")
    bad_flags = [f for f in cfg["risk"]["flags"] if f not in RISK_FLAGS]
    if bad_flags:
        raise ConfigError(
            "tam.toml: unknown risk.flags value(s): "
            + ", ".join(bad_flags) + " (allowed: " + ", ".join(RISK_FLAGS) + ")")
    return cfg


def load_config(root):
    path = Path(root) / "tam.toml"
    if not path.is_file():
        raise ConfigError("tam.toml not found (run tam init in the project root)")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"cannot read tam.toml: {exc}") from None
    return validate_config(parse_toml(text))
