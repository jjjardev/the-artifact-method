"""Human-check and owner-gate approvals bound to content fingerprints."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

from .metrics import timestamp

GATES = ("scope", "acceptance", "release", "security-review")
APPROVALS_TOOL = "tam-approvals/2"


class ApprovalError(ValueError):
    """Invalid approvals store or approval request."""


def approvals_path(root):
    return Path(root) / ".tam" / "approvals.json"


def rule_hash(rule):
    payload = f"{rule.id}\n{rule.text}\n{rule.check_raw}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_approvals(root):
    path = approvals_path(root)
    if not path.is_file():
        return {"tool": APPROVALS_TOOL, "rules": {}, "gates": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApprovalError(f"cannot read .tam/approvals.json: {exc}") from None
    if not isinstance(data, dict) or data.get("tool") != APPROVALS_TOOL:
        raise ApprovalError(".tam/approvals.json has unsupported or missing schema")
    rules = data.get("rules")
    gates = data.get("gates")
    if not isinstance(rules, dict) or not isinstance(gates, dict):
        raise ApprovalError(".tam/approvals.json needs rules and gates objects")
    return {"tool": APPROVALS_TOOL, "rules": dict(rules), "gates": dict(gates)}


def save_approvals(root, data):
    path = approvals_path(root)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tam-", dir=str(path.parent))
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    except OSError as exc:
        raise ApprovalError(f"cannot write .tam/approvals.json: {exc}") from None


def approve(root, rule_entries=(), gates=(), change=None, fingerprint=None, by="owner"):
    data = load_approvals(root)
    stamp = timestamp()
    for rid, digest in rule_entries:
        data["rules"][rid] = {"hash": digest, "change": change,
                              "by": by, "timestamp": stamp}
    for gate in gates:
        if gate not in GATES:
            raise ApprovalError(f"unknown approval gate {gate!r}")
        data["gates"][gate] = {"change": change, "fingerprint": fingerprint,
                               "by": by, "timestamp": stamp}
    save_approvals(root, data)
    return data


def rule_approved(data, rule):
    entry = data.get("rules", {}).get(rule.id)
    return isinstance(entry, dict) and entry.get("hash") == rule_hash(rule) \
        and bool(entry.get("by")) and bool(entry.get("timestamp"))


def gate_approved(data, gate, fingerprint):
    entry = data.get("gates", {}).get(gate)
    return isinstance(entry, dict) and entry.get("fingerprint") == fingerprint \
        and bool(entry.get("by")) and bool(entry.get("timestamp"))
