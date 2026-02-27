"""Исключения валидации."""

from src.exceptions import CommandError


class ValidationError(CommandError):
    """Ошибка валидации входных данных."""
    pass