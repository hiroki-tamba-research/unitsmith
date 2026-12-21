"""Recursive-descent parser and evaluator.

Grammar (informal):
  input    := expr ("to" unit_expr)? EOF
  expr     := term (("+" | "-") term)*
  term     := factor (("*" | "/") factor)*
  factor   := unary ("^" factor)?          # right-associative power
  unary    := "-" unary | primary
  primary  := NUMBER unit_expr?
            | "(" expr ")"
            | FUNC "(" expr ("," expr)* ")"
  unit_expr:= unit_atom (("*" | "/") unit_atom)*   # only continues
              while the next token after * or / is an identifier,
              so "3 m * 2" is (3 m) * 2, not a unit "m*2".
  unit_atom:= IDENT ("^" signed_int)?

Nesting depth is capped (MAX_DEPTH) so hostile input like 5000 open
parentheses produces a clean error instead of a RecursionError.
"""

from fractions import Fraction

from . import lexer
from .errors import UnitSmithError
from .quantity import Quantity, format_number
from .units import UNITS, TEMP, dims_add, dims_sub, dims_scale, canonical_unit_string

MAX_DEPTH = 100
FUNCTIONS = ("sqrt", "abs", "min", "max")


def parse_number(text, pos):
    """Exact Fraction for a lexer number token."""
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        raise UnitSmithError("invalid number %r" % text, pos)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0
        self.depth = 0

    # -- token helpers -------------------------------------------------
    def peek(self, ahead=0):
        j = min(self.i + ahead, len(self.tokens) - 1)
        return self.tokens[j]

    def advance(self):
        tok = self.tokens[self.i]
        if tok.kind != lexer.EOF:
            self.i += 1
        return tok

    def expect(self, kind, what):
        tok = self.peek()
        if tok.kind != kind:
            raise UnitSmithError("expected %s" % what, tok.pos)
        return self.advance()

    # -- entry point ---------------------------------------------------
    def parse_input(self):
        if self.peek().kind == lexer.EOF:
            raise UnitSmithError("empty expression", 0)
        result = self.parse_expr()
        target = None
        tok = self.peek()
        if tok.kind == lexer.IDENT and tok.text == "to":
            self.advance()
            target = self.parse_unit_expr(required=True)
            convert(result, target, tok.pos)  # validate compatibility now
        tok = self.peek()
        if tok.kind != lexer.EOF:
            if tok.kind == lexer.RPAREN:
                raise UnitSmithError("unbalanced parenthesis: unexpected ')'", tok.pos)
            raise UnitSmithError("unexpected %r after complete expression" % tok.text, tok.pos)
        return result, target

    # -- expressions ---------------------------------------------------
    def parse_expr(self):
        left = self.parse_term()
        while self.peek().kind == lexer.OP and self.peek().text in "+-":
            op = self.advance()
            right = self.parse_term()
            left = left.add(right, op.pos) if op.text == "+" else left.sub(right, op.pos)
        return left

    def parse_term(self):
        left = self.parse_factor()
        while self.peek().kind == lexer.OP and self.peek().text in "*/":
            op = self.advance()
            right = self.parse_factor()
            left = left.mul(right, op.pos) if op.text == "*" else left.div(right, op.pos)
        return left

    def parse_factor(self):
        base = self.parse_unary()
        if self.peek().kind == lexer.OP and self.peek().text == "^":
            op = self.advance()
            exponent = self.parse_factor()  # right-associative
            return base.power(exponent, op.pos)
        return base

    def parse_unary(self):
        tok = self.peek()
        if tok.kind == lexer.OP and tok.text == "-":
            self.advance()
            # A leading minus on a numeric literal applies to the number
            # before any affine unit offset, so -40 degC is (-40) degC,
            # not -(40 degC in kelvin).
            if self.peek().kind == lexer.NUMBER:
                return self.parse_primary(sign=-1)
            return self.parse_unary().neg()
        if tok.kind == lexer.OP and tok.text == "+":
            self.advance()
            return self.parse_unary()
        return self.parse_primary()

    def parse_primary(self, sign=1):
        tok = self.peek()
        if tok.kind == lexer.NUMBER:
            self.advance()
            value = sign * parse_number(tok.text, tok.pos)
            # Fraction literal before a unit: "1/3 m" is (1/3) m.
            if (
                self.peek().kind == lexer.OP
                and self.peek().text == "/"
                and self.peek(1).kind == lexer.NUMBER
                and self.peek(2).kind == lexer.IDENT
                and self.peek(2).text != "to"
            ):
                self.advance()
                den_tok = self.advance()
                den = parse_number(den_tok.text, den_tok.pos)
                if den == 0:
                    raise UnitSmithError("division by zero", den_tok.pos)
                value = value / den
            unit = self.try_parse_unit_expr()
            if unit is None:
                return Quantity(value)
            dims, factor, offset, absolute = unit
            si_value = value * factor + offset
            return Quantity(si_value, dims, absolute)
        if tok.kind == lexer.LPAREN:
            self.advance()
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise UnitSmithError(
                    "parentheses nested too deeply (limit %d)" % MAX_DEPTH, tok.pos
                )
            try:
                inner = self.parse_expr()
            finally:
                self.depth -= 1
            closing = self.peek()
            if closing.kind != lexer.RPAREN:
                raise UnitSmithError("unbalanced parenthesis: missing ')'", tok.pos)
            self.advance()
            # A unit may follow a parenthesised dimensionless value:
            # "(2 + 3) km" is 5 km.
            unit = self.try_parse_unit_expr()
            if unit is not None:
                if inner.dims != (0, 0, 0, 0):
                    raise UnitSmithError(
                        "unit after a dimensioned expression; convert with 'to' instead",
                        tok.pos,
                    )
                dims, factor, offset, absolute = unit
                return Quantity(inner.value * factor + offset, dims, absolute, inner.approx)
            return inner
        if tok.kind == lexer.IDENT:
            if tok.text in FUNCTIONS:
                return self.parse_function()
            if tok.text == "to":
                raise UnitSmithError("unexpected 'to' without a preceding expression", tok.pos)
            raise UnitSmithError(
                "unexpected name %r; a quantity must start with a number "
                "(write '1 %s' for one unit)" % (tok.text, tok.text),
                tok.pos,
            )
        if tok.kind == lexer.EOF:
            raise UnitSmithError("unexpected end of expression", tok.pos)
        raise UnitSmithError("unexpected %r" % tok.text, tok.pos)

    def parse_function(self):
        name_tok = self.advance()
        name = name_tok.text
        self.expect(lexer.LPAREN, "'(' after function name %r" % name)
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise UnitSmithError("nested too deeply (limit %d)" % MAX_DEPTH, name_tok.pos)
        try:
            args = [self.parse_expr()]
            while self.peek().kind == lexer.COMMA:
                self.advance()
                args.append(self.parse_expr())
        finally:
            self.depth -= 1
        closing = self.peek()
        if closing.kind != lexer.RPAREN:
            raise UnitSmithError("missing ')' after %s arguments" % name, name_tok.pos)
        self.advance()
        return apply_function(name, args, name_tok.pos)

    # -- units -----------------------------------------------------------
    def try_parse_unit_expr(self):
        if self.peek().kind != lexer.IDENT or self.peek().text == "to":
            return None
        return self.parse_unit_expr(required=False)

    def parse_unit_expr(self, required):
        """Parse a (possibly compound) unit. Returns
        (dims, factor, offset, absolute_temp). Affine temperature units
        are only allowed standing alone (not in compounds)."""
        first = self.peek()
        if first.kind != lexer.IDENT:
            raise UnitSmithError("expected a unit name", first.pos)
        dims, factor, offset, absolute, count = self._unit_atom()
        while True:
            op = self.peek()
            nxt = self.peek(1)
            if op.kind == lexer.OP and op.text in "*/" and nxt.kind == lexer.IDENT and nxt.text != "to":
                self.advance()
                d2, f2, off2, abs2, _ = self._unit_atom()
                if absolute or abs2:
                    raise UnitSmithError(
                        "temperature units cannot appear in compound units", op.pos
                    )
                if op.text == "*":
                    dims = dims_add(dims, d2)
                    factor = factor * f2
                else:
                    dims = dims_sub(dims, d2)
                    factor = factor / f2
                count += 1
            else:
                break
        return dims, factor, offset, absolute

    def _unit_atom(self):
        tok = self.advance()  # IDENT
        name = tok.text
        if name not in UNITS:
            raise UnitSmithError("unknown unit %r" % name, tok.pos)
        unit = UNITS[name]
        exp = 1
        if self.peek().kind == lexer.OP and self.peek().text == "^":
            self.advance()
            sign = 1
            if self.peek().kind == lexer.OP and self.peek().text in "+-":
                if self.advance().text == "-":
                    sign = -1
            num = self.peek()
            if num.kind != lexer.NUMBER or "." in num.text or "e" in num.text or "E" in num.text:
                raise UnitSmithError("unit exponent must be an integer", num.pos)
            self.advance()
            exp = sign * int(num.text)
            if abs(exp) > 12:
                raise UnitSmithError("unit exponent %d is too large" % exp, num.pos)
            if unit.absolute_temp:
                raise UnitSmithError(
                    "temperature units cannot be raised to a power", tok.pos
                )
        return dims_scale(unit.dims, exp), unit.factor ** exp, unit.offset, unit.absolute_temp, 1


def apply_function(name, args, pos):
    if name == "sqrt":
        if len(args) != 1:
            raise UnitSmithError("sqrt takes exactly 1 argument, got %d" % len(args), pos)
        return args[0].sqrt(pos)
    if name == "abs":
        if len(args) != 1:
            raise UnitSmithError("abs takes exactly 1 argument, got %d" % len(args), pos)
        q = args[0]
        return Quantity(abs(q.value), q.dims, q.absolute_temp, q.approx)
    if name in ("min", "max"):
        if len(args) < 2:
            raise UnitSmithError("%s takes at least 2 arguments" % name, pos)
        best = args[0]
        for other in args[1:]:
            a, b = best.compare_key(other, pos)
            if (name == "min" and b < a) or (name == "max" and b > a):
                best = other
        return best
    raise UnitSmithError("unknown function %r" % name, pos)


def evaluate(text):
    """Evaluate an expression string. Returns (Quantity, target_unit)
    where target_unit is None or (dims, factor, offset, absolute)."""
    tokens = lexer.tokenize(text)
    return Parser(tokens).parse_input()


def convert(quantity, target, pos=None):
    """Convert quantity into the target unit tuple; returns display value."""
    dims, factor, offset, absolute = target
    if quantity.dims != dims:
        from .units import describe_dims

        raise UnitSmithError(
            "cannot convert %s to %s: incompatible dimensions"
            % (describe_dims(quantity.dims), describe_dims(dims)),
            pos,
        )
    if dims == TEMP:
        if quantity.absolute_temp:
            # point: undo the affine map
            return (quantity.value - offset) / factor
        # difference: scale only, offsets do not apply
        return quantity.value / factor
    return quantity.value / factor


def format_result(quantity, target=None, target_text=None):
    """Render a quantity, optionally in a target unit."""
    approx = quantity.approx
    if target is not None:
        value = convert(quantity, target)
        unit_text = target_text or canonical_unit_string(quantity.dims)
    else:
        value = quantity.value
        unit_text = canonical_unit_string(quantity.dims)
        if quantity.dims == TEMP and not quantity.absolute_temp:
            unit_text = "K (difference)"
    text = format_number(value)
    if approx:
        text = "≈" + text
    if unit_text:
        text += " " + unit_text
    return text


def evaluate_and_format(text):
    quantity, target = evaluate(text)
    target_text = None
    if target is not None:
        target_text = _target_text(text)
    return format_result(quantity, target, target_text)


def _target_text(text):
    """Extract the literal target-unit text after the top-level 'to'."""
    tokens = lexer.tokenize(text)
    depth = 0
    for idx, tok in enumerate(tokens):
        if tok.kind == lexer.LPAREN:
            depth += 1
        elif tok.kind == lexer.RPAREN:
            depth -= 1
        elif depth == 0 and tok.kind == lexer.IDENT and tok.text == "to":
            return text[tokens[idx + 1].pos:].strip()
    return None
