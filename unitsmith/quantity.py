"""Quantities: exact arithmetic with dimensional analysis.

Precision decision: values are fractions.Fraction whenever the inputs
are rational, so 1/3 + 1/3 + 1/3 is exactly 1. Float is used only when
the true result is irrational (sqrt of a non-square, non-integer
powers); such results carry approx=True and are printed with a
leading approx sign.

Temperature handling: a quantity with temperature dimension is either
an absolute temperature (a point on the scale, e.g. 20 degC) or a
temperature difference (e.g. the result of 30 degC - 20 degC). Rules:
- absolute + absolute  -> error
- absolute - absolute  -> difference
- absolute +/- difference -> absolute
- difference - absolute -> error
- difference +/- difference -> difference
- multiplying, dividing, or raising an absolute temperature to a
  power -> error (scale points do not multiply)
- differences multiply and divide like ordinary quantities.
"""

import math
from fractions import Fraction

from .errors import UnitSmithError
from .units import TEMP, DIMENSIONLESS, dims_add, dims_sub, dims_scale, describe_dims

MAX_EXPONENT = 1000
# Guard against memory blowup from repeated squaring of huge rationals:
# refuse results whose numerator or denominator would exceed this size.
MAX_RESULT_BITS = 200000


def _check_size(value, pos=None):
    if isinstance(value, Fraction):
        bits = value.numerator.bit_length() + value.denominator.bit_length()
        if bits > MAX_RESULT_BITS:
            raise UnitSmithError("result is too large to represent exactly", pos)
    elif isinstance(value, float):
        if math.isinf(value) or math.isnan(value):
            raise UnitSmithError("result is out of range", pos)
    return value


class Quantity:
    __slots__ = ("value", "dims", "absolute_temp", "approx")

    def __init__(self, value, dims=DIMENSIONLESS, absolute_temp=False, approx=False):
        self.value = value
        self.dims = dims
        self.absolute_temp = absolute_temp
        self.approx = approx or isinstance(value, float)

    # -- helpers ------------------------------------------------------
    def _is_temp(self):
        return self.dims == TEMP

    def _require_same_dims(self, other, verb, pos):
        if self.dims != other.dims:
            raise UnitSmithError(
                "cannot %s %s and %s: incompatible dimensions"
                % (verb, describe_dims(self.dims), describe_dims(other.dims)),
                pos,
            )

    def _reject_absolute(self, verb, pos):
        if self.absolute_temp:
            raise UnitSmithError(
                "cannot %s an absolute temperature; convert it to a "
                "difference first (subtract another temperature)" % verb,
                pos,
            )

    # -- arithmetic ---------------------------------------------------
    def add(self, other, pos=None):
        self._require_same_dims(other, "add", pos)
        if self._is_temp():
            if self.absolute_temp and other.absolute_temp:
                raise UnitSmithError(
                    "cannot add two absolute temperatures; subtract them "
                    "to get a temperature difference",
                    pos,
                )
            absolute = self.absolute_temp or other.absolute_temp
        else:
            absolute = False
        return Quantity(
            _check_size(self.value + other.value, pos),
            self.dims,
            absolute,
            self.approx or other.approx,
        )

    def sub(self, other, pos=None):
        self._require_same_dims(other, "subtract", pos)
        if self._is_temp():
            if self.absolute_temp and other.absolute_temp:
                absolute = False  # point minus point is a difference
            elif not self.absolute_temp and other.absolute_temp:
                raise UnitSmithError(
                    "cannot subtract an absolute temperature from a "
                    "temperature difference",
                    pos,
                )
            else:
                absolute = self.absolute_temp
        else:
            absolute = False
        return Quantity(
            _check_size(self.value - other.value, pos),
            self.dims,
            absolute,
            self.approx or other.approx,
        )

    def mul(self, other, pos=None):
        self._reject_absolute("multiply", pos)
        other._reject_absolute("multiply", pos)
        return Quantity(
            _check_size(self.value * other.value, pos),
            dims_add(self.dims, other.dims),
            False,
            self.approx or other.approx,
        )

    def div(self, other, pos=None):
        self._reject_absolute("divide", pos)
        other._reject_absolute("divide", pos)
        if other.value == 0:
            raise UnitSmithError("division by zero", pos)
        return Quantity(
            _check_size(self.value / other.value, pos),
            dims_sub(self.dims, other.dims),
            False,
            self.approx or other.approx,
        )

    def neg(self):
        return Quantity(-self.value, self.dims, self.absolute_temp, self.approx)

    def power(self, exponent, pos=None):
        self._reject_absolute("raise to a power", pos)
        if exponent.dims != DIMENSIONLESS:
            raise UnitSmithError("exponent must be dimensionless", pos)
        e = exponent.value
        if isinstance(e, Fraction) and e.denominator == 1:
            k = int(e)
            if abs(k) > MAX_EXPONENT:
                raise UnitSmithError(
                    "exponent %d is too large (limit %d)" % (k, MAX_EXPONENT), pos
                )
            if self.value == 0 and k == 0:
                raise UnitSmithError("0^0 is undefined", pos)
            if self.value == 0 and k < 0:
                raise UnitSmithError("zero cannot be raised to a negative power", pos)
            # Estimate result size before computing: bits grow ~ |k| * bits(base).
            if isinstance(self.value, Fraction):
                est = abs(k) * (
                    self.value.numerator.bit_length()
                    + self.value.denominator.bit_length()
                    + 1
                )
                if est > MAX_RESULT_BITS:
                    raise UnitSmithError("result is too large to represent exactly", pos)
            return Quantity(
                _check_size(self.value ** k, pos),
                dims_scale(self.dims, k),
                False,
                self.approx,
            )
        # Non-integer exponent: float path, dimensions must stay integral.
        ef = float(e)
        if abs(ef) > MAX_EXPONENT:
            raise UnitSmithError("exponent magnitude is too large", pos)
        new_dims = []
        for d in self.dims:
            scaled = d * ef
            if abs(scaled - round(scaled)) > 1e-9:
                raise UnitSmithError(
                    "power %s would produce a fractional dimension; "
                    "use sqrt for square roots" % format_number(e),
                    pos,
                )
            new_dims.append(int(round(scaled)))
        base = float(self.value)
        if base == 0 and ef == 0:
            raise UnitSmithError("0^0 is undefined", pos)
        if base < 0:
            raise UnitSmithError(
                "negative base with a non-integer exponent is not a real number", pos
            )
        if base == 0 and ef < 0:
            raise UnitSmithError("zero cannot be raised to a negative power", pos)
        try:
            result = base ** ef
        except OverflowError:
            raise UnitSmithError("result is out of range", pos)
        return Quantity(_check_size(result, pos), tuple(new_dims), False, True)

    def sqrt(self, pos=None):
        self._reject_absolute("take the square root of", pos)
        if any(d % 2 != 0 for d in self.dims):
            raise UnitSmithError(
                "square root requires even dimension exponents, got %s"
                % describe_dims(self.dims),
                pos,
            )
        if self.value < 0:
            raise UnitSmithError("square root of a negative number", pos)
        new_dims = tuple(d // 2 for d in self.dims)
        if isinstance(self.value, Fraction):
            num_root = math.isqrt(self.value.numerator)
            den_root = math.isqrt(self.value.denominator)
            if num_root * num_root == self.value.numerator and (
                den_root * den_root == self.value.denominator
            ):
                return Quantity(Fraction(num_root, den_root), new_dims, False, self.approx)
        return Quantity(math.sqrt(float(self.value)), new_dims, False, True)

    def compare_key(self, other, pos=None):
        """Validate comparability for min/max and return (self, other)."""
        self._require_same_dims(other, "compare", pos)
        if self._is_temp() and self.absolute_temp != other.absolute_temp:
            raise UnitSmithError(
                "cannot compare an absolute temperature with a temperature difference",
                pos,
            )
        return self.value, other.value


def format_number(value):
    """Format a Fraction exactly when possible, else as p/q."""
    if isinstance(value, float):
        if value == int(value) and abs(value) < 1e16:
            return str(int(value))
        return "%.10g" % value
    if value.denominator == 1:
        return str(value.numerator)
    # Terminating decimal iff denominator factors are only 2 and 5.
    den = value.denominator
    twos = fives = 0
    while den % 2 == 0:
        den //= 2
        twos += 1
    while den % 5 == 0:
        den //= 5
        fives += 1
    if den == 1:
        places = max(twos, fives)
        scaled = value * (10 ** places)
        digits = str(abs(scaled.numerator)).rjust(places + 1, "0")
        text = digits[:-places] + "." + digits[-places:]
        text = text.rstrip("0").rstrip(".")
        return ("-" if value < 0 else "") + text
    return "%d/%d" % (value.numerator, value.denominator)
