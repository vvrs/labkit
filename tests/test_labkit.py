"""End-to-end tests for labkit. Offline: skills come from a throwaway local git repo.

    python3 -m unittest discover -s tests
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

LABKIT = Path(__file__).resolve().parents[1] / "labkit"
ADAPTERS = '''
[adapters.claude]
links = { ".claude/skills" = "../.agents/skills" }
files = { "CLAUDE.md" = "@AGENTS.md\\n" }
[adapters.codex]
[adapters.antigravity]
files = { "GEMINI.md" = "@AGENTS.md\\n" }
workflows = { dir = ".agents/workflows", prefix = "" }
[defaults]
profiles = ["core"]
tools = ["claude", "codex", "antigravity"]
'''


def sh(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class LabkitTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="labkit-test-"))
        self.src = self.tmp / "upstream"
        self.write(self.src / "LICENSE", "MIT License\n")
        self.write(self.src / "skills/alpha/SKILL.md",
                   "---\nname: alpha\ndescription: Alpha.\n---\nThen run `/beta`.\n")
        self.write(self.src / "skills/beta/SKILL.md",
                   "---\nname: beta\ndescription: Beta.\n---\nSave to the temporary directory, please.\n")
        self.write(self.src / "skills/gamma/SKILL.md",
                   "---\nname: gamma\ndescription: >-\n  Gamma, folded\n  over two lines.\ndisable-model-invocation: true\n---\nG\n")
        sh("git", "init", "-q", "-b", "main", cwd=self.src)
        sh("git", "config", "uploadpack.allowAnySHA1InWant", "true", cwd=self.src)
        self.commit("v1")
        self.config = self.tmp / "kit.toml"
        self.write_config(self.head())
        self.ws = self.tmp / "ws"
        self.ws.mkdir()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    # ---------------------------------------------------------------- helpers

    def write(self, p: Path, text: str) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, msg: str) -> None:
        sh("git", "add", "-A", cwd=self.src)
        sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg, cwd=self.src)

    def head(self) -> str:
        return sh("git", "rev-parse", "HEAD", cwd=self.src)

    def write_config(self, ref: str, pattern: str = "Save to the temporary directory[^\\\\n]*") -> None:
        self.write(self.config, f'''
[sources.up]
repo = "{self.src}"
ref = "{ref}"
track = "HEAD"
[skills]
alpha = "up:skills/alpha"
beta  = "up:skills/beta"
gamma = "up:skills/gamma"
[[patches]]
skill = "beta"
file = "SKILL.md"
pattern = "{pattern}"
replace = "Save it in .scratch/handoffs/."
[profiles]
core = ["alpha", "beta"]
more = ["gamma"]
''' + ADAPTERS)

    def run_labkit(self, *args: str, ok: int | None = 0) -> subprocess.CompletedProcess:
        env = dict(os.environ, LABKIT_CONFIG=str(self.config), LABKIT_CACHE=str(self.tmp / "cache"), NO_COLOR="1")
        r = subprocess.run([str(LABKIT), *args], cwd=self.ws, env=env, capture_output=True, text=True)
        if ok is not None:
            self.assertEqual(r.returncode, ok, r.stdout + r.stderr)
        return r

    def skill(self, name: str) -> Path:
        return self.ws / ".agents/skills" / name / "SKILL.md"

    # ---------------------------------------------------------------- tests

    def test_init_builds_one_source_of_truth(self) -> None:
        out = self.run_labkit("init", "--purpose", "A test lab.").stdout
        self.assertIn("0 failing", out)
        self.assertEqual((self.ws / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        self.assertEqual(os.readlink(self.ws / ".claude/skills"), "../.agents/skills")
        self.assertIn("A test lab.", (self.ws / "AGENTS.md").read_text())
        self.assertTrue((self.ws / ".gitignore").is_file())
        self.assertTrue((self.ws / ".git").is_dir())
        self.assertEqual((self.ws / ".agents/skills/alpha/LICENSE").read_text(), "MIT License\n")
        self.assertIn(".scratch/handoffs/", self.skill("beta").read_text())
        self.assertFalse(self.skill("gamma").exists())
        lock = json.loads((self.ws / ".labkit.json").read_text())
        self.assertEqual(sorted(lock["skills"]), ["alpha", "beta"])
        self.assertEqual(lock["sources"], {"up": self.head()})

    def test_init_refuses_a_non_empty_directory(self) -> None:
        self.write(self.ws / "notes.md", "mine")
        r = self.run_labkit("init", ok=2)
        self.assertIn("labkit adopt", r.stdout)

    def test_adopt_keeps_owned_files(self) -> None:
        self.write(self.ws / "AGENTS.md", "# Mine\n")
        self.run_labkit("adopt")
        self.assertEqual((self.ws / "AGENTS.md").read_text(), "# Mine\n")
        self.assertTrue((self.ws / "CONTEXT.md").is_file())

    def test_sync_keeps_local_edits_until_forced(self) -> None:
        self.run_labkit("init")
        self.skill("alpha").write_text(self.skill("alpha").read_text() + "local\n")
        out = self.run_labkit("sync").stdout
        self.assertIn("skill alpha differs from the kit; kept the local copy", out)
        self.assertIn("skill alpha was edited here", out)
        self.run_labkit("sync", "--force")
        self.assertNotIn("local", self.skill("alpha").read_text())

    def test_sync_follows_a_new_pin(self) -> None:
        self.run_labkit("init")
        self.write(self.src / "skills/alpha/SKILL.md", "---\nname: alpha\ndescription: Alpha 2.\n---\nv2\n")
        self.commit("v2")
        self.write_config(self.head())
        self.assertIn("newer kit version", self.run_labkit("doctor").stdout)
        self.assertIn("update skill alpha", self.run_labkit("sync").stdout)
        self.assertIn("v2", self.skill("alpha").read_text())

    def test_upgrade_moves_the_pin_to_track(self) -> None:
        old = self.head()
        self.write(self.src / "skills/gamma/SKILL.md", "---\nname: gamma\ndescription: G2.\n---\nG2\n")
        self.commit("v2")
        self.write_config(old)
        self.run_labkit("upgrade")
        self.assertIn(self.head(), self.config.read_text())
        self.assertNotIn(old, self.config.read_text())

    def test_profiles_and_tools_can_be_removed(self) -> None:
        self.run_labkit("init", "--profiles", "more")
        self.assertTrue(self.skill("gamma").exists())
        out = self.run_labkit("sync", "--profiles", "", "--tools", "claude,codex").stdout
        self.assertIn("remove skill gamma", out)
        self.assertFalse(self.skill("gamma").exists())
        self.assertFalse((self.ws / "GEMINI.md").exists())
        self.assertTrue((self.ws / "CLAUDE.md").exists())

    def test_project_local_skills_are_untouched(self) -> None:
        self.run_labkit("init")
        self.write(self.ws / ".agents/skills/px4-sitl/SKILL.md", "---\nname: px4-sitl\ndescription: SITL.\n---\n")
        out = self.run_labkit("sync").stdout
        self.assertIn("1 project-local", out)
        self.assertTrue((self.ws / ".agents/skills/px4-sitl").is_dir())

    def test_doctor_fails_when_a_shim_grows_content(self) -> None:
        self.run_labkit("init")
        (self.ws / "CLAUDE.md").write_text("@AGENTS.md\nAlways use tabs.\n")
        out = self.run_labkit("doctor", ok=1).stdout
        self.assertIn("instructions are forking", out)

    def test_doctor_flags_stray_instructions_and_missing_skills(self) -> None:
        self.run_labkit("init")
        self.write(self.ws / ".cursorrules", "rules")
        shutil.rmtree(self.ws / ".agents/skills/beta")
        out = self.run_labkit("doctor").stdout
        self.assertIn(".cursorrules is an instruction file outside AGENTS.md", out)
        self.assertIn("sends the agent to `/beta`, which the kit offers but this workspace lacks", out)
        self.assertIn("managed skill beta is missing", out)

    def test_kit_local_skills_install_with_their_files(self) -> None:
        text = self.config.read_text().replace('gamma = "up:skills/gamma"',
                                               'gamma = "up:skills/gamma"\nsession-end = "kit:skills/session-end"')
        self.config.write_text(text.replace('core = ["alpha", "beta"]', 'core = ["alpha", "beta", "session-end"]'))
        self.run_labkit("init")
        self.assertTrue((self.ws / ".agents/skills/session-end/RECORD-FORMAT.md").is_file())
        self.assertFalse((self.ws / ".agents/skills/session-end/LICENSE").exists())

    def test_doctor_reports_sessions_left_open(self) -> None:
        self.run_labkit("init")
        self.write(self.ws / ".scratch/sessions/2026-01-01-0900-x.md", "Started: t\nStatus: open\n")
        self.write(self.ws / ".scratch/sessions/2026-01-02-0900-x.md", "Started: t\nStatus: open\n")
        out = self.run_labkit("doctor").stdout
        self.assertIn("1 earlier session record(s) never closed: 2026-01-01-0900-x.md", out)

    def test_user_invoked_skills_get_workflow_shims(self) -> None:
        self.run_labkit("init", "--profiles", "more")
        wf = self.ws / ".agents/workflows/gamma.md"
        text = wf.read_text()
        self.assertIn('description: "Gamma, folded over two lines."', text)
        self.assertIn("Read `.agents/skills/gamma/SKILL.md` and follow it.", text)
        self.assertFalse((self.ws / ".agents/workflows/alpha.md").exists())
        self.assertIn("1 workflow shims", self.run_labkit("doctor").stdout)

    def test_workflow_shims_follow_skills_and_spare_hand_written_ones(self) -> None:
        self.run_labkit("init", "--profiles", "more")
        mine = self.ws / ".agents/workflows/deploy.md"
        self.write(mine, "---\ndescription: Mine.\n---\nDeploy.\n")
        out = self.run_labkit("sync", "--profiles", "").stdout
        self.assertIn("remove workflow .agents/workflows/gamma.md", out)
        self.assertFalse((self.ws / ".agents/workflows/gamma.md").exists())
        self.assertTrue(mine.exists())
        self.run_labkit("sync", "--profiles", "more", "--tools", "claude,codex")
        self.assertFalse((self.ws / ".agents/workflows/gamma.md").exists())
        self.assertTrue(mine.exists())

    def test_switching_the_workflow_adapter_off_removes_its_shims(self) -> None:
        self.run_labkit("init", "--profiles", "more")
        self.assertTrue((self.ws / ".agents/workflows/gamma.md").exists())
        self.config.write_text(self.config.read_text().replace('workflows = { dir = ".agents/workflows", prefix = "" }\n', ""))
        self.assertIn("remove workflow .agents/workflows/gamma.md", self.run_labkit("sync").stdout)
        self.assertFalse((self.ws / ".agents/workflows/gamma.md").exists())

    def test_doctor_flags_a_stale_workflow_shim(self) -> None:
        self.run_labkit("init", "--profiles", "more")
        shutil.rmtree(self.ws / ".agents/skills/gamma")
        self.assertIn("points at a skill that is gone", self.run_labkit("doctor").stdout)

    def test_stale_patch_is_reported_and_skill_installs_unpatched(self) -> None:
        self.write_config(self.head(), pattern="text that is not there")
        out = self.run_labkit("init").stdout
        self.assertIn("patch on beta/SKILL.md no longer matches upstream", out)
        self.assertIn("temporary directory", self.skill("beta").read_text())


if __name__ == "__main__":
    unittest.main()
