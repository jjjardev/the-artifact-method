"""Multi-rule flow execution with driver serve reuse and optional caching."""
import hashlib
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

_AC_RUNNER = None


def _ac_runner():
    global _AC_RUNNER
    if _AC_RUNNER is None:
        path = Path(__file__).resolve().parent.parent / "ac-runner.py"
        spec = importlib.util.spec_from_file_location("tam_ac_runner", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _AC_RUNNER = module
    return _AC_RUNNER


def _tree_hash(root, extra=()):
    root = Path(root)
    entries = []
    skip_dirs = {".git", ".tam", ".webtap", ".uitap", "__pycache__",
                 ".ruff_cache", ".venv", "node_modules"}
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        for name in sorted(files):
            full = Path(base) / name
            rel = full.relative_to(root).as_posix()
            try:
                data = full.read_bytes()
            except OSError:
                continue
            entries.append(rel.encode("utf-8") + b"\0" + data + b"\0")
    for item in extra:
        if isinstance(item, bytes):
            entries.append(item + b"\0")
        else:
            entries.append(str(item).encode("utf-8") + b"\0")
    return hashlib.sha256(b"".join(entries)).hexdigest()


FLOW_CACHE_TOOL = "tam-flow-cache/2"


def _flow_cache_path(root):
    return Path(root) / ".tam" / "cache" / "flows.json"


class FlowRunner:
    def __init__(self, root, config, use_cache=True):
        self.root = Path(root)
        self.config = config
        self.use_cache = use_cache
        self.driver = config["flows"]["driver"]
        self.driver_options = list(config["flows"]["driver_options"])
        self.timeout_s = config["flows"]["timeout_s"]
        if self.driver in ("uitap", "webtap"):
            if config["flows"]["driver_path"]:
                self.driver_path = self.root / config["flows"]["driver_path"]
            else:
                self.driver_path = Path(__file__).resolve().parent.parent / f"{self.driver}.py"
        else:
            self.driver_path = None
        self._persistent = None
        self._cache = {}
        if self.use_cache:
            self._load_cache()

    def _load_cache(self):
        path = _flow_cache_path(self.root)
        if not path.is_file():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return
        if isinstance(data, dict) and data.get("tool") == FLOW_CACHE_TOOL:
            entries = data.get("entries")
            if isinstance(entries, dict):
                self._cache = entries

    def _save_cache(self):
        if not self.use_cache:
            return
        path = _flow_cache_path(self.root)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"tool": FLOW_CACHE_TOOL, "entries": self._cache}
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            pass

    def _cache_key(self, flow_rel):
        try:
            driver_bytes = self.driver_path.read_bytes() if self.driver_path else b""
        except OSError:
            driver_bytes = b""
        extra = [FLOW_CACHE_TOOL, flow_rel, self.driver, self.timeout_s,
                 json.dumps(self.driver_options), driver_bytes]
        return _tree_hash(self.root, extra)

    def close(self):
        if self._persistent is not None:
            self._persistent.close()
            self._persistent = None

    def _driver_result(self, flow_rel, flow_steps):
        if self.driver not in ("uitap", "webtap") or not self.driver_path \
                or not self.driver_path.is_file():
            return {"flow": flow_rel, "status": "error", "steps": [],
                    "steps_total": len(flow_steps), "evidence": None,
                    "duration_s": 0.0, "cached": False,
                    "command": None,
                    "error": "flow driver is not configured or not found"}
        ac = _ac_runner()
        if self._persistent is None:
            self._persistent = ac.PersistentDriver(
                str(self.driver_path), str(self.root), self.driver_options)
        flow_abs = str(self.root / flow_rel)
        started = time.monotonic()
        resp = self._persistent.flow(flow_abs, self.timeout_s)
        if resp is ac.PersistentDriver.TIMEOUT:
            resp = None
        if resp is not None:
            rc, out, err = resp
        else:
            cmd = [sys.executable, str(self.driver_path)] \
                + self.driver_options + ["flow", flow_abs]
            try:
                proc = subprocess.run(cmd, cwd=self.root, capture_output=True,
                                      text=True, timeout=self.timeout_s, check=False)
                rc, out, err = proc.returncode, proc.stdout or "", proc.stderr or ""
            except subprocess.TimeoutExpired:
                return {"flow": flow_rel, "status": "error", "steps": [],
                        "steps_total": len(flow_steps), "evidence": None,
                        "duration_s": round(time.monotonic() - started, 3),
                        "cached": False,
                        "command": shlex.join(cmd),
                        "error": f"timeout after {self.timeout_s}s"}
            except OSError as exc:
                return {"flow": flow_rel, "status": "error", "steps": [],
                        "steps_total": len(flow_steps), "evidence": None,
                        "duration_s": round(time.monotonic() - started, 3),
                        "cached": False, "command": shlex.join(cmd),
                        "error": f"cannot run driver: {exc}"}
        duration = round(time.monotonic() - started, 3)
        command = shlex.join([sys.executable, str(self.driver_path)]
                             + self.driver_options + ["flow", flow_rel])
        evidence = None
        m = re.search(r"\|\s*evidence:\s*(\S+)", out)
        if m:
            raw = m.group(1)
            evidence = raw if os.path.isabs(raw) else str(self.root / raw)
        index = None
        index_bytes = None
        idx_errs = ["evidence path missing"]
        if evidence and os.path.isfile(os.path.join(evidence, "index.json")):
            try:
                index_bytes = Path(evidence, "index.json").read_bytes()
                index = json.loads(index_bytes.decode("utf-8-sig"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                idx_errs = [f"index.json unreadable: {exc}"]
            else:
                idx_errs = ac.index_schema_errors(index)
        if idx_errs:
            return {"flow": flow_rel, "status": "error", "steps": [],
                    "steps_total": len(flow_steps), "evidence": evidence,
                    "duration_s": duration, "cached": False,
                    "command": command,
                    "error": f"unverifiable flow evidence: {'; '.join(idx_errs)}"
                             + (f" (exit {rc})" if rc else "")}
        steps = []
        for entry in index.get("steps", []):
            if isinstance(entry, dict) and isinstance(entry.get("step"), int) \
                    and not isinstance(entry.get("step"), bool) \
                    and isinstance(entry.get("exit"), int) \
                    and not isinstance(entry.get("exit"), bool):
                steps.append({"step": entry["step"], "exit": entry["exit"],
                              "cmd": entry.get("cmd"),
                              "error": entry.get("error")})
        complete = (rc == 0 and index.get("failed") == 0
                    and index.get("passed") == len(flow_steps)
                    and index.get("steps_total") == len(flow_steps))
        status = "pass" if complete else "fail"
        error = None
        if status == "fail":
            failed_entry = next((s for s in steps if s["exit"] != 0), None)
            error = (failed_entry.get("error") or "step failed") if failed_entry \
                else (err.strip().splitlines()[-1] if err.strip() else f"flow exit {rc}")
        digest = hashlib.sha256(index_bytes or b"").hexdigest()
        return {"flow": flow_rel, "status": status, "steps": steps,
                "steps_total": len(flow_steps), "evidence": evidence,
                "duration_s": duration, "cached": False,
                "command": command, "error": error, "index_sha256": digest}

    def _cache_valid(self, cached, flow_rel, flow_steps):
        if not isinstance(cached, dict) or cached.get("flow") != flow_rel \
                or cached.get("status") != "pass":
            return False
        evidence = cached.get("evidence")
        if not isinstance(evidence, str) or not os.path.isfile(
                os.path.join(evidence, "index.json")):
            return False
        steps = cached.get("steps")
        if not isinstance(steps, list) or not steps:
            return False
        for entry in steps:
            if not isinstance(entry, dict) or not isinstance(entry.get("step"), int) \
                    or isinstance(entry.get("step"), bool) \
                    or not isinstance(entry.get("exit"), int) \
                    or isinstance(entry.get("exit"), bool):
                return False
        try:
            raw = Path(evidence, "index.json").read_bytes()
        except OSError:
            return False
        if hashlib.sha256(raw).hexdigest() != cached.get("index_sha256"):
            return False
        ac = _ac_runner()
        try:
            index = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False
        if ac.index_schema_errors(index):
            return False
        if index.get("failed") != 0 or index.get("passed") != len(flow_steps) \
                or index.get("steps_total") != len(flow_steps):
            return False
        expected = [(s.get("step"), s.get("exit")) for s in index.get("steps", [])
                    if isinstance(s, dict)]
        actual = [(s.get("step"), s.get("exit")) for s in steps]
        return expected == actual

    def run_flow(self, flow_rel, flow_steps):
        key = None
        if self.use_cache:
            key = self._cache_key(flow_rel)
            cached = self._cache.get(key)
            if self._cache_valid(cached, flow_rel, flow_steps):
                result = dict(cached)
                result["cached"] = True
                return result
        result = self._driver_result(flow_rel, flow_steps)
        if self.use_cache and key and result["status"] == "pass":
            self._cache[key] = result
            self._save_cache()
        return result


def rule_flow_status(flow_result, flow_steps, rule_id):
    if flow_result["status"] == "error":
        return "fail", flow_result.get("error") or "flow error"
    needed = [i + 1 for i, step in enumerate(flow_steps)
              if rule_id in (step.get("rules") or [])]
    if not needed:
        return "fail", f"flow has no step naming rule {rule_id}"
    ran = {s["step"]: s["exit"] for s in flow_result.get("steps", [])}
    missing = [n for n in needed if n not in ran]
    failed = [n for n in needed if n in ran and ran[n] != 0]
    if not missing and not failed:
        return "pass", None
    parts = []
    if failed:
        parts.append("failed step(s) " + ", ".join(str(n) for n in failed))
    if missing:
        parts.append("did not run step(s) " + ", ".join(str(n) for n in missing))
    return "fail", "; ".join(parts)
