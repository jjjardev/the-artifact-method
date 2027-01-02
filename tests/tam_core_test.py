#!/usr/bin/env python3
"""Tests for TAM vNext Phase 1: config, parser, check, context, merge."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAM = ROOT / "scripts" / "tam.py"
sys.path.insert(0, str(ROOT / "scripts"))
from tamlib import spec  # noqa: E402
from tamlib.config import parse_toml  # noqa: E402
from tamlib.merge import MergeError, merge_change  # noqa: E402
from tamlib import merge as merge_mod  # noqa: E402

checks = 0
failures = []
_counter = [0]

DEFAULT_CONFIG = """[project]
name = "demo"

[commands]
test = "python3 -m unittest -q"
release = "python3 -c pass"

[tests]
runner = "unittest"
"""


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def rule(rid, text, evidence):
    return f"- [{rid}] {text}\n  check: {evidence}\n"


def new_project(td, core=None, features=None, decisions=None, config=None,
                files=None, changes=None, history=None, flows=None):
    _counter[0] += 1
    root = Path(td) / f"p{_counter[0]}"
    root.mkdir(parents=True)
    write(root, "tam.toml", DEFAULT_CONFIG if config is None else config)
    if core is None:
        core = ("# Core\n\n"
                + rule("core.offline", "The app works offline.",
                       "test tests/test_core.py"))
    write(root, "spec/core.md", core)
    if decisions is None:
        decisions = "# Decisions\n\n- [dec.offline] Offline is the default.\n"
    write(root, "spec/decisions.md", decisions)
    if features is None:
        features = {
            "reader": ("# Feature: reader\n\n"
                       + rule("reader.back", "Back closes the book and clears the session.",
                              "test tests/test_reader.py")),
        }
    for name, text in features.items():
        write(root, f"spec/features/{name}.md", text)
    for rel, text in {
        "tests/test_core.py": "def test_core():\n    pass\n",
        "tests/test_reader.py": "def test_reader():\n    pass\n",
    }.items():
        write(root, rel, text)
    for rel, text in (files or {}).items():
        write(root, rel, text)
    for name, text in (flows or {}).items():
        write(root, f"spec/flows/{name}", text)
    for name, text in (history or {}).items():
        write(root, f"spec/history/{name}", text)
    base_hash = spec.compute_live_hash(root)
    for cid, text in (changes or {}).items():
        write(root, f"spec/changes/{cid}.md", text.replace("{BASE}", base_hash))
    return root


def run_tam(root, *args):
    return subprocess.run([sys.executable, str(TAM), *args], cwd=root,
                          capture_output=True, text=True, check=False)


def out_of(proc):
    return proc.stdout + proc.stderr


def delta(cid="add-notes", tier="normal", extra="", added="", modified="",
          removed="", why="Add notes because users asked.", risk="Low.",
          tier_sec="Normal.", oos="No sync.", sections=None):
    header = [f"# Change: {cid}", f"change: {cid}", f"tier: {tier}",
              "owner: owner"]
    if tier in ("normal", "careful"):
        header += ["user: reader", "outcome: notes survive reload",
                   "stop: notes lost", "riskiest_unknown: storage quota",
                   "test_author: reviewer"]
    if "base:" not in extra:
        header.append("base: {BASE}")
    if extra:
        header.append(extra)
    secs = {"Why": why, "Tier": tier_sec, "Risk": risk, "ADDED": added,
            "MODIFIED": modified, "REMOVED": removed, "Out of scope": oos}
    if sections is not None:
        secs = sections
    body = "\n".join(header)
    for name, value in secs.items():
        body += f"\n\n## {name}\n{value}"
    return body + "\n"


def main():
    with tempfile.TemporaryDirectory() as td:
        root = new_project(td)
        p = run_tam(root, "check")
        check(p.returncode == 0 and "tam check: ok" in p.stdout, "valid project passes check")

        p = run_tam(root, "--help")
        check(p.returncode == 0 and "tam" in p.stdout, "--help exits 0")
        p = run_tam(root)
        check(p.returncode == 2, "no subcommand exits 2")
        p = run_tam(root, "bogus")
        check(p.returncode == 2, "unknown subcommand exits 2")

        empty = Path(td) / "empty-missing"
        empty.mkdir()
        p = run_tam(empty)
        check(p.returncode == 2, "missing subcommand exits 2")

    with tempfile.TemporaryDirectory() as td:
        parsed = parse_toml(
            "[project]\nname = \"x\"\n\n[flows]\ndriver_options = [\n  \"--one\",\n  \"--two\",\n]\n")
        check(parsed["flows"]["driver_options"] == ["--one", "--two"],
              "multiline array parses")
        check("comment" not in str(parse_toml("[project]\nname = \"x\" # comment\n")),
              "inline comment stripped")

        bad_configs = [
            ("unknown key", DEFAULT_CONFIG + "\n[budgets]\nwat = 1\n"),
            ("bad driver", DEFAULT_CONFIG + "\n[flows]\ndriver = \"selenium\"\n"),
            ("bad syntax", "[project]\nname = \"unterminated\n"),
            ("bad metrics path", DEFAULT_CONFIG + "\n[metrics]\nfile = \"../x\"\n"),
            ("bad budget type", DEFAULT_CONFIG + "\n[budgets]\ncore_words = \"many\"\n"),
            ("bad risk flag", DEFAULT_CONFIG + "\n[risk]\nflags = [\"galaxy\"]\n"),
        ]
        for label, cfg in bad_configs:
            root = new_project(td, config=cfg)
            p = run_tam(root, "check")
            check(p.returncode == 1, f"invalid config rejected: {label}")

    with tempfile.TemporaryDirectory() as td:
        root = new_project(td, flows={"ok.json": json.dumps([
            {"cmd": "wait", "label": "Offline", "rules": ["core.b"]},
            {"cmd": "wait", "label": "Back", "rules": ["reader.back"]},
        ])})
        write(root, "spec/core.md", "# Core\n\n" + rule(
            "core.a", "Offline launch.", "test tests/test_core.py") + "\n" + rule(
            "core.b", "Flow check.", "flow spec/flows/ok.json") + "\n" + rule(
            "core.c", "Owner checks feel.", "human owner") + "\n" + rule(
            "core.d", "No need for this.", "waived deferred in v1"))
        write(root, "spec/features/reader.md", "# Feature: reader\n\n" + rule(
            "reader.back", "Back closes the book.", "test tests/test_reader.py"))
        p = run_tam(root, "check")
        check(p.returncode == 0, "all four evidence kinds and flow annotation pass")

        bad_rules = [
            ("invalid id", "- [Bad] text\n  check: human owner\n", "invalid rule id"),
            ("missing check", "- [core.x] Text without check\n", "exactly one check"),
            ("duplicate check", "- [core.x] Text\n  check: human owner\n  check: human owner\n",
             "exactly one check"),
            ("unknown kind", rule("core.x", "Text", "manual someone"), "unknown evidence kind"),
            ("missing test", rule("core.x", "Text", "test tests/nope.py"), "test path not found"),
            ("traversal test", rule("core.x", "Text", "test ../outside.py"),
             "safe relative path"),
            ("traversal flow", rule("core.x", "Text", "flow spec/flows/../x.json"),
             "spec/flows/<name>.json"),
            ("flow outside dir", rule("core.x", "Text", "flow flows/x.json"),
             "spec/flows/<name>.json"),
            ("missing flow", rule("core.x", "Text", "flow spec/flows/nope.json"),
             "flow file not found"),
            ("human no arg", rule("core.x", "Text", "human"), "human evidence needs"),
            ("waived no arg", rule("core.x", "Text", "waived"), "waived evidence needs"),
        ]
        for label, text, needle in bad_rules:
            r = new_project(td, core="# Core\n\n" + text)
            p = run_tam(r, "check")
            check(p.returncode == 1 and needle in out_of(p),
                  f"bad rule rejected: {label}")

        r = new_project(td, flows={"bad.json": "{not json"})
        p = run_tam(r, "check")
        check(p.returncode == 1 and "cannot read flow" in p.stdout, "invalid flow JSON rejected")

        r = new_project(td, flows={"unnamed.json": json.dumps([{"cmd": "wait"}])},
                        core="# Core\n\n" + rule("core.x", "Text", "flow spec/flows/unnamed.json"))
        p = run_tam(r, "check")
        check(p.returncode == 1 and "has no step naming" in p.stdout,
              "flow without naming step rejected")

        r = new_project(td, flows={"unknown.json": json.dumps([
            {"cmd": "wait", "rules": ["ghost.rule"]}])},
            core="# Core\n\n" + rule("core.x", "Text", "flow spec/flows/unknown.json"))
        p = run_tam(r, "check")
        check(p.returncode == 1 and "unknown rule id" in p.stdout,
              "unknown flow annotation rejected")

    with tempfile.TemporaryDirectory() as td:
        long_rule = " ".join(["word"] * 51)
        cases = [
            ("core budget", {"core": "# Core\n\n" + " ".join(["w"] * 1600) + "\n"},
             "core_words budget"),
            ("feature budget", {"features": {"reader": "# Feature: reader\n\n"
             + " ".join(["w"] * 2100) + "\n"}}, "feature_words budget"),
            ("rule budget", {"core": "# Core\n\n"
             + rule("core.long", long_rule, "human owner")}, "budget 50"),
            ("decision budget", {"decisions": "# Decisions\n\n" + "".join(
                f"- [dec.d{i}] Decision {i}.\n" for i in range(31))},
             "active decisions exceeds budget 30"),
            ("human budget", {"core": "# Core\n\n" + "".join(
                rule(f"core.h{i}", f"Human check {i}.", "human owner") for i in range(16))},
             "human checks exceeds budget 15"),
        ]
        for label, kw, needle in cases:
            r = new_project(td, **kw)
            p = run_tam(r, "check")
            check(p.returncode == 1 and needle in p.stdout, f"budget enforced: {label}")

        r = new_project(td, flows={f"f{i}.json": json.dumps([{"cmd": "wait"}])
                                   for i in range(11)})
        p = run_tam(r, "check")
        check(p.returncode == 1 and "flows exceeds budget 10" in p.stdout,
              "budget enforced: flow count")

        quick = delta("quick-fix", tier="quick", why="Small fix.")
        r = new_project(td, core="# Core\n\n" + " ".join(["w"] * 1600) + "\n",
                        changes={"quick-fix": quick})
        p = run_tam(r, "check")
        check(p.returncode == 1 and "core_words budget" in p.stdout,
              "quick tier does not bypass budgets")

        r = new_project(td, core="# Core\n\n" + rule(
            "core.hist", "Previously the app did a thing.", "human owner"))
        p = run_tam(r, "check")
        check(p.returncode == 0 and "WARN" in p.stdout and "history language" in p.stdout,
              "history language warns without failing")

        r = new_project(td, decisions="# Decisions\n\n- [dec.a] One.\n- [dec.a] Two.\n")
        p = run_tam(r, "check")
        check(p.returncode == 1 and "duplicate decision id" in p.stdout,
              "duplicate decision id rejected")

        r = new_project(td, decisions="# Decisions\n\n"
                        + "- [dec.a] Tagged.\n  features: ../bad\n")
        p = run_tam(r, "check")
        check(p.returncode == 1 and "invalid feature name" in p.stdout,
              "invalid decision feature tag rejected")

    with tempfile.TemporaryDirectory() as td:
        add_rule = rule("notes.add", "A note can be added.",
                        "test tests/test_notes.py")
        mod_rule = rule("reader.back", "Back clears the session and returns home.",
                        "test tests/test_reader.py")
        features = {"reader": ("# Feature: reader\n\n"
                               + rule("reader.back", "Back closes the book.",
                                      "test tests/test_reader.py")
                               + "\n" + rule("reader.old", "Old rule.",
                                             "test tests/test_reader.py")),
                    "settings": "# Feature: settings\n\n" + rule(
                        "settings.theme", "Theme persists.",
                        "test tests/test_reader.py")}
        decisions = ("# Decisions\n\n"
                     "- [dec.global] Global decision.\n"
                     "- [dec.reader] Reader decision.\n  features: reader\n"
                     "- [dec.settings] Settings decision.\n  features: settings\n")
        r = new_project(td, features=features, decisions=decisions,
                        files={"tests/test_notes.py": "def test_notes():\n    pass\n"},
                        changes={"add-notes": delta(
                            added=add_rule, modified=mod_rule,
                            removed="- [reader.old]\n")})
        p = run_tam(r, "check")
        check(p.returncode == 0 and "1 open change" in p.stdout,
              "valid normal delta passes check")

        p = run_tam(r, "context", "reader")
        txt = p.stdout
        check(p.returncode == 0 and "Feature: reader" in txt
              and "Global decision" in txt and "Reader decision" in txt
              and "Settings decision" not in txt
              and "Feature: settings" not in txt
              and "Back clears the session" in txt,
              "context feature includes core, feature, open delta, relevant decisions")

        p = run_tam(r, "context", "add-notes")
        check(p.returncode == 0 and "Context: change add-notes" in p.stdout
              and "reader" in p.stdout and "settings" not in p.stdout
              and "Global decision" in p.stdout and "Reader decision" in p.stdout,
              "context change includes touched features and relevant decisions")

        p = run_tam(r, "context", "nope")
        check(p.returncode == 1, "unknown context target exits 1")
        p = run_tam(r, "context", "../escape")
        check(p.returncode == 1, "context path traversal exits 1")
        p = run_tam(r, "context")
        check(p.returncode == 2, "context missing arg exits 2")

        missing_sec = delta("missing", added=add_rule)
        missing_sec = missing_sec.replace("\n## REMOVED\n", "\n")
        r2 = new_project(td, changes={"missing": missing_sec})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "missing delta section" in p.stdout,
              "delta missing section rejected")

        r2 = new_project(td, changes={"missing": delta(
            "missing", extra="", modified="")})
        write(r2, "spec/changes/missing.md",
              delta("missing").replace("test_author: reviewer\n", ""))
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "test_author is required" in p.stdout,
              "normal delta missing required field rejected")

        r2 = new_project(td, changes={"bad-risk": delta(
            "bad-risk", tier="careful", risk="")})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "failure/threat model" in p.stdout,
              "careful delta requires risk/threat model")

        r2 = new_project(td, changes={"long": delta(
            "long", why=" ".join(["w"] * 700))})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "normal tier max is 600" in p.stdout,
              "normal delta over 600 words rejected")

        r2 = new_project(td, changes={"stale": delta(
            "stale", extra="base: " + "0" * 64, added=add_rule)})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "stale delta" in p.stdout,
              "stale base hash rejected by check")
        try:
            merge_change(r2, "stale")
            check(False, "stale merge should fail")
        except MergeError as exc:
            check("stale delta" in str(exc), "stale merge refused")

        r2 = new_project(td, changes={"unknown-mod": delta(
            "unknown-mod", modified=rule("reader.ghost", "Ghost.", "human owner"))})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "unknown modified rule id" in p.stdout,
              "unknown MODIFIED target rejected")

        r2 = new_project(td, changes={"unknown-rem": delta(
            "unknown-rem", removed="- [reader.ghost]\n")})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "unknown removed rule id" in p.stdout,
              "unknown REMOVED target rejected")

        r2 = new_project(td, changes={"exists": delta(
            "exists", added=rule("reader.back", "Duplicate.", "human owner"))})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "already exists" in p.stdout,
              "ADDED existing id rejected")

        r2 = new_project(td, changes={"dupe": delta(
            "dupe", added=rule("core.new", "New.", "human owner"),
            removed="- [core.new]\n")})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "more than once in the delta" in p.stdout,
              "duplicate id across delta sections rejected")

        r2 = new_project(td, changes={"bad-link": delta(
            "bad-link", added=rule("notes.x", "X.", "test tests/missing.py"))})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "test path not found" in p.stdout,
              "delta evidence link validated")

        r2 = new_project(td, changes={"proj": delta(
            "proj", added="".join(rule(f"notes.h{i}", f"Human {i}.", "human owner")
                                  for i in range(16)))})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "projected 16 human checks" in p.stdout,
              "projected delta budget enforced")

        r2 = new_project(td, changes={"no-sections": delta(
            "no-sections", sections={"Why": "Only why."})})
        p = run_tam(r2, "check")
        check(p.returncode == 1 and "missing delta section" in p.stdout,
              "delta with only one section rejected")

    with tempfile.TemporaryDirectory() as td:
        features = {"reader": ("# Feature: reader\n\n"
                               + rule("reader.back", "Back closes the book.",
                                      "test tests/test_reader.py")
                               + "\n" + rule("reader.old", "Old rule.",
                                             "test tests/test_reader.py"))}
        r = new_project(td, features=features, files={
            "tests/test_notes.py": "def test_notes():\n    pass\n"})
        live_hash = spec.compute_live_hash(r)
        change = delta(
            "merge-me", extra="base: " + live_hash,
            added=rule("notes.add", "A note can be added.",
                       "test tests/test_notes.py"),
            modified=rule("reader.back", "Back clears the session and returns home.",
                          "test tests/test_reader.py"),
            removed="- [reader.old]\n")
        write(r, "spec/changes/merge-me.md", change)
        p = run_tam(r, "check")
        check(p.returncode == 0, "mergeable delta passes check")
        p = run_tam(r, "merge", "merge-me")
        check(p.returncode == 0 and "merged merge-me" in p.stdout,
              "tam merge succeeds")
        check(not (r / "spec/changes/merge-me.md").exists()
              and (r / "spec/history/merge-me.md").is_file(),
              "delta moved to history")
        reader = (r / "spec/features/reader.md").read_text(encoding="utf-8")
        notes = (r / "spec/features/notes.md").read_text(encoding="utf-8")
        check("Back clears the session and returns home" in reader
              and "reader.old" not in reader and "notes.add" in notes
              and notes.startswith("# Feature: notes"),
              "merge applied ADDED/MODIFIED/REMOVED")
        p = run_tam(r, "check")
        check(p.returncode == 0, "post-merge spec passes check")

        write(r, "spec/changes/reuse.md",
              delta("reuse", added=rule("reader.old", "Reused id.", "human owner")))
        p = run_tam(r, "check")
        check(p.returncode == 1 and "retired rule id" in p.stdout,
              "retired id reuse rejected after merge")

        before = (r / "spec/features/reader.md").read_text(encoding="utf-8")
        write(r, "spec/changes/bad-merge.md", delta(
            "bad-merge", modified=rule("reader.ghost", "Ghost.", "human owner")))
        p = run_tam(r, "merge", "bad-merge")
        after = (r / "spec/features/reader.md").read_text(encoding="utf-8")
        check(p.returncode == 1 and before == after
              and (r / "spec/changes/bad-merge.md").is_file(),
              "failed merge leaves live files and delta untouched")

        p = run_tam(r, "merge", "nope")
        check(p.returncode == 1, "merge unknown change exits 1")
        p = run_tam(r, "merge", "../escape")
        check(p.returncode == 1, "merge path traversal exits 1")
        p = run_tam(r, "merge")
        check(p.returncode == 2, "merge missing arg exits 2")

    with tempfile.TemporaryDirectory() as td:
        root = new_project(td, changes={"nobase": delta(
            "nobase", added=rule("notes.add", "A note can be added.",
                                 "test tests/test_core.py"))})
        text = (root / "spec/changes/nobase.md").read_text(encoding="utf-8")
        lines = [ln for ln in text.splitlines() if not ln.startswith("base:")]
        (root / "spec/changes/nobase.md").write_text("\n".join(lines) + "\n",
                                                     encoding="utf-8")
        p = run_tam(root, "check")
        check(p.returncode == 1 and "base hash is required" in p.stdout,
              "delta without base is rejected")
        p = run_tam(root, "merge", "nobase")
        check(p.returncode == 1 and (root / "spec/changes/nobase.md").is_file(),
              "merge refuses a delta without base")

        flow_features = {
            "reader": ("# Feature: reader\n\n"
                       + rule("reader.back", "Back closes.", "test tests/test_reader.py")
                       + "\n" + rule("reader.old", "Old flow rule.",
                                      "flow spec/flows/f.json"))
        }
        root = new_project(
            td, features=flow_features,
            flows={"f.json": json.dumps([
                {"cmd": "wait", "label": "One", "rules": ["reader.old"]}])},
            changes={"drop-flow-rule": delta(
                "drop-flow-rule", removed="- [reader.old]\n")})
        p = run_tam(root, "check")
        check(p.returncode == 1 and "unknown rule id" in p.stdout,
              "flow annotation referencing a delta-removed rule fails check")
        p = run_tam(root, "merge", "drop-flow-rule")
        check(p.returncode == 1 and (root / "spec/changes/drop-flow-rule.md").is_file(),
              "merge refuses a delta that leaves a stale flow annotation")

        root = new_project(td, changes={"weird": delta(
            "weird", extra="mystery: value")})
        p = run_tam(root, "check")
        check(p.returncode == 1 and "unknown delta metadata key" in p.stdout,
              "unknown delta metadata key rejected")
        root = new_project(td, changes={"stray": delta(
            "stray", added="just some prose\n")})
        p = run_tam(root, "check")
        check(p.returncode == 1 and "unexpected non-rule line" in p.stdout,
              "stray line in ADDED section rejected")
        root = new_project(td, changes={"badrem": delta(
            "badrem", removed="- reader.back\n")})
        p = run_tam(root, "check")
        check(p.returncode == 1 and "REMOVED lines must be rule ids" in p.stdout,
              "malformed REMOVED line rejected")

        root = new_project(td, changes={"dec-ok": delta(
            "dec-ok", added=rule("reader.extra", "Extra.", "human owner"))})
        write(root, "spec/decisions.md",
              "# Decisions\n\n- [dec.new] New out-of-band decision.\n")
        p = run_tam(root, "check")
        check(p.returncode == 0, "out-of-band decision edit does not stale delta base")
        p = run_tam(root, "merge", "dec-ok")
        check(p.returncode == 0, "merge still applies after out-of-band decision")

        root = new_project(td, history={"oldid.md": "# old\n"})
        p = run_tam(root, "start", "oldid")
        check(p.returncode == 1 and "already archived" in out_of(p),
              "start rejects an archived change id")
        write(root, "spec/changes/oldid.md",
              delta("oldid", added=rule("reader.x", "X.", "human owner")
                    ).replace("{BASE}", spec.compute_live_hash(root)))
        p = run_tam(root, "check")
        check(p.returncode == 1 and "already archived" in p.stdout,
              "check rejects a delta using an archived change id")

        root = new_project(td, changes={"mode": delta(
            "mode", modified=rule("reader.back", "Back changed.",
                                  "test tests/test_reader.py"))})
        feature_file = root / "spec/features/reader.md"
        feature_file.chmod(0o644)
        p = run_tam(root, "merge", "mode")
        check(p.returncode == 0 and (feature_file.stat().st_mode & 0o777) == 0o644,
              "merge preserves original file permissions")

        decisions = ("# Decisions\n\n"
                     "- [dec.core] Core-wide rule.\n  features: core\n"
                     "- [dec.notes] Notes rule.\n  features: notes\n"
                     "- [dec.settings] Settings rule.\n  features: settings\n")
        root = new_project(
            td, decisions=decisions,
            files={"tests/test_notes.py": "x = 1\n"},
            changes={"new-feature": delta(
                "new-feature", added=rule("notes.new", "A note.", "test tests/test_notes.py"))})
        p = run_tam(root, "check")
        check(p.returncode == 0, "delta adding a new feature passes check")
        p = run_tam(root, "context", "new-feature")
        check(p.returncode == 0 and "dec.core" in p.stdout
              and "dec.notes" in p.stdout and "dec.settings" not in p.stdout,
              "context change includes core and new-feature decisions")
        p = run_tam(root, "context", "reader")
        check(p.returncode == 0 and "dec.core" in p.stdout
              and "dec.settings" not in p.stdout,
              "context feature includes core-tagged decisions")

        root = new_project(td, changes={"rb": delta(
            "rb", modified=rule("reader.back", "Back modified.",
                                "test tests/test_reader.py"))})
        before = (root / "spec/features/reader.md").read_text(encoding="utf-8")
        real_replace = merge_mod.os.replace
        failed = [False]

        def flaky_replace(src, dst):
            if str(dst).endswith("spec/history/rb.md") and not failed[0]:
                failed[0] = True
                raise OSError("simulated failure")
            return real_replace(src, dst)

        merge_mod.os.replace = flaky_replace
        try:
            merge_change(root, "rb")
            rolled_back = False
        except MergeError as exc:
            rolled_back = "simulated failure" in str(exc)
        finally:
            merge_mod.os.replace = real_replace
        after = (root / "spec/features/reader.md").read_text(encoding="utf-8")
        check(rolled_back and before == after
              and (root / "spec/changes/rb.md").is_file()
              and not (root / "spec/history/rb.md").exists(),
              "merge rolls back files when the archive move fails")

    with tempfile.TemporaryDirectory() as td:
        root = new_project(td, changes={
            "a": delta("a", added=rule("notes.a", "A rule.", "human owner")),
            "b": delta("b", added=rule("notes.b", "B rule.", "human owner")),
        })
        p = run_tam(root, "check")
        check(p.returncode == 1 and "only one open change is allowed" in p.stdout,
              "check rejects multiple open changes")
        p = run_tam(root, "merge", "a")
        check(p.returncode == 1
              and (root / "spec/changes/a.md").is_file()
              and (root / "spec/changes/b.md").is_file(),
              "merge rejects a project with another open change")

        unordered = delta("unordered", sections={
            "Why": "Why.", "Risk": "Low.", "Tier": "Normal.", "ADDED": "",
            "MODIFIED": "", "REMOVED": "", "Out of scope": "None."})
        root = new_project(td, changes={"unordered": unordered})
        p = run_tam(root, "check")
        check(p.returncode == 1 and "out of order" in p.stdout,
              "delta sections must appear in order")

    if failures:
        print("tam core tests FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"tam core tests ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
