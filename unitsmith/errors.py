"""Error type for UnitSmith.

Every user-facing failure is raised as UnitSmithError with a specific
message and, where sensible, the character position in the input where
the problem was detected. The CLI catches this type and prints the
message; no traceback ever reaches the user.
"""


class UnitSmithError(Exception):
    def __init__(self, message, position=None):
        super().__init__(message)
        self.message = message
        self.position = position

    def render(self):
        if self.position is not None:
            return "error: %s (at position %d)" % (self.message, self.position)
        return "error: %s" % self.message
