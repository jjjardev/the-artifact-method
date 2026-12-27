#!/usr/bin/env python3
"""Assert the repo's duplicated contracts stay in sync.

The chat edition is a second copy of the Stage 0/1 protocol, and
CONTRIBUTING, the AGENTS template, README and the Method restate versions,
scope and commands. This check pins the shared constants (one version line,
round/question caps, concern weights, decision entry format, waiver form,
meter formula, spec section order) and forbids hand-quoted selftest counts in
prose: numbers live in test output only (repo spec D5). Frozen example trios
are historical and deliberately not checked (repo spec D37). Stdlib only;
run from anywhere:

    python3 tests/prompt_sync_check.py
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
checks = 0
failures = []


if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
    print("usage: prompt_sync_check.py  (no arguments; run from anywhere)")
    sys.exit(0)
if sys.argv[1:]:
    print(f"ERROR: unexpected argument(s): {' '.join(sys.argv[1:])}", file=sys.stderr)
    sys.exit(2)


def read(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8-sig")
    except OSError as exc:
        print(f"ERROR: cannot read {rel}: {exc}", file=sys.stderr)
        sys.exit(2)


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def rx(pattern, text, label):
    m = re.search(pattern, text)
    check(m is not None, f"{label}: pattern not found: {pattern}")
    return m.group(1) if m else None


skill = read("SKILL.md")
scribe = read("references/scribe-protocol.md")
chat = read("assets/stage-0-1-chat.prompt.md")
taxonomy = read("references/question-taxonomy.md")
template = read("references/spec-template.md")
method = read("The_Artifact_Method.md")
readme = read("README.md")
agents = read("assets/AGENTS.template.md")
contrib = read("CONTRIBUTING.md")
quickstart = read("docs/quickstart.md")
positioning = read("POSITIONING.md")
skills_json = read("skills.sh.json")

# One public version line: every live stamp agrees. Frozen trios are not
# checked (D37) and counts are not pinned (D5).
version = rx(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+)\s*$", skill,
             "SKILL frontmatter version")
for label, pat, text in [
    ("scribe-protocol draft header", r"skill version (\d+\.\d+\.\d+)", scribe),
    ("chat edition draft header", r"skill version (\d+\.\d+\.\d+)", chat),
    ("spec-template version row", r"\| Skill version \| (\d+\.\d+\.\d+) \|", template),
    ("Method header version", r"(?m)^\*\*Version:\*\* (\d+\.\d+\.\d+)$", method),
    ("README self-hosted range", r"through v(\d+\.\d+\.\d+)\)", readme),
    ("spec.md version row", r"\|\s*Skill version\s*\|\s*(\d+\.\d+\.\d+)\s*\|",
     read("spec/spec.md")),
    ("decisions.md version header", r"(?m)^Skill version:\s*(\d+\.\d+\.\d+)\s*$",
     read("spec/decisions.md")),
]:
    check(rx(pat, text, label) == version, f"{label} == SKILL version ({version})")
for _drv in ("uitap", "webtap"):
    _dv = rx(r'(?m)^VERSION = "(\d+\.\d+\.\d+)"$', read(f"scripts/{_drv}.py"),
             f"{_drv} VERSION")
    check(_dv == version, f"{_drv} VERSION == SKILL version ({version})")
check(len(skill.splitlines()) <= 255,
      f"SKILL.md is at least 5 lines under the 260-line cap ({len(skill.splitlines())} lines)")
# Contract: v0.18 trim caps duplicated rationale and filler in live prose (D306).
for _name, _text, _cap in (("The_Artifact_Method.md", method, 520),
                           ("README.md", readme, 180),
                           ("POSITIONING.md", positioning, 30),
                           ("docs/quickstart.md", quickstart, 70)):
    check(len(_text.splitlines()) <= _cap - 5,
          f"{_name} is at least 5 lines under the {_cap}-line cap ({len(_text.splitlines())} lines)")
check(f"through `v{version}`" in method,
      "Method ledger releases range ends at the version")
check(f"v0.6.0`\u2013`v{version}`" in method or f"v0.6.0`-`v{version}`" in method,
      "Method ledger tags range ends at the version")

# No hand-quoted selftest counts in prose (D5): numbers live in test output.
COUNT_PATTERNS = (r"\(\d+ checks\)", r"\d+/\d+ cases pass")
for _name, _text in (("README", readme), ("quickstart", quickstart),
                    ("CONTRIBUTING", contrib), ("SKILL", skill), ("Method", method)):
    for _pat in COUNT_PATTERNS:
        check(re.search(_pat, _text) is None,
              f"{_name}: no hand-quoted count matching {_pat}")

# Contract: interview caps agree in both protocol copies
for label, text in [("scribe-protocol", scribe), ("chat edition", chat)]:
    check(re.search(r"6 rounds[^\n]{0,40}90", text) is not None,
          f"{label}: caps 6 rounds / 90 questions present (same clause)")

# Concern weights: chat table numbers must equal the taxonomy numbers
# (group names are paraphrased in the chat copy; the weights are the meter).
def weights(text):
    return [float(w) for w in re.findall(r"(?m)^\|\s*\d+\s*\|[^|]+\|\s*([0-9.]+)\s*\|", text)]


check(weights(chat) == weights(taxonomy) and len(weights(chat)) == 10,
      "chat concern weights == taxonomy weights (10 groups)")

# Decision entry format and waiver form, verbatim in both copies.
entry = "- D<nn> [STATUS] decision text — source: Q<n>, round <r>"
check(entry in scribe and entry in chat, "decision entry format identical in both copies")
waiver = "Freeze waiver for D<a>, D<b>"
check(waiver in scribe and waiver in chat, "freeze waiver form identical in both copies")

# Contract: meter formula phrase is identical in both copies
check("sum of resolved area weights" in scribe and "sum of resolved area weights" in chat,
      "meter formula present in both copies")

# The chat edition is assembled from verbatim source blocks (marked in the
# file), not paraphrased: each block must be an exact excerpt, the protocol
# block the whole protocol body, and the section block the template order.
BLOCK_RE = re.compile(r"<!-- verbatim:begin (\S+) -->\n(.*?)<!-- verbatim:end -->",
                      re.DOTALL)
blocks = BLOCK_RE.findall(chat)
check([src for src, _ in blocks] == ["references/scribe-protocol.md",
                                    "references/question-taxonomy.md",
                                    "references/spec-template.md"],
      "chat edition carries the three verbatim blocks in order")
for _src, _body in blocks:
    _src_text = read(_src)
    _lines = [ln for ln in _body.splitlines() if ln.strip()]
    check(bool(_lines) and all(ln in _src_text for ln in _lines),
          f"chat verbatim block lines appear in {_src}")
_pbody = next((b for src, b in blocks if src == "references/scribe-protocol.md"), "")
_pi = scribe.find("## Stages 0/1: the Scribe")
check(_pi >= 0 and _pbody.strip() == scribe[_pi:].strip(),
      "chat protocol block == scribe-protocol body verbatim")
_tbody = next((b for src, b in blocks if src == "references/spec-template.md"), "")


def _sections(text):
    return [(int(m.group(1)), m.group(2).strip())
            for m in re.finditer(r"(?m)^## (\d+)\. (.+)$", text)]


check(_sections(_tbody) == _sections(template)
      and [n for n, _ in _sections(_tbody)] == list(range(11)),
      "chat section order == template headings 0..10")

# SKILL stubs must point at the extracted references.
check("MUST READ `references/scribe-protocol.md`" in skill, "scribe stub is a MUST-load")
check("MUST READ `references/target-bridge.md`" in skill, "target stub is a MUST-load")
check("MUST READ `references/lanes.md`" in skill, "lanes stub is a MUST-load")
check("MUST READ `references/parallel-build.md`" in skill,
      "parallel-build stub is a MUST-load")
check(re.search(r"references/whats-next\.md`[^\n]*\*\*MUST READ\*\*", skill)
      is not None and "## What's next?" in skill,
      "SKILL.md carries the whats-next MUST-read stub and '## What's next?' stub")
check("No-prompt / primer" in skill and "references/whats-next.md" in skill,
      "SKILL.md carries the no-prompt/primer brief line")

# The three no-prompt pointers are sync-checked (D99, D114, AC-28).
for _label, _text in (("README", readme), ("chat edition", chat),
                      ("AGENTS.template", agents)):
    check("What's next?" in _text and "no prompt" in _text.lower(),
          f"{_label}: pins the no-prompt / What's next? pointer")

# The freeze imperative lives in the protocol now, not only in a list.
check("Before declaring FROZEN, run" in scribe and "verify-spec-outputs.sh" in scribe,
      "freeze requires a verifier PASS (scribe-protocol)")

# Contract: beta-feedback mechanics stay documented where agents load them.
check("supersedes: D<n>" in scribe and "supersedes: D<n>" in chat,
      "supersedes declaration form is in both protocol copies")
check("_external" in scribe and "_external" in read("docs/flow.md"),
      "flow label opt-out documented in protocol and flow reference")
check("visual-token amendment" in read("references/lanes.md").lower(),
      "visual-token amendment path documented in lanes")
check("--preflight" in read("references/parallel-build.md"),
      "interface preflight documented in parallel-build")
check("Host and device hygiene" in read("references/target-bridge.md")
      and "adb shell df -h /data" in read("references/target-bridge.md"),
      "Stage 6b host/device hygiene checklist present")
check("not metered" in skill and "not metered" in method,
      "not metered stays a first-class metering value in SKILL and Method")
_cf = read("references/context-fitting.md")
_ag = read("assets/AGENTS.template.md")
_ht = read("assets/HANDOFF.template.md")
check("220k tokens" in _cf and "50%" in _cf and "220k tokens" in skill
      and "50%" in skill and "220k tokens" in _ag and "50%" in _ag
      and "Context estimate" in _ht and "Reset marker" in _ht,
      "min(220k token, 50% window) context budget and HANDOFF fields pinned")
check("--strict-new-ac" in scribe and "Standard" in read("references/lanes.md")
      and "Full" in read("references/lanes.md"),
      "speed-tier mechanics documented in protocol and lanes")
check("serve" in read("references/target-bridge.md")
      and "tam-time.py" in method,
      "serve protocol and timing wrapper documented")
_tb = read("references/target-bridge.md")
check("AVD snapshot hygiene" in _tb and "Cache invalidation" in _tb
      and "fresh-environment cold-start smoke" in _tb,
      "warm-environment snapshot hygiene and cache invalidation guidance pinned")
check("Cache invalidation" in agents and "off the critical path" in agents,
      "AGENTS.template pins cache invalidation and off-critical-path caching")
check("phase, wall_clock_s, tokens, requests" in method
      and "phase, wall_clock_s, tokens, requests" in skill,
      "metering record shape documented in SKILL and Method")

# AGENTS.template couplings: the copied template is what target-project
# sessions actually read, so its safety/load lines are pinned here too.
check('Never commit `"dialog": "accept"`' in agents,
      "AGENTS.template pins dialog-accept rule")
check("Freeze the contract before Stage 2" in agents,
      "AGENTS.template pins freeze-before-Stage-2")
check("<SKILL_DIR>/references/scribe-protocol.md" in agents,
      "AGENTS.template loads scribe-protocol by SKILL_DIR")
check("<SKILL_DIR>/references/target-bridge.md" in agents,
      "AGENTS.template loads target-bridge by SKILL_DIR")
_tokens = set(re.findall(r"<[A-Z][A-Z0-9_]+>", agents))
_missing = sorted(t for t in _tokens if t not in skill)
check(not _missing,
      f"AGENTS.template placeholders documented in SKILL.md (missing: {_missing})")

# CONTRIBUTING points at the sweep's source of truth instead of quoting counts.
check("make_release.py" in contrib, "CONTRIBUTING points at the sweep source (make_release.py)")

# README scope statements agree with the Method's platform scope.
for _kw in ("Android", "web", "iOS"):
    check(_kw in readme and _kw in method, f"README and Method both name {_kw}")
check("iOS" in readme and "untested" in readme and "untested" in method,
      "iOS stays explicitly untested in README and Method")

# Lane wording agrees wherever the lanes are listed.
_LANES = ("greenfield", "brownfield-fix", "brownfield-extension", "legacy single-file")
for _name, _text in (("SKILL", skill),
                     ("lanes reference", read("references/lanes.md")),
                     ("AGENTS.template", agents), ("README", readme),
                     ("HANDOFF.template", read("assets/HANDOFF.template.md"))):
    _low = _text.lower()
    _missing_lanes = [ln for ln in _LANES if ln not in _low]
    check(not _missing_lanes,
          f"{_name}: all four lanes named (missing: {_missing_lanes})")

# ATTESTED_FILES in make_release.py: every path exists and ac-runner is attested.
_mr = read("maintainer/make_release.py")
_att_block = re.search(r"ATTESTED_FILES = \((.*?)\)\n", _mr, re.DOTALL)
_attested = re.findall(r'"([^"]+)"', _att_block.group(1)) if _att_block else []
check(bool(_attested) and all((ROOT / f).is_file() for f in _attested),
      "make_release ATTESTED_FILES all exist")
check("scripts/ac-runner.py" in _attested, "ac-runner.py is attested")

# CHANGELOG: every version heading carries a compare/release link def, and
# no def exists without a heading (bump-version.py maintains both).
_changelog = read("CHANGELOG.md")
_headings = set(re.findall(r"(?m)^## \[(\d+\.\d+\.\d+)\]", _changelog))
_defs = set(re.findall(r"(?m)^\[(\d+\.\d+\.\d+)\]: ", _changelog))
check(_headings == _defs and bool(_headings),
      "CHANGELOG headings == link defs (compare links maintained)")
_versions = [tuple(int(x) for x in v.split("."))
             for v in re.findall(r"(?m)^## \[(\d+\.\d+\.\d+)\]", _changelog)]
check(_versions == sorted(_versions, reverse=True),
      "CHANGELOG sections are newest-first")

# Contract: structure map, terminology, command inventory and one date source (D162-D167).
# Structure map, terminology, canonical command inventory and one date source.
structure = read("docs/STRUCTURE.md")
check("docs/STRUCTURE.md" in skill and "docs/STRUCTURE.md" in readme
      and "docs/STRUCTURE.md" in contrib,
      "docs/STRUCTURE.md has a SKILL stub and README/CONTRIBUTING links (D162)")
check("## Terminology" in method
      and all(term in method for term in ("Oracle", "Scribe", "Builder",
                                          "Swarm", "Harness", "Gate", "Lane",
                                          "Checkpoint", "Receipt", "SWEEP")),
      "Method owns the canonical terminology section (D163)")
check("## Canonical command inventory" in readme,
      "README owns one canonical command inventory (D165)")
for _verb, _script in (("selftest", "scripts/uitap.py"),
                       ("selftest", "scripts/webtap.py"),
                       ("coverage", "scripts/ac-runner.py"),
                       ("selftest", "scripts/gate-check.py"),
                       ("selftest", "scripts/spec-diff.py"),
                       ("selftest", "scripts/scope-check.py"),
                       ("gate-id", "scripts/tam-time.py"),
                       ("new", "scripts/beta-report.py"),
                       ("build", "scripts/final-report.py"),
                       ("Version", "maintainer/bump-version.py"),
                       ("release", "maintainer/make_release.py")):
    _help = subprocess.run([sys.executable, _script, "--help"],
                           cwd=ROOT, capture_output=True, text=True, check=False)
    check(_help.returncode == 0 and _verb.lower() in _help.stdout.lower()
          and _script in readme,
          f"README command inventory pins {_script} (--help carries {_verb})")
_method_date = rx(r"(?m)^\*\*Date:\*\* (\d{4}-\d{2}-\d{2})$", method,
                  "Method header date")
_changelog_date = rx(rf"(?m)^## \[{re.escape(version)}\] - (\d{{4}}-\d{{2}}-\d{{2}})$",
                     _changelog, "CHANGELOG release date")
check(_method_date == _changelog_date,
      "Method header date == CHANGELOG release date (D167)")
check("verify-spec-outputs.sh" in skill and "spec-diff.py" in skill
      and "spec-diff.py spec" in agents and "spec-diff.py spec" in readme,
      "freeze precondition pins both verifier and spec-diff (L4-06)")

# Retired stamps must not creep back (D4/D37).
# Invariant: retired stamps must not creep back (D4/D37).
check("(v1." not in readme, "README carries no 1.x reference version")
_release_list = read("RELEASE.md").split("## 2.", 1)[0]
for _retired in ("reference version", "examples/minimal-spec",
                 "examples/worked-reference", "brand/logo-spec",
                 "Driver versions only if"):
    check(_retired not in _release_list,
          f"RELEASE.md section 1 does not re-list a retired stamp ({_retired})")

# Extracted files must still carry their load-bearing sections.
check("### Freeze Gate" in scribe, "scribe-protocol keeps the Freeze Gate section")
check("Verb / flag" in read("references/target-bridge.md"),
      "target-bridge keeps the parity table")


# Contract: file inventory maps stay complete for tracked source patterns (D271/D275).
_structure = read("docs/STRUCTURE.md")
_readme = read("README.md")
for _pat in ("scripts/*.py", "scripts/*.sh", "references/*.md", "references/*.json",
             "tests/*.py", "maintainer/*.py"):
    for _fp in sorted(ROOT.glob(_pat)):
        check(_fp.name in _structure, f"{_fp.name} listed in docs/STRUCTURE.md")
for _fp in sorted(ROOT.glob("scripts/*.py")) + sorted(ROOT.glob("scripts/*.sh")):
    check(_fp.name in _readme, f"{_fp.name} listed in README inventory/map")

# Contract: optional post-release beta report surfaces stay in sync (D289/D290).
_beta_tpl = read("assets/BETA-REPORT.template.md")
_whats_next = read("references/whats-next.md")
_beta_brief = "write a beta report on your TAM experience"
for _field in ("Project", "Lane", "Risk tier", "TAM version", "Report date",
               "Harness/model", "Release/tag", "Contract SHA-256"):
    check(f"- {_field}:" in _beta_tpl, f"BETA-REPORT template has metadata {_field}")
for _heading in ("## Run summary", "## What worked", "## Friction and failures",
                 "## Metering", "## Suggestions", "## Open loops", "## Evidence"):
    check(_heading in _beta_tpl, f"BETA-REPORT template has section {_heading}")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("README", readme)):
    check(_beta_brief in " ".join(_text.split()),
          f"{_name} carries exact beta report brief")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("AGENTS", agents),
                     ("README", readme), ("STRUCTURE", _structure)):
    check("beta-report.py" in _text and "BETA-REPORT.template.md" in _text,
          f"{_name} names beta-report script and template")
_NONGATE = ("never a gate", "never a release gate", "never gates release",
            "not a checkpoint")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("AGENTS", agents),
                     ("README", readme), ("STRUCTURE", _structure)):
    check(any(p in _text for p in _NONGATE),
          f"{_name} states beta report is optional/non-gating")
check('"beta-report selftest"' in _mr
      and "# step: beta-report selftest" in read("RELEASE.md")
      and "scripts/beta-report.py" in _attested
      and "assets/BETA-REPORT.template.md" in _attested,
      "beta-report selftest in SWEEP/RELEASE and script/template attested")
for _name, _text in (("BETA-REPORT template", _beta_tpl), ("SKILL", skill),
                     ("Method", method), ("whats-next", _whats_next),
                     ("AGENTS", agents), ("README", readme),
                     ("STRUCTURE", _structure)):
    check("never include secrets" in " ".join(_text.lower().split()),
          f"{_name} warns never include secrets in a beta report")
for _af in ("archive/historical-acs-v0.15.0.md", "archive/historical-rules-v0.16.md",
            "archive/historical-acs-v0.17.0.md", "archive/historical-rules-v0.17.0.md",
            "archive/historical-acs-v0.18.0.md", "archive/historical-rules-v0.18.0.md",
            "archive/historical-acs-v0.19.0.md", "archive/historical-rules-v0.19.0.md"):
    check((ROOT / "spec" / _af).is_file() and _af in _structure,
          f"spec archive file {_af} exists and is mapped in STRUCTURE")
# Contract: optional final report surfaces stay in sync (D297/D298).
_fr_brief = "write the final report"
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("README", readme)):
    check(_fr_brief in " ".join(_text.split()),
          f"{_name} carries exact final report brief")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("AGENTS", agents),
                     ("README", readme), ("STRUCTURE", _structure)):
    check("final-report.py" in _text, f"{_name} names final-report script")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("AGENTS", agents),
                     ("README", readme), ("STRUCTURE", _structure)):
    check(any(p in _text for p in _NONGATE) or "never a gate" in _text,
          f"{_name} states final report is optional/non-gating")
check('"final-report selftest"' in _mr
      and "# step: final-report selftest" in read("RELEASE.md")
      and "scripts/final-report.py" in _attested,
      "final-report selftest in SWEEP/RELEASE and script attested")
for _name, _text in (("SKILL", skill), ("Method", method),
                     ("whats-next", _whats_next), ("AGENTS", agents),
                     ("README", readme), ("STRUCTURE", _structure)):
    check("never include secrets" in " ".join(_text.lower().split()),
          f"{_name} warns never include secrets for reports")

# Contract: spec identity row and release-finding doc phrases stay pinned (D313/D319).
_spec_head = read("spec/spec.md")
check("| Artifact | The Artifact Method skill: a spec-driven software factory pipeline |" in _spec_head,
      "spec Artifact header row is the one-line identity (no increment list)")
_method_norm = " ".join(method.split())
check("deprecated runner setup actions" in _method_norm
      and "generated ignore files hiding build wrappers" in _method_norm,
      "Method Stage 6 retains required CI drift phrases")

# Contract: fresh-skill isolation from TAM's own repo-only files (D88 read scope).
check("never read repo-only files inside" in skill
      and "never read files under `<SKILL_DIR>`" in _whats_next
      and "do not inspect the skill folder for state" in _whats_next
      and "never read repo-only files under `<SKILL_DIR>`" in agents
      and "not skill payload" in readme,
      "skill read scope excludes repo-only dev files in fresh projects")

# Contract: software factory pipeline branding stays consistent across surfaces (D305).
for _name, _text in (("SKILL", skill), ("README", readme), ("POSITIONING", positioning),
                     ("Method", method), ("STRUCTURE", structure),
                     ("CONTRIBUTING", contrib), ("skills.sh.json", skills_json)):
    check("software factory pipeline" in " ".join(_text.lower().split()),
          f"{_name} positions TAM as a software factory pipeline")

if failures:
    print("prompt sync FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"prompt sync ok ({checks} checks)")
