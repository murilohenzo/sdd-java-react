import importlib.util
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "sync_claude_skills", Path(__file__).resolve().parents[1] / "sync_claude_skills.py"
)
syncer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(syncer)


class SyncClaudeSkillsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skill("alfa", "Primeira.")

    def skill(self, name, description):
        path = self.root / ".agents" / "skills" / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n\n# Corpo\n", encoding="utf-8")
        return path

    def generated(self, name):
        return self.root / ".claude" / "skills" / name / "SKILL.md"

    def test_pointer_keeps_metadata_and_links_to_the_original(self):
        syncer.sync(self.root)
        text = self.generated("alfa").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: alfa\ndescription: Primeira.\n---\n"))
        self.assertNotIn("# Corpo", text)
        self.assertTrue((self.generated("alfa").parent / "../../../.agents/skills/alfa/SKILL.md").resolve().is_file())
        self.assertEqual([], syncer.sync(self.root, check=True))

    def test_check_reports_without_writing(self):
        self.assertEqual(1, len(syncer.sync(self.root, check=True)))
        self.assertFalse(self.generated("alfa").exists())
        syncer.sync(self.root)
        self.skill("alfa", "Mudou.")
        self.assertEqual(1, len(syncer.sync(self.root, check=True)))
        self.assertIn("Primeira.", self.generated("alfa").read_text(encoding="utf-8"))

    def test_only_generated_orphans_are_removed(self):
        original = self.skill("beta", "Segunda.")
        syncer.sync(self.root)
        original.unlink()
        manual = self.generated("minha")
        manual.parent.mkdir()
        manual.write_text("---\nname: minha\ndescription: x\n---\n", encoding="utf-8")
        syncer.sync(self.root)
        self.assertFalse(self.generated("beta").exists())
        self.assertTrue(manual.is_file())

    def test_handwritten_skill_with_the_same_name_is_not_overwritten(self):
        manual = self.generated("alfa")
        manual.parent.mkdir(parents=True)
        manual.write_text("minha versão", encoding="utf-8")
        with self.assertRaises(SystemExit):
            syncer.sync(self.root)
        self.assertEqual("minha versão", manual.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
