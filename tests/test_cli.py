"""CLI tests: single mode, batch mode, exit codes, no tracebacks."""

import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

from unitsmith.cli import main


def run_cli(argv, stdin_text=""):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch("sys.stdin", io.StringIO(stdin_text)):
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestSingleMode(unittest.TestCase):
    def test_single_success(self):
        """Single expression prints result, exit 0."""
        code, out, err = run_cli(["3 km + 500 m to km"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "3.5 km")
        self.assertEqual(err, "")

    def test_single_error_exit_1(self):
        """Bad expression: error on stderr, exit 1, no traceback."""
        code, out, err = run_cli(["3 m + 2 s"])
        self.assertEqual(code, 1)
        self.assertIn("error:", err)
        self.assertNotIn("Traceback", err)

    def test_single_empty(self):
        """Empty argument is a clean error."""
        code, out, err = run_cli([""])
        self.assertEqual(code, 1)
        self.assertIn("empty", err)

    def test_too_many_args(self):
        """Unquoted multi-word input is a usage error (exit 2)."""
        code, out, err = run_cli(["3", "km"])
        self.assertEqual(code, 2)

    def test_help(self):
        """--help prints usage, exit 0."""
        code, out, err = run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("unitsmith", out)


class TestBatchMode(unittest.TestCase):
    def test_batch_all_good(self):
        """Batch: one result per line, exit 0."""
        code, out, err = run_cli([], "1+1\n2 m to cm\n")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["2", "200 cm"])

    def test_batch_continues_after_error(self):
        """A bad line does not stop the batch; exit 1 at the end."""
        code, out, err = run_cli([], "1+1\n3 m + 2 s\n2+2\n")
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertEqual(lines[0], "2")
        self.assertIn("error:", lines[1])
        self.assertEqual(lines[2], "4")

    def test_batch_skips_blank_lines(self):
        """Blank lines produce no output lines."""
        code, out, err = run_cli([], "\n1+1\n\n")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["2"])

    def test_batch_hostile_line_no_traceback(self):
        """Hostile batch lines yield error lines, never tracebacks."""
        code, out, err = run_cli([], "(((1\n2^99999\nsqrt(-1)\n")
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out + err)
        self.assertEqual(len(out.splitlines()), 3)

    def test_batch_flag(self):
        """--batch reads stdin even with no other args."""
        code, out, err = run_cli(["--batch"], "5*5\n")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "25")

    def test_batch_empty_stdin(self):
        """Empty stdin: no output, exit 0."""
        code, out, err = run_cli([], "")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")


class TestErrorStability(unittest.TestCase):
    def test_error_message_format(self):
        """Error rendering is 'error: <msg> (at position N)'."""
        code, out, err = run_cli(["3 blargh"])
        self.assertTrue(err.startswith("error: unknown unit 'blargh'"))
        self.assertIn("(at position 2)", err)

    def test_same_input_same_error(self):
        """Error messages are deterministic across runs."""
        _, _, err1 = run_cli(["1/0"])
        _, _, err2 = run_cli(["1/0"])
        self.assertEqual(err1, err2)


if __name__ == "__main__":
    unittest.main()
