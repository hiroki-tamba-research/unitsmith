"""Parser and arithmetic tests."""

import unittest
from fractions import Fraction

from unitsmith import evaluate, evaluate_and_format, UnitSmithError


def val(text):
    q, _ = evaluate(text)
    return q.value


class TestNumbers(unittest.TestCase):
    def test_integer(self):
        """Plain integer literal."""
        self.assertEqual(val("42"), 42)

    def test_decimal(self):
        """Decimal literal is exact: 0.1 is 1/10, not a float."""
        self.assertEqual(val("0.1"), Fraction(1, 10))

    def test_leading_dot_decimal(self):
        """'.5' parses as one half."""
        self.assertEqual(val(".5"), Fraction(1, 2))

    def test_trailing_dot_decimal(self):
        """'5.' parses as five."""
        self.assertEqual(val("5."), 5)

    def test_scientific(self):
        """Scientific notation 1.2e3 == 1200 exactly."""
        self.assertEqual(val("1.2e3"), 1200)

    def test_scientific_negative_exponent(self):
        """4E-2 == 1/25."""
        self.assertEqual(val("4E-2"), Fraction(1, 25))

    def test_number_glued_to_unit(self):
        """'3km' needs no space between number and unit."""
        self.assertEqual(val("3km"), 3000)

    def test_e_without_digits_is_unit_error(self):
        """'3e' does not swallow the e; 'e' is an unknown unit."""
        with self.assertRaises(UnitSmithError):
            evaluate("3e")


class TestOperators(unittest.TestCase):
    def test_precedence_mul_over_add(self):
        """2 + 3 * 4 == 14."""
        self.assertEqual(val("2 + 3 * 4"), 14)

    def test_parentheses_override(self):
        """(2 + 3) * 4 == 20."""
        self.assertEqual(val("(2 + 3) * 4"), 20)

    def test_power_right_associative(self):
        """2^3^2 == 2^(3^2) == 512, not 64."""
        self.assertEqual(val("2^3^2"), 512)

    def test_power_binds_tighter_than_mul(self):
        """2 * 3^2 == 18."""
        self.assertEqual(val("2 * 3^2"), 18)

    def test_unary_minus(self):
        """-5 + 3 == -2."""
        self.assertEqual(val("-5 + 3"), -2)

    def test_double_unary_minus(self):
        """--5 == 5."""
        self.assertEqual(val("--5"), 5)

    def test_unary_minus_before_paren(self):
        """-(3 + 4) == -7."""
        self.assertEqual(val("-(3 + 4)"), -7)

    def test_negative_exponent(self):
        """2^-2 == 1/4."""
        self.assertEqual(val("2^-2"), Fraction(1, 4))

    def test_division_is_exact_fraction(self):
        """1/3 stays a Fraction."""
        self.assertEqual(val("1/3"), Fraction(1, 3))

    def test_subtraction_left_associative(self):
        """10 - 4 - 3 == 3."""
        self.assertEqual(val("10 - 4 - 3"), 3)

    def test_division_left_associative(self):
        """100 / 10 / 2 == 5."""
        self.assertEqual(val("100 / 10 / 2"), 5)

    def test_whitespace_everywhere(self):
        """Extra whitespace is ignored."""
        self.assertEqual(val("  2   +   3 "), 5)


class TestFunctions(unittest.TestCase):
    def test_sqrt_exact(self):
        """sqrt(9) == 3 exactly."""
        self.assertEqual(val("sqrt(9)"), 3)

    def test_sqrt_fraction(self):
        """sqrt(1/4) == 1/2 exactly."""
        self.assertEqual(val("sqrt(1/4)"), Fraction(1, 2))

    def test_sqrt_irrational_is_approx(self):
        """sqrt(2) falls back to float and is marked approximate."""
        q, _ = evaluate("sqrt(2)")
        self.assertTrue(q.approx)
        self.assertAlmostEqual(q.value, 1.41421356, places=7)

    def test_sqrt_zero(self):
        """sqrt(0) == 0."""
        self.assertEqual(val("sqrt(0)"), 0)

    def test_abs(self):
        """abs(-7) == 7."""
        self.assertEqual(val("abs(-7)"), 7)

    def test_abs_of_quantity(self):
        """abs keeps dimensions: abs(-3 m) == 3 m."""
        self.assertEqual(evaluate_and_format("abs(-3 m)"), "3 m")

    def test_min_two_args(self):
        """min(3, 7) == 3."""
        self.assertEqual(val("min(3, 7)"), 3)

    def test_max_many_args(self):
        """max accepts more than two arguments."""
        self.assertEqual(val("max(1, 9, 4, 2)"), 9)

    def test_min_with_units(self):
        """min compares after SI conversion: min(2 km, 1500 m) is 1500 m."""
        self.assertEqual(evaluate_and_format("min(2 km, 1500 m)"), "1500 m")

    def test_nested_functions(self):
        """sqrt(abs(-16)) == 4."""
        self.assertEqual(val("sqrt(abs(-16))"), 4)

    def test_function_wrong_arity(self):
        """sqrt with two arguments is a clean error."""
        with self.assertRaises(UnitSmithError):
            evaluate("sqrt(1, 2)")

    def test_min_needs_two_args(self):
        """min with one argument is a clean error."""
        with self.assertRaises(UnitSmithError):
            evaluate("min(5)")

    def test_unknown_function(self):
        """An unknown name is not treated as a function."""
        with self.assertRaises(UnitSmithError):
            evaluate("sin(1)")


class TestFormatting(unittest.TestCase):
    def test_terminating_decimal(self):
        """1/4 prints as 0.25."""
        self.assertEqual(evaluate_and_format("1/4"), "0.25")

    def test_nonterminating_fraction(self):
        """1/3 prints as a fraction, not a rounded decimal."""
        self.assertEqual(evaluate_and_format("1/3"), "1/3")

    def test_approx_marker(self):
        """Approximate results carry the approx sign."""
        self.assertTrue(evaluate_and_format("sqrt(2)").startswith("≈"))

    def test_exact_has_no_approx_marker(self):
        """Exact results have no approx sign."""
        self.assertFalse(evaluate_and_format("sqrt(4)").startswith("≈"))

    def test_negative_fraction_format(self):
        """-1/3 prints with sign on the fraction."""
        self.assertEqual(evaluate_and_format("-1/3"), "-1/3")

    def test_decimal_trimming(self):
        """2.50 prints as 2.5 (no trailing zero)."""
        self.assertEqual(evaluate_and_format("2.50"), "2.5")


if __name__ == "__main__":
    unittest.main()
