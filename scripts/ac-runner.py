#!/usr/bin/env python3
"""ac-runner.py: retained compatibility coverage/execution for v0.x ac-mapping/1 specs.

Coverage (no execution): parse the numbered acceptance criteria (AC-<n>)
from legacy spec.md §7 into a manifest, and check a mapping file assigning
each AC a flow, manual declaration, or waiver.

Run (execution): run each mapped flow through the bundled driver
(uitap.py / webtap.py), verify the flow's index.json (never trust the exit
code alone), and emit a per-AC pass/fail table tied to evidence. vNext uses
spec/flows rule annotations through scripts/tam.py; ac-mapping/1 stays
accepted unchanged.

Usage:
  ac-runner.py manifest [SPEC_DIR] [--json]
  ac-runner.py coverage [SPEC_DIR] [--mapping FILE] [--allow-unmapped AC-1,AC-2]
                         [--strict] [--json]
  ac-runner.py run      [SPEC_DIR] [--mapping FILE] [--driver-path FILE]
                         [--driver-opt OPT]... [--timeout-s N]
                         [--allow-unmapped AC-1,AC-2] [--manifest FILE] [--json]
                         [--cache-dir DIR --artifact FILE --target-runtime STR]
  ac-runner.py selftest

SPEC_DIR holds spec.md (default ./spec). The mapping defaults to
<SPEC_DIR>/acceptance-flows.json:
  {"tool": "ac-mapping/1", "driver": "uitap"|"webtap",
   "cases": [{"ac": "AC-1", "kind": "flow", "flow": "flows/ac-1.json"},
             {"ac": "AC-2", "kind": "manual", "reason": "..."},
             {"ac": "AC-8", "kind": "waived", "waiver_decision": "D85",
              "reason": "..."}]}
Flow paths resolve relative to the mapping file. One flow per AC by
design: drivers abort a flow on its first failed step, so a shared flow
would mask later ACs. Run reuses one persistent `serve` driver process per
run and falls back to a one-shot driver call for the same flow on serve
startup failure, death/EOF, malformed/incomplete response, or timeout.
Treat flow files as executable code (SECURITY.md).

Exit codes: 0 pass (all ACs accounted; run: no FAIL/ERROR/UNMAPPED),
1 coverage/execution failure, 2 usage/IO/schema error.
A run with zero executed flows reports PASS-DECLARED, never a bare PASS.
--cache-dir DIR requires --artifact FILE and --target-runtime STR; cache keys
hash spec, mapping, flow, driver, driver opts, timeout, artifact, runtime and
schema version; cached evidence is validated by a full evidence manifest hash;
release acceptance runs MUST omit --cache-dir for a fresh uncached run.
"""
import hashlib
import json
import os
import re
import select
import subprocess
import sys
import tempfile

AC_RE = re.compile(r"^\s*(?:- )?AC-(\d+)\.\s*(.*)$")
DEC_CITE_RE = re.compile(r"\(D(\d+)\)")
HEADING_RE = re.compile(r"^## (?:7\.\s*)?Acceptance Criteria\s*$")
NEXT_HEADING_RE = re.compile(r"^## ")
# Contract: one receipt schema constant shared by flow output and the evaluator (D212).
FLOW_INDEX_REQUIRED = ("passed", "failed", "steps_total", "steps")
CACHE_SCHEMA = 1


def index_schema_errors(index):
    """Return a list of missing/invalid key names for a flow index receipt."""
    if not isinstance(index, dict):
        return ["index is not an object"]
    errs = [k for k in FLOW_INDEX_REQUIRED if k not in index]
    if not errs:
        for k in ("passed", "failed", "steps_total"):
            v = index.get(k)
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                errs.append(f"{k} must be a non-negative integer")
        if not isinstance(index.get("steps"), list):
            errs.append("steps must be a list")
        if not errs:
            if any(not isinstance(s, dict) for s in index["steps"]):
                errs.append("steps entries must be objects")
            if index["passed"] + index["failed"] > index["steps_total"]:
                errs.append("passed + failed exceeds steps_total")
            if len(index["steps"]) != index["passed"] + index["failed"]:
                errs.append("len(steps) must equal passed + failed")
    return errs


def _unfenced(text):
    out, fence = [], None
    for lineno, ln in enumerate(text.splitlines(), 1):
        fm = re.match(r"(`{3,}|~{3,})", ln.strip())
        marker = fm.group(1) if fm else None
        if marker:
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if not fence:
            out.append((lineno, ln))
    return out


def parse_manifest(spec_dir):
    """Return (manifest_dict, errors). Errors are strings; manifest may be
    partial when errors is non-empty."""
    spec_path = os.path.join(spec_dir, "spec.md")
    if not os.path.isfile(spec_path):
        return None, [f"{spec_path} not found"]
    with open(spec_path, encoding="utf-8-sig") as fh:
        text = fh.read()
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    status = ""
    m = re.search(r"^\|\s*Status\s*\|\s*(.+?)\s*\|", text, re.MULTILINE)
    if m:
        status = m.group(1).strip()
    lines = _unfenced(text)
    start = None
    for i, (_n, ln) in enumerate(lines):
        if HEADING_RE.match(ln.strip()):
            start = i
            break
    errors = []
    acs = []
    if start is None:
        return {"tool": "ac-runner/1", "spec": {"path": spec_path, "status": status,
                                               "sha256": sha},
                "acceptance_criteria": [], "counts": {"total": 0, "cited_decisions": []}}, \
            ["no '## 7. Acceptance Criteria' section found in spec.md"]
    i = start + 1
    while i < len(lines):
        lineno, ln = lines[i]
        if NEXT_HEADING_RE.match(ln):
            break
        m = AC_RE.match(ln)
        if m:
            body = m.group(2).strip()
            # Fold indented continuation lines into the statement.
            j = i + 1
            while j < len(lines) and re.match(r"^\s+\S", lines[j][1]) \
                    and not AC_RE.match(lines[j][1]) \
                    and not NEXT_HEADING_RE.match(lines[j][1]):
                body += " " + lines[j][1].strip()
                j += 1
            decisions = [int(d) for d in DEC_CITE_RE.findall(body)]
            acs.append({"id": f"AC-{int(m.group(1))}", "n": int(m.group(1)),
                        "text": body, "decisions": decisions, "line": lineno})
            i = j
            continue
        i += 1
    if not acs:
        errors.append("no acceptance criteria found in spec.md §7")
    ns = [a["n"] for a in acs]
    if len(ns) != len(set(ns)):
        errors.append(f"duplicate AC ids: {sorted(n for n in set(ns) if ns.count(n) > 1)}")
    if ns and sorted(ns) != list(range(1, len(ns) + 1)):
        errors.append(f"AC numbering is not sequential from AC-1 (got {sorted(ns)})")
    manifest = {
        "tool": "ac-runner/1",
        "spec": {"path": spec_path, "status": status, "sha256": sha},
        "acceptance_criteria": acs,
        "counts": {"total": len(acs),
                   "cited_decisions": sorted({d for a in acs for d in a["decisions"]})},
    }
    return manifest, errors


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _evidence_manifest(root):
    entries = []
    for base, _dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            entries.append(f"{rel}:{_file_sha256(full)}")
    return hashlib.sha256("\n".join(sorted(entries)).encode("utf-8")).hexdigest()


def _cache_key(spec_sha, mapping_path, flow_path, driver, driver_path,
               driver_opts, timeout_s, artifact_path, target_runtime):
    payload = {
        "schema": CACHE_SCHEMA,
        "spec_sha": spec_sha,
        "mapping_sha": _file_sha256(mapping_path),
        "flow_sha": _file_sha256(flow_path),
        "driver": driver,
        "driver_sha": _file_sha256(driver_path),
        "opts": list(driver_opts or []),
        "timeout": str(timeout_s),
        "artifact_sha": _file_sha256(artifact_path),
        "runtime": target_runtime,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _cache_load(cache_dir, key):
    path = os.path.join(cache_dir, key + ".json")
    try:
        with open(path, encoding="utf-8-sig") as fh:
            entry = json.load(fh)
        if not isinstance(entry, dict) or entry.get("tool") != "ac-cache/1" \
                or entry.get("schema") != CACHE_SCHEMA or entry.get("key") != key:
            return None
        result = entry.get("result")
        evidence = entry.get("evidence")
        manifest = entry.get("evidence_sha256")
        if not isinstance(result, dict) or not isinstance(evidence, str) \
                or not isinstance(manifest, str) or not os.path.isdir(evidence):
            return None
        if not isinstance(result.get("evidence"), str) \
                or os.path.abspath(result["evidence"]) != os.path.abspath(evidence):
            return None
        if _evidence_manifest(evidence) != manifest:
            return None
        idx_path = os.path.join(evidence, "index.json")
        with open(idx_path, encoding="utf-8-sig") as fh:
            index = json.load(fh)
        if index_schema_errors(index):
            return None
        return result
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def _cache_store(cache_dir, key, result, evidence):
    if not evidence or not os.path.isdir(evidence):
        return
    try:
        os.makedirs(cache_dir, exist_ok=True)
        entry = {"tool": "ac-cache/1", "schema": CACHE_SCHEMA, "key": key,
                 "result": result, "evidence": os.path.abspath(evidence),
                 "evidence_sha256": _evidence_manifest(evidence)}
        target = os.path.join(cache_dir, key + ".json")
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(entry, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, target)
    except OSError:
        pass


def load_mapping(path):
    """Return (mapping, case_by_ac, errors)."""
    if not os.path.isfile(path):
        return None, {}, [f"mapping file not found: {path} (create it, or see --help)"]
    try:
        with open(path, encoding="utf-8-sig") as fh:
            mapping = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return None, {}, [f"cannot read mapping {path}: {exc}"]
    errors = []
    if not isinstance(mapping, dict) or mapping.get("tool") != "ac-mapping/1":
        errors.append("mapping tool must be \"ac-mapping/1\"")
    driver = mapping.get("driver") if isinstance(mapping, dict) else None
    if driver not in ("uitap", "webtap"):
        errors.append("mapping driver must be \"uitap\" or \"webtap\"")
    cases = mapping.get("cases") if isinstance(mapping, dict) else None
    if not isinstance(cases, list):
        errors.append("mapping cases must be a list")
        cases = []
    by_ac = {}
    base = os.path.dirname(os.path.abspath(path))
    for idx, case in enumerate(cases):
        where = f"cases[{idx}]"
        if not isinstance(case, dict):
            errors.append(f"{where}: case must be an object")
            continue
        ac = case.get("ac")
        kind = case.get("kind")
        if not isinstance(ac, str) or not re.match(r"^AC-\d+$", ac):
            errors.append(f"{where}: ac must look like AC-<n>")
            continue
        if ac in by_ac:
            errors.append(f"{where}: duplicate mapping for {ac}")
            continue
        if kind not in ("flow", "manual", "waived"):
            errors.append(f"{where} ({ac}): kind must be flow|manual|waived")
            continue
        if kind == "flow":
            flow = case.get("flow")
            if not isinstance(flow, str) or not flow:
                errors.append(f"{where} ({ac}): kind=flow needs a flow path")
                continue
            fpath = os.path.normpath(os.path.join(base, flow))
            if not os.path.isfile(fpath):
                errors.append(f"{where} ({ac}): flow file not found: {flow}")
                continue
            try:
                with open(fpath, encoding="utf-8-sig") as fh:
                    steps = json.load(fh)
                if not isinstance(steps, list) or not steps:
                    errors.append(f"{where} ({ac}): flow must be a non-empty JSON list")
                    continue
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"{where} ({ac}): flow unreadable: {exc}")
                continue
            case["_path"] = fpath
        else:
            if not str(case.get("reason") or "").strip():
                errors.append(f"{where} ({ac}): kind={kind} needs a reason")
                continue
            if kind == "waived" and not re.match(r"^D\d+$", str(case.get("waiver_decision") or "")):
                errors.append(f"{where} ({ac}): kind=waived needs waiver_decision D<n>")
                continue
        by_ac[ac] = case
    return mapping, by_ac, errors


def _fail2(msg, as_json=False):
    """Uniform exit-2 surface: ERROR on stderr, {"error": ...} on stdout
    when --json (parity with spec-diff.py envelopes)."""
    print(f"ERROR: {msg}", file=sys.stderr)
    if as_json:
        print(json.dumps({"error": msg}, ensure_ascii=False))
    return 2


def _num_list(value):
    return {x.strip() for x in (value or "").split(",") if x.strip()}


def _emit(payload, as_json, human_lines, verdict):
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for ln in human_lines:
            print(ln)
        print(f"result: {verdict}")
    return 0 if verdict.startswith("PASS") else 1


class PersistentDriver:
    """One serve process per run with strict one-shot fallback (D241/D249)."""
    TIMEOUT = object()

    def __init__(self, driver_path, cwd, driver_opts):
        self.driver_path = driver_path
        self.cwd = cwd
        self.driver_opts = list(driver_opts or [])
        self.proc = None

    def _start(self):
        cmd = [sys.executable, self.driver_path] + self.driver_opts + ["serve"]
        self.proc = subprocess.Popen(cmd, cwd=self.cwd, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, bufsize=1)

    def flow(self, flow_path, timeout_s):
        if self.proc is None or self.proc.poll() is not None:
            self.close()
            try:
                self._start()
            except OSError:
                return None
        try:
            self.proc.stdin.write(json.dumps({"argv": ["flow", flow_path]}) + "\n")
            self.proc.stdin.flush()
        except (OSError, ValueError):
            self.close()
            return None
        try:
            ready, _, _ = select.select([self.proc.stdout], [], [],
                                        float(timeout_s) if timeout_s else None)
        except (OSError, ValueError, TypeError):
            self.close()
            return None
        if not ready:
            self.close(kill=True)
            return self.TIMEOUT
        try:
            line = self.proc.stdout.readline()
        except OSError:
            self.close()
            return None
        if not line:
            self.close()
            return None
        try:
            resp = json.loads(line)
        except json.JSONDecodeError:
            self.close()
            return None
        if not isinstance(resp, dict) or not {"exit", "stdout", "stderr"} <= set(resp) \
                or not isinstance(resp.get("exit"), int) or isinstance(resp.get("exit"), bool) \
                or not isinstance(resp.get("stdout"), str) \
                or not isinstance(resp.get("stderr"), str):
            self.close()
            return None
        return (resp["exit"], resp.get("stdout") or "", resp.get("stderr") or "")

    def close(self, kill=False):
        p = self.proc
        self.proc = None
        if p is None:
            return
        try:
            if p.poll() is None:
                if kill:
                    p.kill()
                else:
                    try:
                        p.stdin.close()
                    except OSError:
                        pass
                    p.terminate()
            p.wait(timeout=5)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass


def _load_manifest_and_mapping(spec_dir, mapping_path):
    """Shared preflight for coverage and run_cases (D149)."""
    manifest, errors = parse_manifest(spec_dir)
    if manifest is None:
        return None, None, {}, errors
    mapping, by_ac, merrors = load_mapping(mapping_path)
    errors += [f"mapping: {e}" for e in merrors]
    known = {a["id"] for a in manifest["acceptance_criteria"]}
    for ac in sorted(set(by_ac) - known):
        errors.append(f"mapping: unknown AC id {ac} (not in spec §7)")
    return manifest, mapping, by_ac, errors


def coverage(spec_dir, mapping_path, allow_unmapped, strict, as_json):
    manifest, mapping, by_ac, errors = _load_manifest_and_mapping(spec_dir, mapping_path)
    if manifest is None:
        return _fail2(errors[0], as_json)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        if as_json:
            print(json.dumps({"error": "; ".join(errors)}, ensure_ascii=False))
        return 2
    rows = []
    unmapped = []
    for ac in manifest["acceptance_criteria"]:
        case = by_ac.get(ac["id"])
        if case is None:
            kind, detail, cov = "-", "-", "UNMAPPED"
            unmapped.append(ac["id"])
        elif case["kind"] == "flow":
            kind, detail, cov = "flow", case["flow"], "mapped"
        elif case["kind"] == "manual":
            kind, detail, cov = "manual", case["reason"], "declared-manual"
        else:
            kind, detail, cov = "waived", f"{case.get('waiver_decision')}: {case['reason']}", "waived"
        rows.append({"ac": ac["id"], "text": ac["text"], "decisions": ac["decisions"],
                     "kind": kind, "detail": detail, "coverage": cov})
    allowed = allow_unmapped if not strict else set()
    bad = [u for u in unmapped if u not in allowed]
    verdict = "PASS" if not bad else "FAIL"
    lines = ["| AC | Statement | Decisions | Kind | Flow / evidence | Coverage |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        dec = ",".join(f"D{d}" for d in r["decisions"]) or "-"
        lines.append(f"| {r['ac']} | {r['text']} | {dec} | {r['kind']} | {r['detail']} | {r['coverage']} |")
    for u in unmapped:
        if u in allowed:
            lines.append(f"WARN: {u} unmapped (allowed via --allow-unmapped)")
    suffix = f" ({len(bad)} unmapped of {len(rows)})" if bad else \
        f" ({len(rows)} ACs accounted)"
    payload = {"tool": "ac-runner/1", "mode": "coverage", "driver": mapping.get("driver"),
               "rows": rows, "unmapped": unmapped, "verdict": verdict}
    return _emit(payload, as_json, lines, verdict + suffix)


def run_cases(spec_dir, mapping_path, driver_path, driver_opts, timeout_s,
              allow_unmapped, manifest_pin, as_json, cache_dir=None,
              artifact_path=None, target_runtime=None):
    manifest, mapping, by_ac, errors = _load_manifest_and_mapping(spec_dir, mapping_path)
    if manifest is None:
        return _fail2(errors[0], as_json)
    if manifest_pin:
        try:
            with open(manifest_pin, encoding="utf-8-sig") as fh:
                pinned = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: cannot read --manifest {manifest_pin}: {exc}", file=sys.stderr)
            return 2
        if pinned.get("spec", {}).get("sha256") != manifest["spec"]["sha256"]:
            return _fail2("spec.md changed since the pinned manifest "
                          "(sha256 mismatch); re-run `manifest` and re-check the mapping",
                          as_json)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        if as_json:
            print(json.dumps({"error": "; ".join(errors)}, ensure_ascii=False))
        return 2
    driver = mapping["driver"]
    if driver_path is None:
        here = os.path.dirname(os.path.realpath(__file__))
        driver_path = os.path.join(here, f"{driver}.py")
    if not os.path.isfile(driver_path):
        print(f"ERROR: driver not found: {driver_path}", file=sys.stderr)
        return 2
    results = []
    cwd = os.path.dirname(os.path.abspath(mapping_path))
    server = PersistentDriver(driver_path, cwd, driver_opts)
    for ac in manifest["acceptance_criteria"]:
        case = by_ac.get(ac["id"])
        if case is None:
            verdict = "UNMAPPED" if ac["id"] not in allow_unmapped else "UNMAPPED-ALLOWED"
            results.append({"ac": ac["id"], "verdict": verdict, "driver": driver,
                            "flow": None, "steps": None, "evidence": None,
                            "error": None, "cached": False})
            continue
        if case["kind"] == "manual":
            results.append({"ac": ac["id"], "verdict": "MANUAL", "driver": driver,
                            "flow": None, "steps": None,
                            "evidence": case.get("reason"), "error": None,
                            "cached": False})
            continue
        if case["kind"] == "waived":
            results.append({"ac": ac["id"], "verdict": "WAIVED", "driver": driver,
                            "flow": None, "steps": None,
                            "evidence": f"{case.get('waiver_decision')}: {case.get('reason')}",
                            "error": None, "cached": False})
            continue
        cache_key = None
        if cache_dir:
            cache_key = _cache_key(manifest["spec"]["sha256"], mapping_path,
                                   case["_path"], driver, driver_path,
                                   driver_opts, timeout_s, artifact_path,
                                   target_runtime)
            cached = _cache_load(cache_dir, cache_key)
            if cached is not None:
                results.append(dict(cached, cached=True))
                continue
        resp = server.flow(case["_path"], timeout_s)
        if resp is PersistentDriver.TIMEOUT:
            resp = None
        if resp is not None:
            rc, out, err = resp
        else:
            cmd = [sys.executable, driver_path] + list(driver_opts) + ["flow", case["_path"]]
            try:
                proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                                      timeout=timeout_s, check=False)
                rc, out, err = proc.returncode, proc.stdout or "", proc.stderr or ""
            except subprocess.TimeoutExpired:
                results.append({"ac": ac["id"], "verdict": "ERROR", "driver": driver,
                                "flow": case["flow"], "steps": None, "evidence": None,
                                "error": f"timeout after {timeout_s}s", "cached": False})
                continue
        evidence = None
        m = re.search(r"\|\s*evidence:\s*(\S+)", out)
        if m:
            evidence = m.group(1)
            if not os.path.isabs(evidence):
                evidence = os.path.normpath(os.path.join(cwd, evidence))
        index = None
        if evidence and os.path.isfile(os.path.join(evidence, "index.json")):
            try:
                with open(os.path.join(evidence, "index.json"), encoding="utf-8-sig") as fh:
                    index = json.load(fh)
            except (OSError, json.JSONDecodeError):
                index = None
        idx_errs = index_schema_errors(index) if index is not None else ["index.json missing"]
        steps_txt = None
        if not idx_errs:
            steps_txt = f"{index.get('passed')}/{index.get('steps_total')}"
        if rc == 0 and not idx_errs and index.get("failed") == 0:
            verdict, error = "PASS", None
        elif rc == 1:
            failed_step = next((s for s in (index or {}).get("steps", [])
                                if isinstance(s, dict) and s.get("exit")), None)
            error = (f"step {failed_step.get('cmd')}: {failed_step.get('error')}"
                     if failed_step else "flow exited 1")
            verdict = "FAIL"
        elif rc == 0:
            verdict, error = "ERROR", ("exit 0 but no verifiable index.json (failed=0): "
                                       + "; ".join(idx_errs))
        else:
            verdict, error = "ERROR", f"driver exit {rc}: {(err or out).strip().splitlines()[:1]}"
        flow_result = {"ac": ac["id"], "verdict": verdict, "driver": driver,
                       "flow": case["flow"], "steps": steps_txt,
                       "evidence": evidence, "error": error, "cached": False}
        results.append(flow_result)
        if cache_key and verdict == "PASS":
            _cache_store(cache_dir, cache_key, flow_result, evidence)
    server.close()
    bad = [r for r in results if r["verdict"] in ("FAIL", "ERROR", "UNMAPPED")]
    verdict = "PASS" if not bad else "FAIL"
    executed = sum(1 for r in results if r["verdict"] in ("PASS", "FAIL", "ERROR"))
    npass = sum(1 for r in results if r["verdict"] == "PASS")
    nmanual = sum(1 for r in results if r["verdict"] == "MANUAL")
    nwaived = sum(1 for r in results if r["verdict"] == "WAIVED")
    lines = ["| AC | Verdict | Driver / flow | Steps | Evidence | Error |",
             "|---|---|---|---|---|---|"]
    for r in results:
        flow = r["flow"] or "-"
        lines.append(f"| {r['ac']} | {r['verdict']} | {driver} {flow} | {r['steps'] or '-'} "
                     f"| {r['evidence'] or '-'} | {r['error'] or '-'} |")
    # A PASS with zero executed flows is a declared-only result (every AC
    # manual or waived): say so, never print a bare PASS.
    label = "PASS-DECLARED" if verdict == "PASS" and executed == 0 else verdict
    suffix = (f" ({npass} pass, {nmanual} manual, {nwaived} waived, "
              f"{executed} executed of {len(results)})")
    payload = {"tool": "ac-runner/1", "mode": "run", "driver": driver,
               "results": results,
               "summary": {"pass": npass, "manual": nmanual, "waived": nwaived,
                           "executed": executed, "bad": [r["ac"] for r in bad]},
               "verdict": label if verdict == "PASS" else verdict}
    return _emit(payload, as_json, lines, label + suffix)


def selftest():
    checks = [0]
    failures = []

    def check(cond, label):
        checks[0] += 1
        if not cond:
            failures.append(label)

    spec_text = """# X — Normative Specification

| Status | FROZEN (revision 1) |

## 7. Acceptance Criteria

- AC-1. Offline launch succeeds. (D1)
- AC-2. Given a saved plant, when the app reopens,
  then the plant is still listed. (D2) (D5)

```
- AC-99. Fenced example must not parse. (D9)
```

## 8. Performance Targets

- PT-1. Launch under 2s. (D1)
"""
    with tempfile.TemporaryDirectory() as td:
        spec_dir = os.path.join(td, "spec")
        os.makedirs(spec_dir)
        with open(os.path.join(spec_dir, "spec.md"), "w", encoding="utf-8") as fh:
            fh.write(spec_text)
        manifest, errors = parse_manifest(spec_dir)
        check(not errors and manifest["counts"]["total"] == 2, "manifest parses 2 ACs")
        check([a["decisions"] for a in manifest["acceptance_criteria"]] == [[1], [2, 5]],
               "manifest decisions + continuation folding")
        # Duplicate / gap detection
        with open(os.path.join(spec_dir, "spec.md"), "w", encoding="utf-8") as fh:
            fh.write(spec_text.replace("AC-2.", "AC-3."))
        _m, errs = parse_manifest(spec_dir)
        check(any("sequential" in e for e in errs), "AC gap detected")
        with open(os.path.join(spec_dir, "spec.md"), "w", encoding="utf-8") as fh:
            fh.write(spec_text.replace("AC-2.", "AC-1."))
        _m, errs = parse_manifest(spec_dir)
        check(any("duplicate" in e for e in errs), "duplicate AC detected")
        with open(os.path.join(spec_dir, "spec.md"), "w", encoding="utf-8") as fh:
            fh.write(spec_text)

        # Fake driver: reads flow JSON, writes evidence/index.json, exits per step[0].
        fake = os.path.join(td, "fake_driver.py")
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write('''import json, os, sys
if len(sys.argv) > 1 and sys.argv[1] == "serve":
    open(".serve-used", "w").close()
    for line in sys.stdin:
        req = json.loads(line)
        flow_path = (req.get("argv") or ["", ""])[-1]
        steps = json.load(open(flow_path, encoding="utf-8"))
        code = int(steps[0].get("exit", 0)) if steps else 0
        root = os.path.join(os.getcwd(), "ev-fake-" + os.path.splitext(os.path.basename(flow_path))[0])
        os.makedirs(root, exist_ok=True)
        if not steps[0].get("noindex"):
            idx = {"passed": 0 if code else len(steps), "failed": 1 if code else 0,
                   "steps_total": len(steps),
                   "steps": [{"cmd": steps[0].get("cmd", "?"), "exit": code,
                              "error": "boom" if code else None}]}
            json.dump(idx, open(os.path.join(root, "index.json"), "w"))
        out = f"flow {'FAILED' if code else 'passed'} | evidence: {root}\\n"
        sys.stdout.write(json.dumps({"exit": code, "stdout": out, "stderr": ""}) + "\\n")
        sys.stdout.flush()
    sys.exit(0)
flow_path = sys.argv[-1]
steps = json.load(open(flow_path, encoding="utf-8"))
code = int(steps[0].get("exit", 0)) if steps else 0
root = os.path.join(os.getcwd(), "ev-fake-one-" + os.path.splitext(os.path.basename(flow_path))[0])
os.makedirs(root, exist_ok=True)
if not steps[0].get("noindex"):
    idx = {"passed": 0 if code else len(steps), "failed": 1 if code else 0,
           "steps_total": len(steps),
           "steps": [{"cmd": steps[0].get("cmd", "?"), "exit": code,
                      "error": "boom" if code else None}]}
    json.dump(idx, open(os.path.join(root, "index.json"), "w"))
print(f"flow {'FAILED' if code else 'passed'} | evidence: {root}")
sys.exit(code)
''')
        flows = os.path.join(spec_dir, "flows")
        os.makedirs(flows)
        for name, steps in (("ac1.json", [{"cmd": "goto", "exit": 0}]),
                            ("ac2.json", [{"cmd": "tap", "exit": 1}]),
                            ("ac2ok.json", [{"cmd": "tap", "exit": 0}])):
            with open(os.path.join(flows, name), "w", encoding="utf-8") as fh:
                json.dump(steps, fh)
        mapping = {"tool": "ac-mapping/1", "driver": "webtap", "cases": [
            {"ac": "AC-1", "kind": "flow", "flow": "flows/ac1.json"},
            {"ac": "AC-2", "kind": "flow", "flow": "flows/ac2.json"}]}
        mpath = os.path.join(spec_dir, "acceptance-flows.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(mapping, fh)
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = run_cases(spec_dir, mpath, fake, [], 30, set(), None, True)
        payload = json.loads(out.getvalue())
        verdicts = {r["ac"]: r["verdict"] for r in payload["results"]}
        check(rc == 1 and verdicts == {"AC-1": "PASS", "AC-2": "FAIL"},
               "run: pass+fail continue-across-cases, json mode")
        check(os.path.exists(os.path.join(spec_dir, ".serve-used")),
              "run: persistent serve process was used")
        check(os.path.isfile(os.path.join(spec_dir, "ev-fake-ac1", "index.json"))
              and os.path.isfile(os.path.join(spec_dir, "ev-fake-ac2", "index.json")),
              "run: persistent flows keep separate evidence dirs")
        # Contract: serve failure falls back to one-shot for the same flow (D249).
        fake_fail = os.path.join(td, "fake_fail.py")
        with open(fake_fail, "w", encoding="utf-8") as fh:
            fh.write('''import json, os, sys
if len(sys.argv) > 1 and sys.argv[1] == "serve":
    open(".fallback-tried", "w").close()
    sys.stdout.write('{"bad": true}\\n')
    sys.stdout.flush()
    for _line in sys.stdin:
        pass
    sys.exit(0)
flow_path = sys.argv[-1]
steps = json.load(open(flow_path, encoding="utf-8"))
root = os.path.join(os.getcwd(), "ev-one-" + os.path.splitext(os.path.basename(flow_path))[0])
os.makedirs(root, exist_ok=True)
idx = {"passed": len(steps), "failed": 0, "steps_total": len(steps),
       "steps": [{"cmd": "goto", "exit": 0}]}
json.dump(idx, open(os.path.join(root, "index.json"), "w"))
print(f"flow passed | evidence: {root}")
sys.exit(0)
''')
        mfb = os.path.join(spec_dir, "acceptance-flows-fb.json")
        with open(mfb, "w", encoding="utf-8") as fh:
            json.dump({"tool": "ac-mapping/1", "driver": "webtap", "cases": [
                {"ac": "AC-1", "kind": "flow", "flow": "flows/ac1.json"},
                {"ac": "AC-2", "kind": "manual", "reason": "x"}]}, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_fb = run_cases(spec_dir, mfb, fake_fail, [], 30, set(), None, True)
        pfb = json.loads(out.getvalue())
        check(rc_fb == 0 and pfb["results"][0]["verdict"] == "PASS"
              and os.path.exists(os.path.join(spec_dir, ".fallback-tried"))
              and os.path.isfile(os.path.join(spec_dir, "ev-one-ac1", "index.json")),
              "run: malformed serve response falls back to one-shot same flow")
        # Contract: content-addressed flow cache with stale/corrupt fallback (D257/D264/D265).
        cflow = os.path.join(flows, "ac_cache.json")
        with open(cflow, "w", encoding="utf-8") as fh:
            json.dump([{"cmd": "goto", "exit": 0}], fh)
        mc = os.path.join(spec_dir, "acceptance-flows-cache.json")
        with open(mc, "w", encoding="utf-8") as fh:
            json.dump({"tool": "ac-mapping/1", "driver": "webtap", "cases": [
                {"ac": "AC-1", "kind": "flow", "flow": "flows/ac_cache.json"},
                {"ac": "AC-2", "kind": "manual", "reason": "x"}]}, fh)
        art = os.path.join(td, "app.bin")
        open(art, "wb").write(b"artifact-v1")
        cdir = os.path.join(td, "cache")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_c1 = run_cases(spec_dir, mc, fake, [], 30, set(), None, True,
                              cdir, art, "emu-1")
        p1 = json.loads(out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_c2 = run_cases(spec_dir, mc, fake, [], 30, set(), None, True,
                              cdir, art, "emu-1")
        p2 = json.loads(out.getvalue())
        check(rc_c1 == 0 and rc_c2 == 0 and p1["results"][0]["cached"] is False
              and p2["results"][0]["cached"] is True,
              "run: cache miss then hit marks cached true/false")
        with open(cflow, "w", encoding="utf-8") as fh:
            json.dump([{"cmd": "tap", "exit": 0}], fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_c3 = run_cases(spec_dir, mc, fake, [], 30, set(), None, True,
                              cdir, art, "emu-1")
        p3 = json.loads(out.getvalue())
        check(rc_c3 == 0 and p3["results"][0]["cached"] is False,
              "run: flow change invalidates cache")
        cache_files = [os.path.join(cdir, n) for n in os.listdir(cdir)]
        for cf in cache_files:
            with open(cf, "w", encoding="utf-8") as fh:
                fh.write("{corrupt")
        hang = os.path.join(td, "hang_driver.py")
        with open(hang, "w", encoding="utf-8") as fh:
            fh.write('''import json, os, sys, time
if len(sys.argv) > 1 and sys.argv[1] == "serve":
    time.sleep(5)
    sys.exit(0)
flow_path = sys.argv[-1]
root = os.path.join(os.getcwd(), "ev-hang")
os.makedirs(root, exist_ok=True)
json.dump({"passed": 1, "failed": 0, "steps_total": 1, "steps": [{}]},
          open(os.path.join(root, "index.json"), "w"))
print(f"flow passed | evidence: {root}")
sys.exit(0)
''')
        mh = os.path.join(spec_dir, "acceptance-flows-hang.json")
        with open(mh, "w", encoding="utf-8") as fh:
            json.dump({"tool": "ac-mapping/1", "driver": "webtap", "cases": [
                {"ac": "AC-1", "kind": "flow", "flow": "flows/ac_cache.json"},
                {"ac": "AC-2", "kind": "manual", "reason": "x"}]}, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_h = run_cases(spec_dir, mh, hang, [], 0.3, set(), None, True)
        ph = json.loads(out.getvalue())
        check(rc_h == 0 and ph["results"][0]["verdict"] == "PASS"
              and ph["results"][0]["cached"] is False,
              "run: serve timeout falls back to one-shot same flow")
        with contextlib.redirect_stderr(io.StringIO()):
            c_err1 = main(["run", spec_dir, "--cache-dir", cdir])
            c_err2 = main(["run", spec_dir, "--cache-dir", cdir, "--artifact", art])
        check(c_err1 == 2 and c_err2 == 2,
              "run: cache-dir requires artifact and target-runtime")
        # Contract: one schema constant round-trips an emitted receipt through validation (D212).
        _receipt_ok = {"passed": 1, "failed": 0, "steps_total": 1, "steps": [{}]}
        check(index_schema_errors(_receipt_ok) == [],
              "index schema accepts an emitted receipt")
        _receipt_bad = {"passed": 1, "failed": 0, "steps_total": 1}
        check(bool(index_schema_errors(_receipt_bad)),
              "index schema rejects a receipt missing steps")
        check(bool(index_schema_errors({"passed": -1, "failed": 0, "steps_total": 1, "steps": []}))
              and bool(index_schema_errors({"passed": 2, "failed": 1, "steps_total": 2, "steps": [{}, {}, {}]})),
              "index schema rejects negative or over-sum counts")
        # No-index fake -> ERROR, not PASS
        with open(os.path.join(flows, "ac2.json"), "w", encoding="utf-8") as fh:
            json.dump([{"cmd": "tap", "exit": 0, "noindex": True}], fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = run_cases(spec_dir, mpath, fake, [], 30, set(), None, True)
        payload = json.loads(out.getvalue())
        verdicts = {r["ac"]: r["verdict"] for r in payload["results"]}
        check(verdicts.get("AC-2") == "ERROR", "run: exit0 without index is ERROR")
        # Back to passing flow; coverage + manifest pin
        with open(os.path.join(flows, "ac2.json"), "w", encoding="utf-8") as fh:
            json.dump([{"cmd": "tap", "exit": 0}], fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_c = coverage(spec_dir, mpath, set(), False, True)
        check(rc_c == 0 and json.loads(out.getvalue())["verdict"] == "PASS",
               "coverage PASS when all ACs mapped")
        mfile = os.path.join(td, "manifest.json")
        with open(mfile, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_r = run_cases(spec_dir, mpath, fake, [], 30, set(), mfile, True)
        check(rc_r == 0, "run PASS with manifest pin")
        # Manual/waived + unmapped handling
        mapping2 = {"tool": "ac-mapping/1", "driver": "webtap", "cases": [
            {"ac": "AC-1", "kind": "manual", "reason": "human beta gate"}]}
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(mapping2, fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_u = coverage(spec_dir, mpath, set(), False, True)
        check(rc_u == 1, "coverage FAIL on unmapped AC-2")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc_u2 = coverage(spec_dir, mpath, {"AC-2"}, False, True)
        check(rc_u2 == 0, "coverage allow-unmapped passes")
        # run: declared-only (no flow executed) never prints a bare PASS
        mapping4 = {"tool": "ac-mapping/1", "driver": "webtap", "cases": [
            {"ac": "AC-1", "kind": "manual", "reason": "human beta gate"},
            {"ac": "AC-2", "kind": "waived", "waiver_decision": "D1", "reason": "deferred"}]}
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(mapping4, fh)
        outs = []
        for as_json in (True, False):
            outs.append(io.StringIO())
            with contextlib.redirect_stdout(outs[-1]):
                rc_d = run_cases(spec_dir, mpath, fake, [], 30, set(), None, as_json)
        _sum = json.loads(outs[0].getvalue())["summary"]
        check(rc_d == 0 and _sum["executed"] == 0 and _sum["manual"] == 1
               and _sum["waived"] == 1,
               "run: declared-only summary splits manual/waived with zero executed")
        check("PASS-DECLARED" in outs[1].getvalue()
               and "result: PASS " not in outs[1].getvalue(),
               "run: zero executed prints PASS-DECLARED, not a bare PASS")
        # Schema errors exit 2 (unknown AC in mapping)
        mapping3 = {"tool": "ac-mapping/1", "driver": "webtap", "cases": [
            {"ac": "AC-9", "kind": "manual", "reason": "x"}]}
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(mapping3, fh)
        with contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            rc_e = coverage(spec_dir, mpath, set(), False, False)
        check(rc_e == 2, "unknown AC in mapping exits 2")
    with contextlib.redirect_stderr(io.StringIO()):
        check(main(["run", "spec-dir", "--strict"]) == 2, "run rejects --strict")
        check(main(["manifest", "spec-dir", "--allow-unmapped", "AC-1"]) == 2,
               "manifest rejects --allow-unmapped")
    if failures:
        for f in failures:
            print(f"selftest FAILED: {f}", file=sys.stderr)
        raise AssertionError(f"{len(failures)} ac-runner selftest failure(s)")
    print(f"selftest ok ({checks[0]} checks)")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    mode, rest = argv[0], argv[1:]
    if mode in ("selftest", "--selftest"):
        if rest:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        try:
            selftest()
        except AssertionError as exc:
            print(f"ERROR: selftest failed: {exc}", file=sys.stderr)
            return 2
        return 0
    if mode not in ("manifest", "coverage", "run"):
        print(__doc__, file=sys.stderr)
        return 2
    if "-h" in rest or "--help" in rest:
        print(__doc__)
        return 0
    # Accept --flag=value for value flags (parity with spec-diff.py).
    _expanded = []
    for _tok in rest:
        _eq = _tok.find("=")
        if _tok.startswith("--") and _eq > 2:
            _expanded += [_tok[:_eq], _tok[_eq + 1:]]
        else:
            _expanded.append(_tok)
    rest = _expanded
    as_json = "--json" in rest
    strict = "--strict" in rest
    if mode == "run" and strict:
        print("ERROR: --strict applies to coverage only", file=sys.stderr)
        return 2
    if mode == "manifest" and any(
            a == "--allow-unmapped" or a.startswith("--allow-unmapped=") for a in rest):
        print("ERROR: --allow-unmapped applies to coverage/run only", file=sys.stderr)
        return 2
    spec_dir = "spec"
    mapping = None
    driver_path = None
    driver_opts = []
    timeout_s = 300
    allow_unmapped = set()
    manifest_pin = None
    cache_dir = None
    artifact_path = None
    target_runtime = None
    positional = []
    i = 0
    VALUE_FLAGS = {"--mapping": "mapping", "--driver-path": "driver_path",
                   "--driver-opt": "driver_opts", "--timeout-s": "timeout_s",
                   "--allow-unmapped": "allow_unmapped", "--manifest": "manifest_pin",
                   "--cache-dir": "cache_dir", "--artifact": "artifact_path",
                   "--target-runtime": "target_runtime"}
    try:
        while i < len(rest):
            a = rest[i]
            if a in ("--json", "--strict"):
                i += 1
                continue
            if a in VALUE_FLAGS and i + 1 >= len(rest):
                print(f"ERROR: {a} needs a value", file=sys.stderr)
                return 2
            if a in VALUE_FLAGS:
                v = rest[i + 1]
                i += 2
                key = VALUE_FLAGS[a]
                if key == "mapping":
                    mapping = v
                elif key == "driver_path":
                    driver_path = v
                elif key == "driver_opts":
                    driver_opts.append(v)
                elif key == "timeout_s":
                    timeout_s = int(v)
                elif key == "allow_unmapped":
                    allow_unmapped = _num_list(v)
                elif key == "manifest_pin":
                    manifest_pin = v
                elif key == "cache_dir":
                    cache_dir = v
                elif key == "artifact_path":
                    artifact_path = v
                elif key == "target_runtime":
                    target_runtime = v
            elif a.startswith("--"):
                print(f"ERROR: unknown option {a}", file=sys.stderr)
                return 2
            else:
                positional.append(a)
                i += 1
    except ValueError:
        print("ERROR: --timeout-s must be an integer", file=sys.stderr)
        return 2
    if len(positional) > 1:
        print("ERROR: unexpected extra argument", file=sys.stderr)
        return 2
    if positional:
        spec_dir = positional[0]
    if mode != "run" and (cache_dir or artifact_path or target_runtime):
        print("ERROR: --cache-dir/--artifact/--target-runtime apply to run only",
              file=sys.stderr)
        return 2
    if cache_dir:
        if not artifact_path or not target_runtime:
            print("ERROR: --cache-dir requires --artifact FILE and --target-runtime STR",
                  file=sys.stderr)
            return 2
        if not os.path.isfile(artifact_path):
            print(f"ERROR: --artifact not found: {artifact_path}", file=sys.stderr)
            return 2
    if mapping is None:
        mapping = os.path.join(spec_dir, "acceptance-flows.json")
    if mode == "manifest":
        manifest, errors = parse_manifest(spec_dir)
        if manifest is None:
            return _fail2(errors[0], as_json)
        if errors:
            for e in errors:
                print(f"ERROR: {e}", file=sys.stderr)
            return 2
        if as_json:
            print(json.dumps(manifest, ensure_ascii=False, indent=2))
        else:
            for ac in manifest["acceptance_criteria"]:
                dec = ",".join(f"D{d}" for d in ac["decisions"]) or "-"
                print(f"{ac['id']} (line {ac['line']}, {dec}): {ac['text']}")
            print(f"result: PASS ({manifest['counts']['total']} ACs, "
                  f"spec sha256 {manifest['spec']['sha256'][:12]})")
        return 0
    if mode == "coverage":
        return coverage(spec_dir, mapping, allow_unmapped, strict, as_json)
    return run_cases(spec_dir, mapping, driver_path, driver_opts, timeout_s,
                     allow_unmapped, manifest_pin, as_json, cache_dir,
                     artifact_path, target_runtime)


if __name__ == "__main__":
    sys.exit(main())
