"""Human-check and owner-gate approvals stored in .tam/approvals.json."""
import json
import os
import tempfile
from pathlib import Path

from .metrics import timestamp

GATES = ("scope", "acceptance", "release")


class ApprovalError(ValueError):
    """Invalid approvals store or approval request."""


def approvals_path(root):
    return Path(root) / ".tam" / "approvals.json"


def load_approvals(root):
    path = approvals_path(root)
    if not path.is_file():
        return {"tool": "tam-approvals/1", "rules": {}, "gates": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApprovalError(f"cannot read .tam/approvals.json: {exc}") from None
    if not isinstance(data, dict):
        raise ApprovalError(".tam/approvals.json must be an object")
    rules = data.get("rules")
    gates = data.get("gates")
    if not isinstance(rules, dict) or not isinstance(gates, dict):
        raise ApprovalError(".tam/approvals.json needs rules and gates objects")
    return {"tool": "tam-approvals/1", "rules": dict(rules), "gates": dict(gates)}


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


def approve(root, rule_ids=(), gates=()):
    data = load_approvals(root)
    stamp = timestamp()
    for rid in rule_ids:
        data["rules"][rid] = {"timestamp": stamp}
    for gate in gates:
        if gate not in GATES:
            raise ApprovalError(f"unknown approval gate {gate!r}")
        data["gates"][gate] = {"timestamp": stamp}
    save_approvals(root, data)
    return data


def rule_approved(data, rule_id):
    entry = data.get("rules", {}).get(rule_id)
    return isinstance(entry, dict) and bool(entry.get("timestamp"))


def gate_approved(data, gate):
    entry = data.get("gates", {}).get(gate)
    return isinstance(entry, dict) and bool(entry.get("timestamp"))
