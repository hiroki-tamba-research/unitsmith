"""Dimensional analysis tests."""

import unittest
from fractions import Fraction

from unitsmith import evaluate, evaluate_and_format, UnitSmithError


def fmt(text):
    return evaluate_and_format(text)


class TestDimensionAlgebra(unittest.TestCase):
    def test_add_same_dimension(self):
        """3 km + 500 m == 3500 m in coherent SI."""
        self.assertEqual(fmt("3 km + 500 m"), "3500 m")

    def test_add_incompatible(self):
        """Length plus time is an error naming both dimensions."""
        with self.assertRaises(UnitSmithError) as ctx:
            evaluate("3 m + 2 s")
        self.assertIn("length", str(ctx.exception))
        self.assertIn("time", str(ctx.exception))

    def test_subtract_incompatible(self):
        """Mass minus length is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 kg - 1 m")

    def test_multiply_composes(self):
        """2 m * 3 m == 6 m^2."""
        self.assertEqual(fmt("2 m * 3 m"), "6 m^2")

    def test_divide_composes(self):
        """100 m / 10 s == 10 m/s."""
        self.assertEqual(fmt("100 m / 10 s"), "10 m/s")

    def test_force_dimension(self):
        """kg*m/s^2 composes through multiplication and division."""
        self.assertEqual(fmt("2 kg * 3 m / 1 s^2"), "6 kg*m/s^2")

    def test_same_dimension_division_is_dimensionless(self):
        """10 m / 4 m == 2.5 with no unit."""
        self.assertEqual(fmt("10 m / 4 m"), "2.5")

    def test_power_scales_dimensions(self):
        """(3 m)^2 == 9 m^2."""
        self.assertEqual(fmt("(3 m)^2"), "9 m^2")

    def test_negative_power(self):
        """(2 s)^-1 == 0.5 1/s."""
        self.assertEqual(fmt("(2 s)^-1"), "0.5 1/s")

    def test_sqrt_of_square_dimension(self):
        """sqrt(16 m^2) == 4 m."""
        self.assertEqual(fmt("sqrt(16 m^2)"), "4 m")

    def test_sqrt_odd_dimension_rejected(self):
        """sqrt of metres (odd exponent) is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("sqrt(4 m)")

    def test_scalar_times_quantity(self):
        """2 * 3 km == 6000 m."""
        self.assertEqual(fmt("2 * 3 km"), "6000 m")

    def test_quantity_times_scalar(self):
        """3 km * 2 == 6000 m (unit parser must not eat the * 2)."""
        self.assertEqual(fmt("3 km * 2"), "6000 m")

    def test_compound_unit_literal(self):
        """9.8 m/s^2 parses as one quantity."""
        q, _ = evaluate("9.8 m/s^2")
        self.assertEqual(q.dims, (1, 0, -2, 0))
        self.assertEqual(q.value, Fraction(49, 5))

    def test_compound_unit_times_quantity(self):
        """3 m/s * 2 s == 6 m: compound unit then real multiplication."""
        self.assertEqual(fmt("3 m/s * 2 s"), "6 m")

    def test_volume_from_length_cubed(self):
        """(2 m)^3 == 8 m^3."""
        self.assertEqual(fmt("(2 m)^3"), "8 m^3")

    def test_dimensionless_power_of_quantity_zero(self):
        """(5 m)^0 == 1 dimensionless."""
        self.assertEqual(fmt("(5 m)^0"), "1")

    def test_exponent_must_be_dimensionless(self):
        """2^(3 m) is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("2^(3 m)")

    def test_fractional_power_fractional_dimension(self):
        """(4 m)^(1/2) would give m^0.5: error, use sqrt."""
        with self.assertRaises(UnitSmithError):
            evaluate("(4 m)^(1/2)")

    def test_fractional_power_ok_when_integral(self):
        """(16 m^2)^(1/2) == 4 m via float path, marked approx."""
        self.assertEqual(fmt("(16 m^2)^(1/2)"), "≈4 m")

    def test_min_incompatible_dimensions(self):
        """min(1 m, 1 s) is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("min(1 m, 1 s)")


class TestUnitRegistry(unittest.TestCase):
    def test_m_is_metre_not_minute(self):
        """Ambiguity decision: 'm' is metre; 'min' is minute."""
        q, _ = evaluate("1 m")
        self.assertEqual(q.dims, (1, 0, 0, 0))
        q, _ = evaluate("1 min")
        self.assertEqual(q.dims, (0, 0, 1, 0))

    def test_inch_exact(self):
        """1 in == 0.0254 m exactly."""
        self.assertEqual(fmt("1 in to mm"), "25.4 mm")

    def test_mile_exact(self):
        """1 mi == 1609.344 m exactly."""
        self.assertEqual(fmt("1 mi to m"), "1609.344 m")

    def test_pound_exact(self):
        """1 lb == 0.45359237 kg exactly."""
        self.assertEqual(fmt("1 lb to kg"), "0.45359237 kg")

    def test_ounce_is_sixteenth_pound(self):
        """16 oz == 1 lb."""
        self.assertEqual(fmt("16 oz to lb"), "1 lb")

    def test_tonne(self):
        """1 t == 1000 kg ('t' is tonne, documented)."""
        self.assertEqual(fmt("1 t to kg"), "1000 kg")

    def test_day(self):
        """1 day == 24 h."""
        self.assertEqual(fmt("1 day to h"), "24 h")

    def test_litre_case_variants(self):
        """Both 'l' and 'L' are the litre."""
        self.assertEqual(fmt("1 l to ml"), "1000 ml")
        self.assertEqual(fmt("1 L to ml"), "1000 ml")

    def test_unknown_unit_named(self):
        """Unknown unit error names the unit."""
        with self.assertRaises(UnitSmithError) as ctx:
            evaluate("3 furlong")
        self.assertIn("furlong", str(ctx.exception))

    def test_unit_exponent_cap(self):
        """m^13 exceeds the unit-exponent cap: clean error."""
        with self.assertRaises(UnitSmithError):
            evaluate("1 m^13")

    def test_unit_exponent_must_be_integer(self):
        """m^1.5 is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("1 m^1.5")


if __name__ == "__main__":
    unittest.main()
