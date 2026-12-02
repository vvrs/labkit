<p align="center"><img src="assets/banner.svg" alt="labkit" width="100%"></p>

# labkit

Set up a project folder so that any coding agent can open it and know the project: Claude Code, Codex, Cursor, Antigravity, and whatever comes next. Everything the agents need is in the folder, in one place per fact. Nothing important lives only in a chat.

```sh
mkdir MyLab && cd MyLab
labkit init --purpose "One paragraph on what this lab is for."
# open the folder in any agent, then:  /grill-with-docs <the project's goal>
```

## Install

```sh
git clone <this repo> ~/labkit
ln -s ~/labkit/labkit ~/.local/bin/labkit
```

labkit is one Python file. It needs Python 3.11+ and `git`, and has no Python dependencies.

## What a workspace gets

| Path | Kind | Purpose |
|---|---|---|
| `AGENTS.md` | owned | The one instruction file. Keep it short: pointers, not content. |
| `CONTEXT.md` | owned | Glossary. Starts as a stub with a `labkit:bootstrap` marker. |
| `docs/adr/` | owned | Decisions and their reasons. |
| `docs/agents/` | owned | How the skills find the tracker, the triage labels, and the domain docs. |
| `.scratch/` | owned | Specs, tickets, `sessions/` and `handoffs/`. Committed, so every agent sees the same queue. |
| `.agents/skills/` | managed + local | Skills from the kit (listed in `.labkit.json`) plus any you add for this project. |
| `CLAUDE.md`, `GEMINI.md`, `.claude/skills` | managed | Adapters: one-line `@AGENTS.md` imports and a symlink. Never put content here. |
| `.agents/workflows/<skill>.md` | managed, opt-in | Workflow adapter: one workflow per user-invoked skill, pointing at its `SKILL.md`. Off by default. |
| `.labkit.json` | managed | Profiles, tools, source pins, and the hash of each managed skill as installed. |

**Owned** files are written once and are yours; labkit never overwrites them. **Managed** files follow the kit. `sync` updates them, but if you edited a managed skill in place, sync keeps your copy and tells you.

Codex, Cursor and Antigravity read `AGENTS.md` and `.agents/skills/` natively. Claude Code needs a `CLAUDE.md` that imports `AGENTS.md`, and a `.claude/skills` link. Antigravity also reads `GEMINI.md`.

The Antigravity IDE's `/` menu lists skills, including ones marked `disable-model-invocation: true`. If your version lists only workflows, switch on the workflow adapter: uncomment the `workflows` line under `[adapters.antigravity]` in `kit.toml` and run `labkit sync`. labkit then writes, for each user-invoked skill, a workflow file that tells the agent to read the skill and follow it. Each file carries a `labkit:workflow` marker; sync regenerates and removes only files that have it, so hand-written workflows are never touched. Comment the line out again and the next sync removes the generated files.

## Commands

| Command | What it does |
|---|---|
| `labkit init [DIR]` | Sets up an empty directory: template, skills, adapters, `git init -b main`, then runs `doctor`. |
| `labkit adopt [DIR]` | The same for an existing workspace. It only adds files that are missing. |
| `labkit sync [DIR] [--profiles a,b] [--tools x,y] [--force]` | Brings a workspace up to the current kit. It also adds or removes profiles and tools. |
| `labkit upgrade [SOURCE...]` | Moves the pinned skill sources in `kit.toml` to their latest commit and checks that every skill still installs. Then run `sync` in each workspace. |
| `labkit doctor [DIR]` | Checks for drift (see below). |

`init`, `adopt`, `sync` and `upgrade` take `-n` for a dry run.

`doctor` reports:
- instruction files other than `AGENTS.md`, and shims that grew content
- paths in `AGENTS.md` that don't exist
- skills tied to one tool, and skills that point at `/skills` that aren't installed
- managed skills edited in place, and skills with a newer kit version
- gaps in ADR numbering, and a `CONTEXT.md` that was never filled in

## Sessions

Start each sitting with `/session-begin`. It reads the clock and opens a record in `.scratch/sessions/`. It also gathers the state (the last session's Next list, uncommitted work, sessions left open, the wayfinder frontier) and leads with one action you can start in two minutes.

End with `/session-end`. It writes the end time, the duration, what was done with proof (commits, paths, tickets), what is still open, and a numbered Next list. It also moves any unrecorded decision or term into an ADR or `CONTEXT.md`. Both skills are in `core`, and the record format is `skills/session-end/RECORD-FORMAT.md`.

For replies shaped for a reader with ADHD, add the `focus` profile (`--profiles focus`). It installs [i-have-adhd](https://github.com/ayghri/i-have-adhd), and `/session-begin` turns it on for every session in that workspace.

See [`docs/workflow.md`](docs/workflow.md) for the full workflow from `labkit init` through deciding, slicing tickets, TDD, review, and closing out.

## Where skills come from

Apart from `session-begin` and `session-end` in [`skills/`](skills/), labkit includes no skill text. [`kit.toml`](kit.toml) lists git sources pinned to a commit and maps each skill to a folder in one of them. On install, labkit fetches the source into `~/.cache/labkit` and copies the skill folder into the workspace. It adds the source's `LICENSE` to each installed skill and then applies any `[[patches]]`.

The default sources, all MIT:

- [mattpocock/skills](https://github.com/mattpocock/skills): the engineering and productivity skills (grilling, domain modeling, specs, tickets, TDD, wayfinder, handoff, and more)
- [vercel-labs/skills](https://github.com/vercel-labs/skills): `find-skills`, in the `extras` profile
- [kunchenguid/lavish-axi](https://github.com/kunchenguid/lavish-axi): `lavish`, in the `extras` profile
- [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd): `i-have-adhd`, in the `focus` profile

There is one patch. `handoff` writes into `.scratch/handoffs/` instead of the OS temp folder, because a handoff in `/tmp` is invisible to the next agent. A patch that stops matching after an upgrade is reported, and that skill installs unpatched.

## Changing the kit

- **Use another skill source.** Add a `[sources.<name>]` table, the entries under `[skills]`, and a profile, then run `labkit sync`.
- **Change an upstream skill for every project.** Add a `[[patches]]` entry; don't edit the installed copy.
- **Add a skill for one project only** (for example `px4-sitl`). Create it in that workspace's `.agents/skills/`. labkit leaves it alone.
- **Support a new agent tool.** Find out which instruction file and skills folder it reads.
  - If it reads `AGENTS.md` and `.agents/skills/`, add an empty `[adapters.<tool>]` table.
  - Otherwise, put the shim file and the link in that table.
  - Then run `labkit sync --tools ...,<tool>`.
- **Template changes** reach new workspaces only. Owned files belong to the project after `init`.

## Tests

```sh
python3 -m unittest discover -s tests
```

The tests run offline against a throwaway local git repo.

## Credits

The `docs/agents/` templates are adapted from mattpocock/skills (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

MIT. See [LICENSE](LICENSE).
