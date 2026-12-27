#!/usr/bin/env python3
"""scope-check.py: enforce declared write scopes for parallel build (TAM).

Usage: scope-check.py PARTITION.json --diff-paths FILE [--receipt FILE] [--json]
       scope-check.py PARTITION.json --path P [--path P ...] [--receipt FILE]
       scope-check.py PARTITION.json --preflight [--root DIR] [--receipt FILE]
       scope-check.py selftest

PARTITION.json (tam-partition/1):
  {"tool": "tam-partition/1", "lane": "brownfield-extension",
   "subagents": [{"id": "A", "module": "spec tools",
                  "write_scope": ["scripts/gate-check.py", "scripts/spec-diff.py"],
                  "interfaces": ["references/gate-matrix.json",
                                 "scripts/spec-diff.py::parse_spec"]}]}

Every diff path must fall inside exactly one subagent's write scope. A path
outside every scope, or inside two scopes, is a violation. Globs are
path-aware: ** crosses directories, * does not cross /.
--preflight checks every listed interface file exists under --root (default
.) and every `path::Symbol` names a symbol present in that file, before
parallel workers start.

The receipt records the lane, the checked paths, their owners, and the
violations. Exit codes: 0 pass, 1 violation, 2 usage/schema error.
"""
import json
import os
import re
import sys


def _private_open(path):
    """Owner-only receipt file (0600), failing closed (S7/V2-04)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.chmod(path, 0o600)
    except OSError:
        os.close(fd)
        raise
    return os.fdopen(fd, "w", encoding="utf-8")


def norm(path):
    p = str(path).strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _glob_re(pattern):
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def parse_partition(data):
    if not isinstance(data, dict):
        raise ValueError("partition must be a JSON object")
    if data.get("tool") != "tam-partition/1":
        raise ValueError('partition tool must be "tam-partition/1"')
    if not str(data.get("lane") or "").strip():
        raise ValueError("partition lane must be a non-empty string")
    subs = data.get("subagents")
    if not isinstance(subs, list) or not subs:
        raise ValueError("partition subagents must be a non-empty list")
    seen = set()
    out = []
    for i, sa in enumerate(subs):
        if not isinstance(sa, dict):
            raise ValueError(f"subagents[{i}] must be an object")
        sid = str(sa.get("id") or "").strip()
        if not sid:
            raise ValueError(f"subagents[{i}] needs an id")
        if sid in seen:
            raise ValueError(f"duplicate subagent id {sid!r}")
        seen.add(sid)
        scope = sa.get("write_scope")
        if not isinstance(scope, list) or not scope \
                or not all(isinstance(g, str) and g.strip() for g in scope):
            raise ValueError(
                f"subagents[{i}] write_scope must be a non-empty list of globs")
        ifaces = sa.get("interfaces", [])
        if not isinstance(ifaces, list) \
                or not all(isinstance(x, str) and x.strip() for x in ifaces):
            raise ValueError(
                f"subagents[{i}] interfaces must be a list of path or path::Symbol strings")
        out.append({"id": sid, "module": str(sa.get("module") or ""),
                    "write_scope": [norm(g) for g in scope],
                    "interfaces": [x.strip() for x in ifaces],
                    "patterns": [_glob_re(norm(g)) for g in scope]})
    return data, out


def load_partition(path):
    with open(path, encoding="utf-8-sig") as fh:
        return parse_partition(json.load(fh))


def check_paths(partition, subagents, paths, diff_label):
    results, violations = [], []
    for raw in paths:
        p = norm(raw)
        if not p:
            continue
        owners = [sa["id"] for sa in subagents
                  if any(pat.match(p) for pat in sa["patterns"])]
        results.append({"path": p, "owners": owners})
        if not owners:
            violations.append({"path": p,
                               "reason": "outside every declared write scope"})
        elif len(owners) > 1:
            violations.append({"path": p,
                               "reason": "ambiguous owner: " + ", ".join(owners)})
    return {"tool": "scope-check/1", "lane": partition.get("lane"),
            "diff": diff_label, "checked": len(results),
            "results": results, "violations": violations,
            "verdict": "PASS" if not violations else "FAIL"}


def check_interfaces(partition, subagents, root):
    """Preflight every consumed interface file and named symbol before fan-out (D206)."""
    results, violations = [], []
    for sa in subagents:
        for entry in sa.get("interfaces", []):
            path, sep, symbol = entry.partition("::")
            path, symbol = path.strip(), symbol.strip()
            full = os.path.join(root, path)
            ok, reason = True, None
            if not os.path.isfile(full):
                ok, reason = False, "interface file missing"
            elif sep and symbol:
                try:
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        body = fh.read()
                except OSError:
                    body = ""
                if not re.search(r"\b" + re.escape(symbol) + r"\b", body):
                    ok, reason = False, f"interface symbol {symbol!r} not found"
            results.append({"subagent": sa["id"], "interface": entry, "ok": ok})
            if not ok:
                violations.append({"path": entry, "reason": reason})
    return {"tool": "scope-check/1", "mode": "preflight", "lane": partition.get("lane"),
            "root": root, "checked": len(results), "results": results,
            "violations": violations, "verdict": "PASS" if not violations else "FAIL"}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("selftest", "--selftest"):
        if len(argv) > 1:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        try:
            selftest()
        except AssertionError as exc:
            print(f"ERROR: selftest failed: {exc}", file=sys.stderr)
            return 2
        return 0
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    partition_path = None
    diff_paths = None
    paths = []
    receipt_path = None
    as_json = False
    preflight = False
    root_arg = "."
    i = 0
    VALUE_FLAGS = {"--diff-paths": "diff", "--path": "path", "--receipt": "receipt",
                   "--root": "root"}
    try:
        while i < len(argv):
            a = argv[i]
            key, eq, val = a.partition("=")
            if a in ("--json",):
                as_json = True
                i += 1
            elif a == "--preflight":
                preflight = True
                i += 1
            elif key in VALUE_FLAGS:
                if eq:
                    v = val
                    i += 1
                elif i + 1 < len(argv):
                    v = argv[i + 1]
                    i += 2
                else:
                    raise ValueError(f"{key} needs a value")
                kind = VALUE_FLAGS[key]
                if kind == "diff":
                    diff_paths = v
                elif kind == "path":
                    paths.append(v)
                elif kind == "root":
                    root_arg = v
                else:
                    receipt_path = v
            elif a.startswith("-"):
                raise ValueError(f"unknown option {a}")
            elif partition_path is None:
                partition_path = a
                i += 1
            else:
                raise ValueError(f"unexpected extra argument {a!r}")
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if partition_path is None:
        print("ERROR: pass PARTITION.json (see --help)", file=sys.stderr)
        return 2
    if preflight and (diff_paths or paths):
        print("ERROR: --preflight cannot be combined with --diff-paths/--path",
              file=sys.stderr)
        return 2
    if diff_paths:
        try:
            with open(diff_paths, encoding="utf-8") as fh:
                paths += [ln.strip() for ln in fh if ln.strip()]
        except OSError as exc:
            print(f"ERROR: cannot read diff paths: {exc}", file=sys.stderr)
            return 2
    if not preflight and not paths:
        print("ERROR: pass --diff-paths FILE, --path P or --preflight", file=sys.stderr)
        return 2
    try:
        partition, subs = load_partition(partition_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if preflight:
        receipt = check_interfaces(partition, subs, root_arg)
    else:
        receipt = check_paths(partition, subs, paths, diff_paths or "(inline --path)")
    if receipt_path:
        try:
            parent = os.path.dirname(receipt_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with _private_open(receipt_path) as fh:
                json.dump(receipt, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            print(f"ERROR: cannot write receipt: {exc}", file=sys.stderr)
            return 2
    if as_json:
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
    elif preflight:
        print(f"scope-check preflight: {receipt['checked']} interface(s), "
              f"lane {receipt['lane'] or '?'}, root {receipt['root']}")
        for r in receipt["results"]:
            print(f"  {'ok' if r['ok'] else 'BAD'} {r['subagent']}: {r['interface']}")
        for v in receipt["violations"]:
            print(f"VIOLATION {v['path']}: {v['reason']}")
        print(f"result: {receipt['verdict']}")
    else:
        print(f"scope-check: {receipt['checked']} path(s), "
              f"lane {receipt['lane'] or '?'}")
        for r in receipt["results"]:
            mark = "ok" if len(r["owners"]) == 1 else "BAD"
            print(f"  {mark} {r['path']} -> {', '.join(r['owners']) or '-'}")
        for v in receipt["violations"]:
            print(f"VIOLATION {v['path']}: {v['reason']}")
        print(f"result: {receipt['verdict']}")
    return 0 if receipt["verdict"] == "PASS" else 1


def selftest():
    checks = 0

    def check(cond, label):
        nonlocal checks
        if not cond:
            raise AssertionError(f"selftest failed: {label}")
        checks += 1

    check(_glob_re("src/**").match("src/a/b.py") is not None, "** crosses dirs")
    check(_glob_re("src/*").match("src/a.py") is not None, "single * matches a file")
    check(_glob_re("src/*").match("src/a/b.py") is None, "single * does not cross /")
    check(_glob_re("a/?.py").match("a/x.py") is not None, "? matches one char")
    check(norm("./a/b") == "a/b" and norm("/a") == "a", "path normalization")

    import contextlib
    import io
    import tempfile
    part = {"tool": "tam-partition/1", "lane": "brownfield-extension",
            "subagents": [
                {"id": "A", "write_scope": ["scripts/a*.py", "tests/a*"]},
                {"id": "B", "write_scope": ["scripts/b*"]}]}
    with tempfile.TemporaryDirectory() as td:
        pp = os.path.join(td, "p.json")
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part, fh)
        partition, subs = load_partition(pp)
        rec = check_paths(partition, subs, ["scripts/a1.py", "tests/a_smoke.py"], "inline")
        check(rec["verdict"] == "PASS" and rec["checked"] == 2, "in-scope paths pass")
        rec = check_paths(partition, subs, ["scripts/a1.py", "docs/x.md"], "inline")
        check(rec["verdict"] == "FAIL" and rec["violations"][0]["path"] == "docs/x.md",
               "out-of-scope path violates")
        part2 = {"tool": "tam-partition/1", "lane": "x", "subagents": [
            {"id": "A", "write_scope": ["src/**"]},
            {"id": "B", "write_scope": ["src/b/**"]}]}
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part2, fh)
        _p2, _s2 = load_partition(pp)
        rec = check_paths(_p2, _s2, ["src/b/x.py"], "inline")
        check(rec["verdict"] == "FAIL" and "ambiguous" in rec["violations"][0]["reason"],
               "overlapping scopes violate")
        for bad in ({"tool": "x", "subagents": []},
                    {"tool": "tam-partition/1"},
                    {"tool": "tam-partition/1", "lane": "x"},  # no lane on this one below
                    {"tool": "tam-partition/1", "subagents": [{"id": "A", "write_scope": ["a"]}]},
                    {"tool": "tam-partition/1",
                     "subagents": [{"id": "", "write_scope": ["a"]}]},
                    {"tool": "tam-partition/1",
                     "subagents": [{"id": "A", "write_scope": []}]},
                    {"tool": "tam-partition/1",
                     "subagents": [{"id": "A", "write_scope": ["a"]},
                                   {"id": "A", "write_scope": ["b"]}]}):
            with open(pp, "w", encoding="utf-8") as fh:
                json.dump(bad, fh)
            try:
                load_partition(pp)
                check(False, f"bad partition rejected: {bad}")
            except ValueError:
                check(True, "bad partition rejected")
        # Contract: preflight verifies interface files and named symbols (D206).
        os.makedirs(os.path.join(td, "src"), exist_ok=True)
        with open(os.path.join(td, "src", "a.py"), "w", encoding="utf-8") as fh:
            fh.write("class Foo:\n    pass\n")
        part3 = {"tool": "tam-partition/1", "lane": "x", "subagents": [
            {"id": "A", "write_scope": ["src/**"],
             "interfaces": ["src/a.py::Foo", "src/a.py"]},
            {"id": "B", "write_scope": ["docs/**"], "interfaces": []}]}
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part3, fh)
        _p3, _s3 = load_partition(pp)
        rec = check_interfaces(_p3, _s3, td)
        check(rec["verdict"] == "PASS" and rec["checked"] == 2,
              "preflight passes present file and symbol")
        check(rec["verdict"] == "PASS" and any(s["id"] == "B" for s in _s3),
              "preflight allows a subagent with no interfaces")
        part4 = {"tool": "tam-partition/1", "lane": "x", "subagents": [
            {"id": "A", "write_scope": ["src/**"],
             "interfaces": ["src/a.py::Missing", "src/missing.py"]}]}
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part4, fh)
        _p4, _s4 = load_partition(pp)
        rec = check_interfaces(_p4, _s4, td)
        check(rec["verdict"] == "FAIL" and len(rec["violations"]) == 2,
              "preflight fails missing symbol and file")
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part3, fh)
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            rc_pf = main([pp, "--preflight", "--root", td])
            rc_mix = main([pp, "--preflight", "--path", "src/a.py"])
        check(rc_pf == 0 and rc_mix == 2, "preflight CLI pass and flag conflict")
        # CLI: receipt written, exit code follows the verdict
        with open(pp, "w", encoding="utf-8") as fh:
            json.dump(part, fh)
        dp = os.path.join(td, "paths.txt")
        with open(dp, "w", encoding="utf-8") as fh:
            fh.write("scripts/a1.py\ntests/a_smoke.py\n")
        rp = os.path.join(td, "ev", "receipt.json")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main([pp, "--diff-paths", dp, "--receipt", rp])
        check(rc == 0 and os.path.isfile(rp)
               and json.load(open(rp, encoding="utf-8"))["verdict"] == "PASS",
               "CLI pass writes receipt")
        with open(dp, "w", encoding="utf-8") as fh:
            fh.write("scripts/zzz.py\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = main([pp, "--path", "scripts/zzz.py", "--json"])
        check(rc == 1 and json.loads(out.getvalue())["violations"][0]["path"]
               == "scripts/zzz.py", "CLI violation exits 1 with JSON")
        with contextlib.redirect_stderr(io.StringIO()):
            check(main([pp]) == 2, "missing paths is a usage error")
            check(main(["selftest", "extra"]) == 2, "selftest extra arg is a usage error")
    print(f"selftest ok ({checks} checks)")


if __name__ == "__main__":
    sys.exit(main())
