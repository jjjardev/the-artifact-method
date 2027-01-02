"""Atomic `tam merge <change>` implementation."""
import os
import tempfile
from pathlib import Path

from . import spec
from .check import validate_project
from .config import ConfigError, load_config


class MergeError(ValueError):
    """Merge refused (stale, unknown, invalid, or IO failure)."""


def _write_temp(path, data, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if mode is None:
        try:
            mode = path.stat().st_mode & 0o777
        except OSError:
            mode = 0o644
    fd, tmp = tempfile.mkstemp(prefix=".tam-", dir=str(path.parent))
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return Path(tmp)


def merge_change(root, change_id):
    root = Path(root)
    if not isinstance(change_id, str) or not spec.CHANGE_ID_RE.match(change_id):
        raise MergeError(f"invalid change id {change_id!r}")
    try:
        config = load_config(root)
    except ConfigError as exc:
        raise MergeError(str(exc)) from None
    result = validate_project(root, config, only_change=change_id)
    if not result["ok"]:
        raise MergeError("; ".join(result["errors"]))
    delta = result["deltas"].get(change_id)
    if delta is None:
        raise MergeError(f"unknown change {change_id!r}")
    state = result["state"]
    if not delta.path.is_file():
        raise MergeError(f"unknown change {change_id!r}")
    try:
        texts = spec.apply_delta_to_texts(state, delta)
    except spec.SpecError as exc:
        raise MergeError(str(exc)) from None
    history_dir = root / "spec" / "history"
    history_dest = history_dir / f"{change_id}.md"
    if history_dest.exists():
        raise MergeError(f"history already contains {change_id!r}; refusing to overwrite")
    for rel in texts:
        if not spec.is_safe_rel(rel):
            raise MergeError(f"unsafe target path {rel!r}")

    originals = {}
    temps = {}
    try:
        history_dir.mkdir(parents=True, exist_ok=True)
        for rel, text in sorted(texts.items()):
            target = root / rel
            if target.is_file():
                originals[rel] = (target.read_bytes(), target.stat().st_mode & 0o777)
            else:
                originals[rel] = (None, 0o644)
            temps[rel] = _write_temp(target, text.encode("utf-8"),
                                     originals[rel][1])
        replaced = []
        try:
            for rel in sorted(temps):
                os.replace(temps[rel], root / rel)
                replaced.append(rel)
            os.replace(delta.path, history_dest)
        except OSError as exc:
            for rel in replaced:
                target = root / rel
                orig, mode = originals.get(rel, (None, 0o644))
                try:
                    if orig is None:
                        target.unlink(missing_ok=True)
                    else:
                        tmp = _write_temp(target, orig, mode)
                        os.replace(tmp, target)
                except OSError:
                    pass
            if history_dest.exists() and not delta.path.exists():
                try:
                    os.replace(history_dest, delta.path)
                except OSError:
                    pass
            raise MergeError(f"merge failed while writing files: {exc}") from None
    except OSError as exc:
        raise MergeError(f"merge failed while staging files: {exc}") from None
    finally:
        for tmp in temps.values():
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
    changed = len(delta.added) + len(delta.modified) + len(delta.removed)
    return {"change": change_id, "tier": delta.tier, "changed": changed,
            "added": len(delta.added), "modified": len(delta.modified),
            "removed": len(delta.removed), "files": sorted(texts)}
