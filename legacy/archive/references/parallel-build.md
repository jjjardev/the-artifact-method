# Parallel build lane (opt-in; single-agent is the default)

Loaded on demand: SKILL.md carries only a stub. Read this before
partitioning any build across subagents.

## The model

Parallel **proposers**, one serial **integrator**. Subagents propose diffs;
the harness (main context) is the sole writer to shared state and the sole
merger. A subagent never merges, never edits a shared surface, and never
writes outside its declared scope.

## Before fan-out

1. **Skeleton first.** Greenfield: pin directories, interfaces, stubs,
   shared config, and conventions before fan-out. Brownfield: map and pin
   the existing skeleton and seams; if no clean seams exist, do not
   parallelize.
2. **Interfaces frozen** in the contract; otherwise amend and re-freeze
   first.
3. **Partition table** published as an artifact (the lane's work order) and
   committed BEFORE worktrees are created, so every subagent can read it:

   | Subagent | Module | Write scope | May read | Interfaces consumed | Baseline ref |
   |---|---|---|---|---|---|

   The lane is a header line, so a partition cannot lose it.
4. **Interface preflight.** List each consumed interface in the partition's
   `interfaces` field as `path` or `path::Symbol` and run
   `python3 scripts/scope-check.py PARTITION.json --preflight` (add
   `--root DIR` for a worktree). A missing file or symbol fails before any
   worker starts; never fan out on a preflight failure.
5. **Partition gate** (below) passes; otherwise fall back to single-agent
   and say so.

## Shared surfaces (harness-only)

Router, DI wiring, config, dependency manifest, schema/migrations, shared
types, and build files are written only by the harness. A subagent REQUESTS
a change in its receipt; it never edits them.

## Scope enforcement

Each subagent gets a declared write scope. Publish the partition table, then
check the diff mechanically:

    python3 scripts/scope-check.py PARTITION.json --diff-paths FILE --receipt R.json

`--diff-paths` takes a file of paths (`git diff --name-only base...branch`);
`--path P` may be repeated instead. A path outside every scope, or owned by
two subagents, fails the run and is written to the receipt. Awareness is
information, not enforcement: the check is the gate.

## Isolation and integration

- One git worktree per subagent, branched from the pinned baseline.
- Serial merges only; run the analyzer after each merge; the full sweep at
  the end.
- Record which subagent authored which files (the receipt) so gate-check
  author-independence still holds: a finding's author is not its gate.

## Subagent receipt (fixed shape)

    lane | diff/ref | files touched | scoped analyzer/test output |
    interface requests | declared gaps | evidence per claim

Every claim carries evidence; a receipt without evidence is a rejected diff.

## Context per subagent

Give the full frozen contract, `AGENTS.md`, and the assignment. Restrict repo
reads to its scope plus the declared interfaces; do not let it wander the
repo.

## Host limits

Heavy builds and full test suites are serialized by the harness (the 8 GB
host); Stage 7 acceptance is always serial (one device).

## Partition gate

Parallelize only when ALL hold:

- the lane is recorded;
- at least 3 separable modules with frozen interfaces (a pilot starts at 2);
- disjoint write scopes;
- few harness-owned shared edits;
- substantial per-module work;
- brownfield: the baseline regression is pinned.

**Never parallel:** auth/security, migrations, cross-cutting refactors, tiny
tasks, or tangled legacy without seams. When the gate fails, fall back to
single-agent and say so.

## Pilot (field exercise, no baseline)

The lane has run outside its selftests: participant beta runs used 8 plus 5
and then 10 disjoint-scope workers with zero scope violations and serial
harness integration. No controlled single-agent baseline exists yet. The
fallback threshold stays recorded: fall back to single-agent if more than 2
integration defects occur or rework exceeds 25% of merged diff lines; tokens
and wall clock are recorded but not gating. Integration defects are merge
conflicts, scope violations, and duplicated or missing work - interface gaps
a subagent declares are the lane's OUTPUT, not defects - and rework is
harness fix lines over delivered lines.
