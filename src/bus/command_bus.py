"""Command Bus - агрегатор команд с единым pipeline."""

from typing import Dict, Type, Any, Optional
import time

from src.commands.base import Command
from src.exceptions import CommandNotFoundError, CommandExecutionError, BusinessError
from src.metrics.metrics import Metrics
from src.validation.exceptions import ValidationError


class CommandBus:
    """
    Агрегатор команд с единым pipeline выполнения.
    
    Обязанности:
    - регистрация команд
    - выполнение команд с единым pipeline:
      1. поиск команды по имени
      2. валидация входных параметров
      3. замер времени выполнения
      4. учёт метрик
      5. вызов command.execute(...)
      6. обработка ошибок
    """
    
    def __init__(self, metrics: Optional[Metrics] = None):
        """
        Инициализировать CommandBus.
        
        Args:
            metrics: Экземпляр Metrics. Если не передан, используется singleton.
        """
        self._commands: Dict[str, Type[Command]] = {}
        self._metrics = metrics or Metrics()
    
    def register(self, command: Type[Command]) -> None:
        """
        Зарегистрировать команду.
        
        Args:
            command: Класс команды (не экземпляр)
            
        Raises:
            TypeError: Если command не является классом команды
        """
        if not isinstance(command, type):
            raise TypeError("command must be a class, not instance")
        
        instance = command()
        if not isinstance(instance, Command):
            raise TypeError("command must be a subclass of Command")
        
        self._commands[instance.name] = command
    
    def run(self, name: str, ctx: dict, **kwargs) -> Any:
        """
        Выполнить команду.
        
        Вся логика (валидация, метрики, замер времени) происходит
        через декораторы @validated и @instrumented.
        
        Args:
            name: Имя команды
            ctx: Контекст выполнения (словарь как псевдо-БД)
            **kwargs: Параметры команды
            
        Returns:
            Результат выполнения команды
            
        Raises:
            CommandNotFoundError: Если команда не найдена
        """
        if name not in self._commands:
            raise CommandNotFoundError(f"Command '{name}' not found")
        
        command_cls = self._commands[name]
        command = command_cls()

        return command.execute(ctx, **kwargs)
    
    def get_registered_commands(self) -> list:
        """Получить список зарегистрированных команд."""
        return list(self._commands.keys())
