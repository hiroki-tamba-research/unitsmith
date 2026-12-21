# UnitSmith

A dimensional expression calculator: arithmetic with physical units,
exact rational precision, and clean errors for hostile input.

**Discipline: Precision** (Code Olympics Winter Championship 2026).

## Run it

```sh
python3 -m unitsmith "3 km + 500 m to km"      # 3.5 km
python3 -m unitsmith "60 km/h to m/s"          # 50/3 m/s
python3 -m unitsmith "100 degC - 32 degF"      # 100 K (difference)
python3 -m unitsmith "sqrt(16 m^2)"            # 4 m
printf "1+1\n3 m + 2 s\n2+2\n" | python3 -m unitsmith   # batch mode
```

Batch mode reads one expression per stdin line, prints one result (or
one `error: ...` line) per input line, never stops at a bad line, and
exits 1 if any line failed. Single mode exits 1 on error, 2 on usage
errors. No traceback is ever printed.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

169 tests, standard library only (no pytest needed). Test files:
parser/arithmetic, dimension algebra, temperature rules, conversions
and round-trips, hostile inputs, CLI behaviour and error stability.

## What it does

- Numbers: integers, decimals, scientific notation. Operators
  `+ - * / ^` (power is right-associative), parentheses, unary minus,
  functions `sqrt`, `abs`, `min`, `max`.
- Units: length (mm, cm, m, km, in, ft, yd, mi), mass (g, kg, t, lb,
  oz), time (ms, s, min, h, day), volume (ml, l, L, and m^3 by
  composition), temperature (K, degC, degF). Compound units compose:
  `9.8 m/s^2`, `60 km/h`, `5 kg*m^2/s^2`.
- Conversion: `expr to unit`, compound targets allowed
  (`60 km/h to m/s`). Results print in coherent SI unless converted.
- Exactness: values are `fractions.Fraction` whenever inputs are
  rational, so `1/3 + 1/3 + 1/3` is exactly `1` and `0.1 + 0.2` is
  exactly `0.3`. Float is used only for irrational results (sqrt of a
  non-square, non-integer powers); those print with a leading `≈`.
  Non-terminating rationals print as fractions (`50/3 m/s`), never as
  silently rounded decimals.

## Main design decisions

- **Dimensions are exponent tuples** over (length, mass, time,
  temperature). Values are stored in coherent SI, so arithmetic never
  carries conversion factors. Adding incompatible dimensions is a
  named error; multiplication/division compose; powers scale; sqrt
  requires even exponents.
- **Temperature is affine, not just scaled.** A temperature quantity
  is either an absolute point or a difference. Absolute + absolute is
  an error; absolute − absolute is a difference; points cannot be
  multiplied, divided, or powered; differences behave like ordinary
  quantities. Converting a difference scales only (a 10 degC
  difference is an 18 degF difference); converting a point applies
  the offset. `-40 degC` means (−40) degC, not −(40 degC in kelvin).
- **Ambiguities are decided once and documented:** `m` is the metre
  (minute is `min`), `t` is the tonne, `in` is the inch, `l`/`L` are
  the litre. `1/3 m` is (1/3) m (fraction literal binds before the
  unit). `3 m * 2` is (3 m)·2, while `3 m/s` is one compound unit;
  the unit chain only continues past `*` or `/` when an identifier
  follows. Implicit multiplication (`2(3+4)`) is rejected; write `*`.
- **Hostile input is a first-class case.** Caps on input length
  (10,000 chars), token count (2,000), parenthesis depth (100),
  exponent magnitude (1,000), and exact-result size (200,000 bits)
  turn hangs and memory blowups into clean errors. Every failure is a
  specific message with a character position where sensible.
- **ASCII only.** Unicode lookalikes (Cyrillic м, full-width digits,
  the degree sign) are rejected with guidance instead of being
  silently misread; write `degC`.

## Edge cases covered (each has a named test)

Empty and whitespace-only input; unbalanced parentheses both ways;
empty parentheses; unknown units and functions; division by zero
(including computed zero); 0^0 (undefined, by decision); 0 to a
negative power; sqrt of negatives; negative base with fractional
power; overlong input; 500-deep nesting (depth cap, no
RecursionError); huge exponents and power towers (size guard);
5000-digit literals; unicode lookalikes; leading/trailing garbage;
two numbers in a row; implicit multiplication; bare units; decimal
commas (rejected, not misread); NUL bytes; `to` without an
expression or target; incompatible conversions; temperature kind
mixing (point vs difference) in add/subtract/min/max; temperature
units inside compound units; dimensioned exponents; fractional
dimensions from fractional powers; batch mode continuing past bad
lines; deterministic error messages.

## Known limitations (honest list)

- Temperatures below absolute zero are not rejected: `-300 degC`
  converts to `-26.85 K`. The calculator reports arithmetic results;
  physical plausibility is the user's call.
- No complex numbers, no logarithms or trigonometry, no percentage
  operator, no user-defined units or variables.
- `min`/`max` compare quantities but there is no boolean/comparison
  syntax in expressions.
- Approximate (float) results print 10 significant digits; exactness
  beyond that needs the exact path.
- A unit chain like `3 m / s` reads as the compound unit m/s rather
  than "3 m divided by an unnamed second quantity"; bare units are
  never quantities (write `1 s`).

## AI-use disclosure

AI coding assistants were used to write the code and the tests for
this entry. The entrant reviewed the result and can explain the code.
The program itself uses no AI, no network, and no third-party
packages: Python 3 standard library only.

## Layout

- `unitsmith/lexer.py` — tokenizer with input caps and ASCII policy
- `unitsmith/units.py` — unit registry and dimension algebra
- `unitsmith/quantity.py` — exact arithmetic and temperature rules
- `unitsmith/parser.py` — recursive-descent parser, evaluation, output
- `unitsmith/cli.py` — single and batch command-line modes
- `unitsmith/errors.py` — the one error type; messages carry positions
- `tests/` — unittest suite (169 tests)
- `demo.txt` — recorded demo transcript (working proof)
