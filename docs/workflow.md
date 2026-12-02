# Workflow: working in a labkit project

How a project or feature moves from setup to committed code across sessions and across agents (Claude Code, Codex, Cursor, Antigravity). Every fact that matters lands in a file in the repository, so you can stop at any boundary and resume in a different tool without losing context.

![Flow diagram: set up the workspace, decide or chart the fog, write spec and tickets for multi-session builds, build test-first, review, and ship and sharpen, with checks and session loops](workflow.svg)

## The steps

| Step | What you do | What it leaves behind | Done when |
|---|---|---|---|
| 1. Set up the workspace | Run `labkit init --purpose "..."` in an empty folder, or `labkit adopt` in an existing repository. Add `--profiles focus,extras` if you want them. Done once per repository. | `AGENTS.md`, `CONTEXT.md` (with `labkit:bootstrap`), `docs/adr/`, `docs/agents/`, `.agents/skills/`, tool shims, and `.labkit.json`. | `labkit doctor` reports `0 failing`. |
| Chart the fog | Only when the effort is too large or unclear to settle in one interview. Run `/wayfinder` to map the unknowns as decision tickets and resolve them one at a time. | `.scratch/<effort>/map.md`, answered tickets in `.scratch/<effort>/issues/NN-<slug>.md`, and domain terms or ADRs as they settle. | Every blocking question on the map is `resolved` and the route is clear enough for `/to-spec`. |
| 2. Decide | Open the workspace in any agent and run `/grill-with-docs` on the goal. Answer the interview in rounds to settle scope, trade-offs, and vocabulary. | `CONTEXT.md` with the glossary, one ADR per decision in `docs/adr/`, and `AGENTS.md`'s Layout section (on the first run). | The `labkit:bootstrap` marker is gone from `CONTEXT.md` and you have read the ADRs. |
| 3. Spec and tickets | Only for multi-session builds. In the same context window as step 2, run `/to-spec` and then `/to-tickets` to split the build into tracer-bullet slices with `Blocked by:` edges. | `.scratch/<feature>/spec.md` and one file per ticket at `.scratch/<feature>/issues/NN-<slug>.md`. | Every slice has its own ticket and the blocking order is explicit. |
| 4. Build test-first | For a multi-session build, run `/implement` on one unblocked ticket per fresh session (or `/implement-spec` to run ready tickets onto an integration branch). For a one-session change, run `/implement` in the current window. Both drive `/tdd`. | Code and tests written in `CONTEXT.md`'s vocabulary and respecting `docs/adr/`. | The red-green cycles finish and the test suite passes. |
| 5. Review | Run `/code-review` against the base commit or branch. It reviews the diff in parallel along two axes: coding standards and the originating spec or ticket. | Review findings, resolved back in step 4 before shipping. | Tests, `/code-review`, and `labkit doctor` all pass. |
| 6. Ship and sharpen | Commit the work (or open a pull request, where `/pr` writes the body with proof). Run `/retro` when a session hit friction so mechanical mistakes become checks and judgement calls move into `AGENTS.md` or standards. | Commits, updated `Status:` lines on resolved tickets, and a sharper setup for the next run. | Working tree is clean, and remaining ideas are filed in `.scratch/`. |

Keep steps 2 and 3 in one unbroken context window so the interview, spec, and tickets share the same thinking. Clear context before each `/implement` ticket; the ticket file, `CONTEXT.md`, and `docs/adr/` carry everything the next agent needs.

If a question in step 2 cannot be answered without running code, detour through a throwaway prototype: run `/handoff` to write `.scratch/handoffs/<YYYY-MM-DD>-<slug>.md`, open a fresh session to run `/prototype` on a `prototype/<name>` branch, and `/handoff` what you learned back into the decision thread.

When new behaviour comes up mid-build, file it in `.scratch/` or return to step 2 first so new scope starts with a decision and updated terms.

## Every sitting

Begin every sitting with `/session-begin` and close it with `/session-end`, whichever step of the workflow you are in and whichever agent tool you open.

- **`/session-begin`** reads the clock, creates `.scratch/sessions/<YYYY-MM-DD-HHMM>-<agent>.md`, checks the last closed record's `Next` list, uncommitted work, unclosed sessions, the wayfinder frontier, open tickets, handoffs, and `labkit doctor`, and proposes one action you can start in under two minutes. When the `focus` profile is installed, it turns on `i-have-adhd` for the session.
- **`/session-end`** records the end time and duration, ties every item in `Done` to proof (a commit, path, resolved ticket, or passing command), moves any unrecorded decision or term from the chat into `docs/adr/` or `CONTEXT.md`, writes a numbered `Next` list, and asks before committing.

## Other entry points

Not every task starts from a blank feature idea:

- **Unsure which skill fits:** Run `/ask-matt`. It routes your situation to the right skill or flow.
- **Hard bug or regression:** Run `/diagnosing-bugs` to get a single failing reproduction command before theorising, fix it with a regression test, and run `/retro` so the environment catches that class of bug next time.
- **Incoming bugs and requests:** Run `/triage` on raw issues you did not produce with `/to-tickets`. It verifies them and prepares `ready-for-agent` or `ready-for-human` tickets for step 4.
- **Codebase upkeep:** Run `/improve-codebase-architecture` to find shallow modules worth deepening (using `/codebase-design`), then take a chosen candidate into step 2.
- **Blocked on another person or manual setup:** Run `/to-questionnaire` when someone else holds the answers, or let `/wizard` generate an interactive bash script for dashboards, secrets, and manual cutovers.
- **Keeping workspaces current:** Run `labkit upgrade` in the `labkit` repo to advance pinned skill commits, `labkit sync` in a workspace to pull kit or profile changes, and `labkit doctor` after editing `AGENTS.md`, a skill, or the layout.

## Changing the diagram

Edit `NODES`, `SIDE`, and the edge lists in `docs/workflow_diagram.py`, then run:

```sh
python3 docs/workflow_diagram.py
```

It needs only Python 3 and rewrites `docs/workflow.svg`.
