"""
Tests for the output that ParserElement.run_tests produces for post_parse
callbacks and for unexpected exceptions raised in parse actions.
"""

import io
import unittest

import pyparsing as pp


class TestRunTestsOutput(unittest.TestCase):
    def run_quietly(self, expr, tests, **kwargs):
        return expr.run_tests(tests, file=io.StringIO(), **kwargs)

    def output_lines(self, expr, tests, **kwargs):
        buffer = io.StringIO()
        expr.run_tests(tests, file=buffer, **kwargs)
        return buffer.getvalue().splitlines()

    def test_post_parse_returning_string_is_printed(self):
        lines = self.output_lines(
            pp.Word(pp.nums), "123", post_parse=lambda s, r: f"got {r[0]}"
        )
        self.assertIn("got 123", lines)

    def test_post_parse_returning_none_dumps_result(self):
        lines = self.output_lines(
            pp.Word(pp.nums), "123", post_parse=lambda s, r: None
        )
        self.assertIn("['123']", lines)

    def test_post_parse_returning_parse_results_dumps_them(self):
        lines = self.output_lines(
            pp.Word(pp.nums),
            "123",
            post_parse=lambda s, r: pp.ParseResults(["x"]),
        )
        self.assertIn("['x']", lines)

    def test_post_parse_raising_reports_failure(self):
        def broken_post_parse(s, r):
            raise ValueError("boom")

        lines = self.output_lines(
            pp.Word(pp.nums), "123", post_parse=broken_post_parse
        )
        self.assertIn("['123']", lines)
        self.assertIn("broken_post_parse failed: ValueError: boom", lines)

    def test_parse_failure_reports_fail_line(self):
        success, _ = self.run_quietly(pp.Word(pp.nums), "abc", failure_tests=True)
        lines = self.output_lines(pp.Word(pp.nums), "abc")
        self.assertTrue(success)
        self.assertTrue(any(line.startswith("FAIL: Expected W:(0-9)") for line in lines))

    def test_fatal_parse_failure_is_marked_fatal(self):
        expr = pp.Literal("a") - pp.Word(pp.nums)
        lines = self.output_lines(expr, "a x")
        self.assertTrue(any(line.startswith("FAIL: (FATAL) ") for line in lines))

    def test_multiline_string_is_split_into_stripped_tests(self):
        _, results = self.run_quietly(pp.Word(pp.nums), "  1 \n  22\n")
        self.assertEqual([test for test, _ in results], ["1", "22"])

    def test_exception_in_parse_action_names_the_action(self):
        def failing_action(t):
            raise ZeroDivisionError("bad")

        expr = pp.Word(pp.nums).add_parse_action(failing_action)
        success, results = self.run_quietly(expr, "123")
        lines = self.output_lines(expr, "123")
        self.assertFalse(success)
        self.assertIsInstance(results[0][1], ZeroDivisionError)
        self.assertIn(
            "FAIL-EXCEPTION (raised in parse action 'failing_action'):"
            " ZeroDivisionError: bad",
            lines,
        )


if __name__ == "__main__":
    unittest.main()
