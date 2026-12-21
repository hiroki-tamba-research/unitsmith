"""Conversion tests, including round-trips."""

import unittest
from fractions import Fraction

from unitsmith import evaluate, evaluate_and_format, UnitSmithError


def fmt(text):
    return evaluate_and_format(text)


def value_in(text):
    q, target = evaluate(text)
    from unitsmith.parser import convert

    return convert(q, target) if target else q.value


class TestConversions(unittest.TestCase):
    def test_kmh_to_ms(self):
        """60 km/h == 50/3 m/s exactly."""
        self.assertEqual(fmt("60 km/h to m/s"), "50/3 m/s")

    def test_ms_to_kmh(self):
        """10 m/s == 36 km/h."""
        self.assertEqual(fmt("10 m/s to km/h"), "36 km/h")

    def test_speed_round_trip(self):
        """km/h -> m/s -> km/h returns the original value exactly."""
        self.assertEqual(value_in("90 km/h to m/s"), 25)
        self.assertEqual(fmt("25 m/s to km/h"), "90 km/h")

    def test_length_round_trip(self):
        """mi -> km -> mi is exact (factors are rational)."""
        km = value_in("3 mi to km")
        self.assertEqual(km, Fraction(4828032, 1000000))
        self.assertEqual(fmt("%s km to mi" % km), "3 mi")

    def test_mass_round_trip(self):
        """lb -> g -> lb is exact."""
        g = value_in("2 lb to g")
        self.assertEqual(fmt("%s g to lb" % g), "2 lb")

    def test_volume_conversion(self):
        """2 l == 2000 ml."""
        self.assertEqual(fmt("2 l to ml"), "2000 ml")

    def test_volume_to_cubic_metres(self):
        """1500 l == 1.5 m^3 via composition target."""
        self.assertEqual(fmt("1500 l to m^3"), "1.5 m^3")

    def test_area_conversion(self):
        """1 m^2 == 10000 cm^2."""
        self.assertEqual(fmt("1 m^2 to cm^2"), "10000 cm^2")

    def test_convert_dimensionless_to_unit_rejected(self):
        """5 to km: dimensionless cannot become length."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 to km")

    def test_convert_incompatible_rejected(self):
        """5 m to s is an error naming both dimensions."""
        with self.assertRaises(UnitSmithError) as ctx:
            evaluate("5 m to s")
        self.assertIn("length", str(ctx.exception))
        self.assertIn("time", str(ctx.exception))

    def test_convert_to_unknown_unit(self):
        """5 m to furlong: unknown target unit."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 m to furlong")

    def test_convert_missing_target(self):
        """'5 m to' with nothing after 'to' is an error."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 m to")

    def test_convert_expression(self):
        """Conversion applies to a whole expression: (2+3) km to m."""
        self.assertEqual(fmt("(2 + 3) km to m"), "5000 m")

    def test_double_conversion_rejected(self):
        """'5 m to km to cm' has trailing garbage: error."""
        with self.assertRaises(UnitSmithError):
            evaluate("5 m to km to cm")

    def test_energy_like_composition(self):
        """5 kg*m^2/s^2 stays in coherent SI."""
        self.assertEqual(fmt("5 kg*m^2/s^2"), "5 kg*m^2/s^2")

    def test_time_conversion_chain(self):
        """1 day to ms == 86400000 ms."""
        self.assertEqual(fmt("1 day to ms"), "86400000 ms")


class TestPrecision(unittest.TestCase):
    def test_thirds_sum_exactly(self):
        """1/3 + 1/3 + 1/3 == 1 exactly (the Fraction guarantee)."""
        self.assertEqual(fmt("1/3 + 1/3 + 1/3"), "1")

    def test_decimal_addition_exact(self):
        """0.1 + 0.2 == 0.3 exactly, unlike binary float."""
        self.assertEqual(fmt("0.1 + 0.2"), "0.3")

    def test_large_exact_integer_power(self):
        """2^64 is exact."""
        self.assertEqual(fmt("2^64"), "18446744073709551616")

    def test_fraction_power_exact(self):
        """(2/3)^3 == 8/27."""
        self.assertEqual(fmt("(2/3)^3"), "8/27")

    def test_approx_propagates(self):
        """sqrt(2) * 3 stays approximate."""
        self.assertTrue(fmt("sqrt(2) * 3").startswith("≈"))

    def test_exact_stays_exact_through_units(self):
        """1/3 m + 1/3 m + 1/3 m == 1 m exactly."""
        self.assertEqual(fmt("1/3 m + 1/3 m + 1/3 m"), "1 m")


if __name__ == "__main__":
    unittest.main()
