import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import TimeoutExpired
from agent import DEFAULT_MODEL, SYSTEM_INSTRUCTION
from coding_tools import build_tools
from reproduce import check


class ToolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "src").mkdir()
        self.snapshot, self.read, self.write, self.run_code = build_tools(self.root)

    def test_reproduction(self):
        before, after = check()
        self.assertEqual(before, 14)
        self.assertAlmostEqual(after, 15.29)

    def test_snapshot(self):
        self.write("src/a.py", "x" * 36001)
        self.write("src/b.py", "pass")
        self.assertEqual(self.snapshot()["files"], {"src/a.py": "x" * 36000})

    def test_io(self):
        self.write("src/sample.py", "import sys\nprint(sys.argv[1], input())\n")
        self.assertIn("import sys", self.read("src/sample.py")["result"])
        result = self.run_code(path="src/sample.py", args=["Hi"], stdin="ADK\n")
        self.assertEqual(result, {"exit_code": 0, "stdout": "Hi ADK\n", "stderr": ""})

    def test_test_failure_is_visible(self):
        r = self.run_code(code="assert 1 == 2")
        self.assertNotEqual(r["exit_code"], 0)
        self.assertIn("AssertionError", r["stderr"])

    def test_timeout(self):
        with patch("coding_tools.subprocess.run", side_effect=TimeoutExpired("test", 5)):
            self.assertEqual(self.run_code(code="pass")["exit_code"], 124)

    def test_inputs(self):
        self.assertIn("error", self.run_code())
        self.assertIn("error", self.run_code(code="pass", path="src/a.py"))
        self.assertTrue(self.read("../other")["result"].startswith("Error"))
        self.assertTrue(self.write("../other", "ignored")["result"].startswith("Error"))

    def test_configuration(self):
        self.assertEqual(DEFAULT_MODEL, "gemini-3.1-flash-lite")
        self.assertIn("run_python", SYSTEM_INSTRUCTION)


if __name__ == "__main__":
    unittest.main()
