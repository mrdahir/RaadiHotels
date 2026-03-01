"""
Structured logging with request ID correlation.
"""
import logging

from .request_context import request_id_var


class RequestIDFilter(logging.Filter):
    """Inject request_id into log records from thread-local or record."""

    def filter(self, record):
        record.request_id = getattr(record, "request_id", "") or request_id_var.get()
        return True
