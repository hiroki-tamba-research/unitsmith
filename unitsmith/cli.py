"""Command line interface.

Usage:
  python3 -m unitsmith "3 km + 500 m to km"   # single expression
  python3 -m unitsmith --batch < exprs.txt    # one expression per line
  echo "2 h to min" | python3 -m unitsmith    # stdin batch (no args)

Single mode prints the result, or "error: ..." to stderr with exit 1.
Batch mode prints one output line per input line (blank lines are
skipped), reports errors per line without stopping, and exits 1 if
any line failed, 0 otherwise. No traceback is ever printed.
"""

import sys

from .errors import UnitSmithError
from .parser import evaluate_and_format


def run_one(text):
    return evaluate_and_format(text)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    batch = False
    if argv and argv[0] == "--batch":
        batch = True
        argv = argv[1:]
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv and not batch:
        if len(argv) > 1:
            print("error: expected a single quoted expression", file=sys.stderr)
            return 2
        try:
            print(run_one(argv[0]))
            return 0
        except UnitSmithError as exc:
            print(exc.render(), file=sys.stderr)
            return 1
        except Exception:  # last-resort guard: never leak a traceback
            print("error: could not evaluate expression", file=sys.stderr)
            return 1
    # Batch mode: stdin lines.
    failures = 0
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            print(run_one(text))
        except UnitSmithError as exc:
            failures += 1
            print(exc.render())
        except Exception:
            failures += 1
            print("error: could not evaluate expression")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
