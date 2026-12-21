"""Hostile-input tests: every case must fail cleanly with a specific
UnitSmithError, never a traceback, hang, or crash."""

import unittest

from unitsmith import evaluate, UnitSmithError


def assert_clean_error(case, text, needle=None):
    with case.assertRaises(UnitSmithError) as ctx:
        evaluate(text)
    if needle:
        case.assertIn(needle, str(ctx.exception))
    return ctx.exception


class TestHostileInputs(unittest.TestCase):
    def test_empty_string(self):
        """Empty input is a named error."""
        assert_clean_error(self, "", "empty")

    def test_whitespace_only(self):
        """Whitespace-only input is a named error."""
        assert_clean_error(self, "   \t  ", "empty")

    def test_unbalanced_open_paren(self):
        """'(3 + 4' reports the missing close paren."""
        assert_clean_error(self, "(3 + 4", "missing ')'")

    def test_unbalanced_close_paren(self):
        """'3 + 4)' reports the unexpected close paren."""
        assert_clean_error(self, "3 + 4)", "unexpected ')'")

    def test_lone_close_paren(self):
        """')' alone is an error, not a crash."""
        assert_clean_error(self, ")")

    def test_lone_open_paren(self):
        """'(' alone is an error, not a crash."""
        assert_clean_error(self, "(")

    def test_empty_parens(self):
        """'()' has no expression inside: error."""
        assert_clean_error(self, "()")

    def test_unknown_unit(self):
        """Unknown units are named."""
        assert_clean_error(self, "5 blargh", "blargh")

    def test_division_by_zero(self):
        """1/0 is a named error."""
        assert_clean_error(self, "1/0", "division by zero")

    def test_division_by_computed_zero(self):
        """1/(2-2) is also division by zero."""
        assert_clean_error(self, "1/(2-2)", "division by zero")

    def test_zero_pow_zero(self):
        """0^0 is undefined: error, documented decision."""
        assert_clean_error(self, "0^0", "0^0")

    def test_zero_negative_power(self):
        """0^-1 is an error."""
        assert_clean_error(self, "0^-1")

    def test_negative_sqrt(self):
        """sqrt(-1) is an error (no complex numbers)."""
        assert_clean_error(self, "sqrt(-1)", "negative")

    def test_negative_base_fractional_power(self):
        """(-8)^(1/3) is rejected rather than returning a complex/NaN."""
        assert_clean_error(self, "(-8)^(1/3)")

    def test_extremely_long_input(self):
        """Input over the length cap is rejected before parsing."""
        assert_clean_error(self, "1+" * 6000 + "1", "too long")

    def test_deeply_nested_parens(self):
        """500 nested parens hit the depth cap, not RecursionError."""
        assert_clean_error(self, "(" * 500 + "1" + ")" * 500, "too deeply")

    def test_deep_unary_chain(self):
        """A long unary-minus chain within limits still evaluates."""
        from unitsmith import evaluate_and_format

        self.assertEqual(evaluate_and_format("-" * 50 + "5"), "5")

    def test_huge_exponent(self):
        """2^100000 is rejected by the exponent cap, no hang."""
        assert_clean_error(self, "2^100000", "too large")

    def test_huge_exponent_via_power_tower(self):
        """(10^1000)^1000 is rejected by the result-size guard."""
        assert_clean_error(self, "(10^1000)^1000", "too large")

    def test_huge_literal(self):
        """A 5000-digit literal hits the token/length guard cleanly or
        evaluates; it must not crash. (Length cap: 10000, so this
        evaluates to a big integer; assert no exception type other
        than UnitSmithError escapes either way.)"""
        try:
            q, _ = evaluate("9" * 5000)
            self.assertEqual(q.dims, (0, 0, 0, 0))
        except UnitSmithError:
            pass

    def test_unicode_lookalike_unit(self):
        """Cyrillic 'м' instead of 'm' is rejected as non-ASCII."""
        assert_clean_error(self, "3 м", "non-ASCII")

    def test_unicode_degree_sign(self):
        """'20 °C' is rejected with guidance to use degC."""
        assert_clean_error(self, "20 °C", "non-ASCII")

    def test_fullwidth_digits(self):
        """Full-width digits are rejected, not silently parsed."""
        assert_clean_error(self, "３ + ４", "non-ASCII")

    def test_leading_garbage(self):
        """'@3' fails at the first character with a position."""
        exc = assert_clean_error(self, "@3")
        self.assertEqual(exc.position, 0)

    def test_trailing_garbage(self):
        """'3 +' ends mid-expression: error."""
        assert_clean_error(self, "3 +", "end of expression")

    def test_trailing_operator_after_unit(self):
        """'3 m *' is an error."""
        assert_clean_error(self, "3 m *")

    def test_two_numbers_in_a_row(self):
        """'3 4' is trailing garbage, not implicit multiplication."""
        assert_clean_error(self, "3 4")

    def test_implicit_multiplication_rejected(self):
        """'2(3+4)' is rejected; explicit * is required (documented)."""
        assert_clean_error(self, "2(3+4)")

    def test_bare_unit_rejected_with_guidance(self):
        """'m' alone errors and suggests '1 m'."""
        assert_clean_error(self, "m", "1 m")

    def test_comma_outside_function(self):
        """'3,4' is an error (comma is not a decimal separator)."""
        assert_clean_error(self, "3,4")

    def test_decimal_comma_not_silently_accepted(self):
        """'3,5 m' must not be read as 3.5 m."""
        assert_clean_error(self, "3,5 m")

    def test_semicolon_rejected(self):
        """'3;4' is an error."""
        assert_clean_error(self, "3;4")

    def test_null_byte_rejected(self):
        """An embedded NUL is an unexpected character."""
        assert_clean_error(self, "3\x00+4")

    def test_error_carries_position(self):
        """Errors point at the offending character."""
        exc = assert_clean_error(self, "3 m + 2 s")
        self.assertIsNotNone(exc.position)

    def test_to_without_expression(self):
        """'to km' alone is an error."""
        assert_clean_error(self, "to km")

    def test_function_without_parens(self):
        """'sqrt 4' requires parentheses."""
        assert_clean_error(self, "sqrt 4")

    def test_unclosed_function(self):
        """'sqrt(4' reports the missing close paren."""
        assert_clean_error(self, "sqrt(4")

    def test_many_tokens_cap(self):
        """Thousands of small tokens hit the token cap cleanly."""
        assert_clean_error(self, "1" + "+1" * 3000, "too many tokens")

    def test_power_of_zero_quantity(self):
        """(0 m)^-1 is an error, not a crash."""
        assert_clean_error(self, "(0 m)^-1")

    def test_sqrt_of_zero_dimensioned(self):
        """sqrt(0 m^2) == 0 m."""
        from unitsmith import evaluate_and_format

        self.assertEqual(evaluate_and_format("sqrt(0 m^2)"), "0 m")


if __name__ == "__main__":
    unittest.main()
