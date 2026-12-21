"""Unit registry and dimension algebra.

Dimensions are tuples of exponents over four base dimensions:
(length, mass, time, temperature). A quantity's value is always stored
in coherent SI base units (metre, kilogram, second, kelvin) so that
arithmetic never needs conversion factors mid-computation.

Each registered unit maps a name to (dims, factor) where factor is an
exact Fraction converting the unit to SI base. Temperature units are
affine (they have an offset), so they carry (dims, a, b) with
kelvin = a * value + b, plus a flag marking them as absolute
temperatures.

Ambiguity decisions (documented, deterministic):
- "m" is the metre. The minute is "min" only.
- "t" is the tonne. Time has no single-letter alias "t".
- "l" and "L" are both the litre.
- "in" is the inch.
- Temperatures are "K", "degC", "degF" (ASCII only).
"""

from fractions import Fraction

LENGTH = (1, 0, 0, 0)
MASS = (0, 1, 0, 0)
TIME = (0, 0, 1, 0)
TEMP = (0, 0, 0, 1)
DIMENSIONLESS = (0, 0, 0, 0)

DIM_NAMES = ("length", "mass", "time", "temperature")
BASE_SYMBOLS = ("m", "kg", "s", "K")


class Unit:
    __slots__ = ("name", "dims", "factor", "offset", "absolute_temp")

    def __init__(self, name, dims, factor, offset=Fraction(0), absolute_temp=False):
        self.name = name
        self.dims = dims
        self.factor = factor
        self.offset = offset
        self.absolute_temp = absolute_temp


def _u(name, dims, factor):
    return Unit(name, dims, Fraction(factor))


UNITS = {}


def _register(unit):
    UNITS[unit.name] = unit


# Length (base: metre). Imperial factors are exact by definition.
_register(_u("mm", LENGTH, Fraction(1, 1000)))
_register(_u("cm", LENGTH, Fraction(1, 100)))
_register(_u("m", LENGTH, 1))
_register(_u("km", LENGTH, 1000))
_register(_u("in", LENGTH, Fraction(254, 10000)))       # 25.4 mm exact
_register(_u("ft", LENGTH, Fraction(3048, 10000)))      # 0.3048 m exact
_register(_u("yd", LENGTH, Fraction(9144, 10000)))      # 0.9144 m exact
_register(_u("mi", LENGTH, Fraction(1609344, 1000)))    # 1609.344 m exact

# Mass (base: kilogram).
_register(_u("g", MASS, Fraction(1, 1000)))
_register(_u("kg", MASS, 1))
_register(_u("t", MASS, 1000))
_register(_u("lb", MASS, Fraction(45359237, 100000000)))  # 0.45359237 kg exact
_register(_u("oz", MASS, Fraction(45359237, 1600000000)))  # lb / 16

# Time (base: second).
_register(_u("ms", TIME, Fraction(1, 1000)))
_register(_u("s", TIME, 1))
_register(_u("min", TIME, 60))
_register(_u("h", TIME, 3600))
_register(_u("day", TIME, 86400))

# Volume (base: cubic metre). "m3" is also reachable by composition.
_register(_u("ml", (3, 0, 0, 0), Fraction(1, 1000000)))
_register(_u("l", (3, 0, 0, 0), Fraction(1, 1000)))
_register(_u("L", (3, 0, 0, 0), Fraction(1, 1000)))

# Temperature (base: kelvin, affine).
_register(Unit("K", TEMP, Fraction(1), Fraction(0), absolute_temp=True))
_register(Unit("degC", TEMP, Fraction(1), Fraction(27315, 100), absolute_temp=True))
# kelvin = (degF + 459.67) * 5/9 = degF * 5/9 + 45967/180
_register(Unit("degF", TEMP, Fraction(5, 9), Fraction(45967, 180), absolute_temp=True))


def dims_add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def dims_sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dims_scale(a, k):
    return tuple(x * k for x in a)


def describe_dims(dims):
    """Human-readable dimension, e.g. 'length/time' or 'dimensionless'."""
    if dims == DIMENSIONLESS:
        return "dimensionless"
    num = []
    den = []
    for name, exp in zip(DIM_NAMES, dims):
        if exp > 0:
            num.append(name if exp == 1 else "%s^%d" % (name, exp))
        elif exp < 0:
            den.append(name if exp == -1 else "%s^%d" % (name, -exp))
    text = "*".join(num) if num else "1"
    if den:
        text += "/" + "*".join(den)
    return text


def canonical_unit_string(dims):
    """Coherent SI unit string for a dimension tuple, e.g. 'kg*m/s^2'.
    Display order is mass, length, time, temperature (SI convention),
    independent of the internal tuple order."""
    if dims == DIMENSIONLESS:
        return ""
    num = []
    den = []
    ordered = [(BASE_SYMBOLS[i], dims[i]) for i in (1, 0, 2, 3)]
    for sym, exp in ordered:
        if exp > 0:
            num.append(sym if exp == 1 else "%s^%d" % (sym, exp))
        elif exp < 0:
            den.append(sym if exp == -1 else "%s^%d" % (sym, -exp))
    text = "*".join(num) if num else "1"
    if den:
        text += "/" + "*".join(den)
    return text
