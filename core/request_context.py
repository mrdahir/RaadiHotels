"""
Request-scoped context (async-safe) for logging correlation.
"""

from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="")

