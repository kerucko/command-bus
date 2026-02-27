"""Модуль валидации."""

from .exceptions import ValidationError
from .schema import SchemaValidator

__all__ = ["ValidationError", "SchemaValidator"]