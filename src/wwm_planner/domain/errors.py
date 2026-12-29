"""Exceptions raised when there is no trustworthy answer to give."""


class DataError(ValueError):
    """Invalid input data: a piece, guide or profile was entered wrong."""


class SolverError(RuntimeError):
    """The solver stopped without an answer: the data may be right, but the result is unknown."""
