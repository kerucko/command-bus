"""Базовые исключения для Command Bus."""


class CommandError(Exception):
    """Базовое исключение для команд."""
    pass


class CommandNotFoundError(CommandError):
    """Команда не найдена в реестре."""
    pass


class CommandExecutionError(CommandError):
    """Ошибка выполнения команды."""
    pass


class BusinessError(CommandError):
    """Бизнес-ошибка (валидные входные данные, но нарушение бизнес-логики)."""
    pass