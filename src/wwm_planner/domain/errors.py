"""Exceptions raised when the input cannot produce a trustworthy answer."""


class DataError(ValueError):
    """Invalid input data: a piece, guide or profile was entered wrong."""


class NoSolution(RuntimeError):
    """No combination of pieces satisfies the constraints."""
