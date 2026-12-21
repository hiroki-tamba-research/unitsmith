"""Tokenizer for UnitSmith expressions.

Design decisions:
- Input length is capped (MAX_INPUT_LENGTH). Longer input is a clean
  error, never a slow parse.
- Only ASCII letters are accepted in identifiers. Unicode lookalikes
  (for example a Cyrillic "m" or a full-width digit) are rejected with
  a position, instead of being silently treated as something else.
- Numbers: integers, decimals ("3.5", ".5", "5."), and scientific
  notation ("1.2e3", "4E-2"). A number immediately followed by a
  letter starts a unit ("3km" is fine).
"""

from .errors import UnitSmithError

MAX_INPUT_LENGTH = 10000
MAX_TOKENS = 2000

NUMBER = "NUMBER"
IDENT = "IDENT"
OP = "OP"
LPAREN = "LPAREN"
RPAREN = "RPAREN"
COMMA = "COMMA"
EOF = "EOF"


class Token:
    __slots__ = ("kind", "text", "pos")

    def __init__(self, kind, text, pos):
        self.kind = kind
        self.text = text
        self.pos = pos

    def __repr__(self):
        return "Token(%s, %r, %d)" % (self.kind, self.text, self.pos)


def _is_digit(ch):
    return "0" <= ch <= "9"


def _is_letter(ch):
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def tokenize(text):
    if text is None:
        raise UnitSmithError("empty expression")
    if len(text) > MAX_INPUT_LENGTH:
        raise UnitSmithError(
            "input too long (%d characters, limit %d)" % (len(text), MAX_INPUT_LENGTH)
        )
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if _is_digit(ch) or (ch == "." and i + 1 < n and _is_digit(text[i + 1])):
            start = i
            seen_dot = False
            while i < n and (_is_digit(text[i]) or text[i] == "."):
                if text[i] == ".":
                    if seen_dot:
                        break
                    seen_dot = True
                i += 1
            # Scientific notation: e/E followed by optional sign and digits.
            # Only consume it if digits actually follow, so "3e" leaves the
            # "e" as an identifier and produces an unknown-unit error.
            if i < n and text[i] in "eE":
                j = i + 1
                if j < n and text[j] in "+-":
                    j += 1
                if j < n and _is_digit(text[j]):
                    i = j
                    while i < n and _is_digit(text[i]):
                        i += 1
            tokens.append(Token(NUMBER, text[start:i], start))
            continue
        if _is_letter(ch):
            start = i
            while i < n and (_is_letter(text[i]) or _is_digit(text[i])):
                i += 1
            tokens.append(Token(IDENT, text[start:i], start))
            continue
        if ch in "+-*/^":
            tokens.append(Token(OP, ch, i))
            i += 1
            continue
        if ch == "(":
            tokens.append(Token(LPAREN, ch, i))
            i += 1
            continue
        if ch == ")":
            tokens.append(Token(RPAREN, ch, i))
            i += 1
            continue
        if ch == ",":
            tokens.append(Token(COMMA, ch, i))
            i += 1
            continue
        if ord(ch) > 127:
            raise UnitSmithError(
                "non-ASCII character %r is not allowed; use plain ASCII "
                "(for example 'degC' instead of a degree sign)" % ch,
                i,
            )
        raise UnitSmithError("unexpected character %r" % ch, i)
    tokens.append(Token(EOF, "", n))
    if len(tokens) > MAX_TOKENS:
        raise UnitSmithError(
            "too many tokens (%d, limit %d)" % (len(tokens), MAX_TOKENS)
        )
    return tokens
