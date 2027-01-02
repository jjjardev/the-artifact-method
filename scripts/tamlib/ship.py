"""`tam ship [--dry-run]`: release command after verified full evidence."""
import json
import shlex
import subprocess
from pathlib import Path

from . import metrics, spec
from .config import ConfigError, load_config


class ShipError(ValueError):
    """Ship refused due to missing/stale evidence or command failure."""


def _git_state(root):
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                              capture_output=True, text=True, check=False)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=root,
                                capture_output=True, text=True, check=False)
    except OSError:
        return None, None
    if head.returncode != 0 or status.returncode != 0:
        return None, None
    return head.stdout.strip() or None, status.stdout.strip() == ""


def ship_project(root, dry_run=False):
    root = Path(root)
    try:
        config = load_config(root)
    except ConfigError as exc:
        raise ShipError(str(exc)) from None
    command = config["commands"]["release"].strip()
    if not command:
        raise ShipError("commands.release is not configured in tam.toml")
    try:
        argv = shlex.split(command)
    except ValueError as exc:
        raise ShipError(f"invalid release command: {exc}") from None
    errors = []
    deltas = spec.parse_all_deltas(root, errors)
    if errors:
        raise ShipError("; ".join(errors))
    if deltas:
        raise ShipError("open change exists: " + ", ".join(sorted(deltas))
                        + " (run tam merge first)")
    evidence_path = root / ".tam" / "evidence.json"
    if not evidence_path.is_file():
        raise ShipError("no verify evidence; run tam verify --full first")
    try:
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ShipError(f"cannot read evidence: {exc}") from None
    if not isinstance(evidence, dict) or evidence.get("tool") != "tam-evidence/1":
        raise ShipError("unsupported or missing evidence schema")
    if evidence.get("mode") != "full":
        raise ShipError("ship requires full verify evidence")
    if evidence.get("blockers"):
        raise ShipError("verify evidence has open blockers")
    summary = evidence.get("summary") or {}
    if summary.get("fail") or summary.get("pending"):
        raise ShipError("verify evidence has failed or pending checks")
    if evidence.get("spec_hash") != spec.compute_live_hash(root) \
            or evidence.get("state_hash") != spec.project_state_hash(root):
        raise ShipError("verify evidence is stale (files changed); re-run verify")
    events = metrics.read_events(root, config)
    current_change, latest_tier = metrics.latest_change(events)
    current_fp = spec.change_fingerprint(root, current_change or "project")
    if evidence.get("change") != current_change \
            or evidence.get("change_fingerprint") != current_fp:
        raise ShipError("verify evidence does not match the current change; re-run verify")
    cache = evidence.get("cache") or {}
    if cache.get("used"):
        raise ShipError("verify evidence used cached checks; re-run verify without cache")
    head, clean = _git_state(root)
    if head is not None:
        if not clean:
            raise ShipError("ship requires a clean git tree")
        if evidence.get("commit") != head:
            raise ShipError("verify evidence commit does not match HEAD; re-run verify")
    elif evidence.get("commit") is not None:
        raise ShipError("verify evidence records a commit but this is not a git repo")
    if dry_run:
        print(f"tam ship: dry-run; would run: {command}")
        if head is None:
            print("tam ship: note: not a git repository; commit binding skipped")
        if not evidence.get("release"):
            print("tam ship: note: release gates are enforced by "
                  "`tam verify --full --release` before a real ship")
        return {"dry_run": True, "command": command, "ran": False}
    if not evidence.get("release"):
        raise ShipError("ship requires release evidence; run tam verify --full --release")
    if not cache.get("disabled"):
        raise ShipError("release evidence must be uncached")
    try:
        proc = subprocess.run(argv, cwd=root, check=False)
    except OSError as exc:
        raise ShipError(f"cannot run release command: {exc}") from None
    if proc.returncode != 0:
        raise ShipError(f"release command failed (exit {proc.returncode})")
    change = current_change or "project"
    tier = latest_tier if current_change else "normal"
    try:
        metrics.record_transition(root, config, change, tier, "ship")
    except metrics.MetricsError as exc:
        raise ShipError(str(exc)) from None
    return {"dry_run": False, "command": command, "ran": True,
            "change": change, "exit": proc.returncode}
