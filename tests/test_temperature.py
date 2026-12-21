"""Temperature affine-rule tests: absolute points vs differences."""

import unittest
from fractions import Fraction

from unitsmith import evaluate, evaluate_and_format, UnitSmithError


def fmt(text):
    return evaluate_and_format(text)


class TestTemperatureConversion(unittest.TestCase):
    def test_freezing_point(self):
        """0 degC == 273.15 K exactly."""
        self.assertEqual(fmt("0 degC to K"), "273.15 K")

    def test_boiling_point_fahrenheit(self):
        """212 degF == 100 degC."""
        self.assertEqual(fmt("212 degF to degC"), "100 degC")

    def test_minus_forty_crossing(self):
        """-40 degC == -40 degF (the crossover point)."""
        self.assertEqual(fmt("-40 degC to degF"), "-40 degF")

    def test_kelvin_to_celsius(self):
        """300 K == 26.85 degC."""
        self.assertEqual(fmt("300 K to degC"), "26.85 degC")

    def test_absolute_prints_in_kelvin_by_default(self):
        """Without 'to', an absolute temperature prints in kelvin."""
        self.assertEqual(fmt("20 degC"), "293.15 K")


class TestTemperatureArithmetic(unittest.TestCase):
    def test_add_two_absolutes_rejected(self):
        """20 degC + 10 degC is meaningless: error."""
        with self.assertRaises(UnitSmithError) as ctx:
            evaluate("20 degC + 10 degC")
        self.assertIn("absolute", str(ctx.exception))

    def test_subtract_absolutes_gives_difference(self):
        """30 degC - 20 degC == 10 K difference."""
        self.assertEqual(fmt("30 degC - 20 degC"), "10 K (difference)")

    def test_absolute_plus_difference(self):
        """20 degC + (30 degC - 25 degC) == 25 degC == 298.15 K."""
        self.assertEqual(fmt("20 degC + (30 degC - 25 degC)"), "298.15 K")

    def test_absolute_minus_difference(self):
        """20 degC - (30 degC - 25 degC) == 15 degC == 288.15 K."""
        self.assertEqual(fmt("20 degC - (30 degC - 25 degC)"), "288.15 K")

    def test_difference_minus_absolute_rejected(self):
        """(30 degC - 20 degC) - 5 degC: difference minus point is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("(30 degC - 20 degC) - 5 degC")

    def test_difference_plus_difference(self):
        """Differences add: 10 K diff + 5 K diff == 15 K diff."""
        self.assertEqual(
            fmt("(30 degC - 20 degC) + (25 degC - 20 degC)"), "15 K (difference)"
        )

    def test_difference_conversion_scales_only(self):
        """A 10 degC difference is an 18 degF difference (no offset)."""
        self.assertEqual(fmt("(30 degC - 20 degC) to degF"), "18 degF")

    def test_difference_in_fahrenheit(self):
        """212 degF - 32 degF == 100 K difference."""
        self.assertEqual(fmt("212 degF - 32 degF"), "100 K (difference)")

    def test_multiply_absolute_rejected(self):
        """2 * 20 degC: scaling a scale point is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("2 * 20 degC")

    def test_divide_absolutes_rejected(self):
        """300 K / 150 K is an error, not 2."""
        with self.assertRaises(UnitSmithError):
            evaluate("300 K / 150 K")

    def test_power_of_absolute_rejected(self):
        """(20 degC)^2 is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("(20 degC)^2")

    def test_sqrt_of_absolute_rejected(self):
        """sqrt(300 K) is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("sqrt(300 K)")

    def test_difference_multiplies(self):
        """A difference times a scalar is fine: 2 * 10 K diff == 20 K diff."""
        self.assertEqual(fmt("2 * (30 degC - 20 degC)"), "20 K (difference)")

    def test_difference_over_time(self):
        """Heating rate: 10 K diff / 2 s == 5 K/s."""
        self.assertEqual(fmt("(30 degC - 20 degC) / 2 s"), "5 K/s")

    def test_min_of_absolutes(self):
        """min(20 degC, 300 K) compares points: 20 degC wins."""
        self.assertEqual(fmt("min(20 degC, 300 K)"), "293.15 K")

    def test_compare_absolute_with_difference_rejected(self):
        """min(20 degC, 10 K diff) mixes kinds: error."""
        with self.assertRaises(UnitSmithError):
            evaluate("min(20 degC, 30 degC - 20 degC)")

    def test_temperature_in_compound_unit_rejected(self):
        """'5 degC/s' as a literal compound is rejected; use a difference."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 degC/s")

    def test_below_absolute_zero_is_arithmetic_not_error(self):
        """-300 degC converts to -26.85 K: the calculator reports the
        arithmetic result; physical plausibility is the user's call
        (documented limitation)."""
        self.assertEqual(fmt("-300 degC to K"), "-26.85 K")


if __name__ == "__main__":
    unittest.main()
