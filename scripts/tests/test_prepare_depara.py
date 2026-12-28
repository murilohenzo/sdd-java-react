import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "prepare_depara", Path(__file__).resolve().parents[1] / "prepare_depara.py"
)
prepare_depara = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare_depara)


class PrepareDeparaTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.out = Path(temp.name) / "repo", Path(temp.name) / "copia"
        self.write("app.txt", "antes\n")
        self.write("app/tasks/prd-a/spec.md", "# Spec\n\n## Verificações\n\nTC-01\n\n## Resultado\n\n- TC-01 — PASSOU\n\n### QA\n\nAPROVADO\n")
        self.write("app/tasks/prd-b/task_1.md", "# Tarefa\n\n## Execução\n\nPassou tudo.\n\n## Notas\n\nManter.\n")
        self.write("app/tasks/prd-b/qa.md", "APROVADO\n")
        self.write("app/tasks/prd-b/evidences/log.txt", "ok\n")
        self.write("docs/qa.md", "Guia de QA\n")
        self.write(".gitignore", "target/\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "base")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.out / name).read_text(encoding="utf-8")

    def test_conclusions_stay_out(self):
        _, removed = prepare_depara.prepare(self.root, self.out)
        self.assertEqual(["app/tasks/prd-b/evidences/log.txt", "app/tasks/prd-b/qa.md"], removed)
        spec = self.read("app/tasks/prd-a/spec.md")
        self.assertIn("TC-01\n", spec)
        self.assertNotIn("PASSOU", spec)
        self.assertNotIn("APROVADO", spec)
        task = self.read("app/tasks/prd-b/task_1.md")
        self.assertNotIn("Passou tudo", task)
        self.assertIn("Manter.", task)
        self.assertEqual("Guia de QA\n", self.read("docs/qa.md"))
        self.assertFalse((self.out / ".git").exists())

    def test_current_state_and_diff(self):
        self.write("app.txt", "depois\n")
        self.write("novo.txt", "novo\n")
        self.write("target/saida.txt", "gerado\n")
        self.write("app/tasks/prd-a/spec.md", "# Spec alterada\n")
        prepare_depara.prepare(self.root, self.out, base="HEAD")
        self.assertEqual("depois\n", self.read("app.txt"))
        self.assertTrue((self.out / "novo.txt").is_file())
        self.assertFalse((self.out / "target").exists())
        diff = self.read("depara.diff")
        self.assertIn("+depois", diff)
        self.assertIn("+novo", diff)
        self.assertNotIn("saida.txt", diff)
        self.assertNotIn("Spec alterada", diff)
        status = subprocess.run(["git", "status", "--short"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertIn("?? novo.txt", status, "o índice do usuário não pode mudar")

    def test_diff_may_be_limited_to_the_delivery(self):
        self.write("app.txt", "depois\n")
        self.write("docs/qa.md", "Outro assunto\n")
        prepare_depara.prepare(self.root, self.out, base="HEAD", paths=["app.txt"])
        self.assertIn("+depois", self.read("depara.diff"))
        self.assertNotIn("Outro assunto", self.read("depara.diff"))
        self.assertEqual("Outro assunto\n", self.read("docs/qa.md"))

    def test_exclude_removes_earlier_conclusions(self):
        prepare_depara.prepare(self.root, self.out, exclude=["docs"])
        self.assertFalse((self.out / "docs").exists())

    def test_destination_must_be_empty_and_outside(self):
        with self.assertRaises(SystemExit):
            prepare_depara.prepare(self.root, self.root / "copia")
        self.out.mkdir()
        (self.out / "x").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            prepare_depara.prepare(self.root, self.out)


if __name__ == "__main__":
    unittest.main()
