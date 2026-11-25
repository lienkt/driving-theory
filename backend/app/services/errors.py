"""Errors raised by services and turned into HTTP responses by app/api/errors.py."""


class NotFoundError(Exception):
    """The requested chapter, lesson or quiz does not exist (HTTP 404)."""
