"""Базовый класс команды."""

from abc import ABC, abstractmethod
from typing import Any, Optional, Dict


class Command(ABC):
    """
    Абстракция команды.
    
    Атрибуты класса:
        name: Уникальное имя команды
        schema: Схема валидации команды (опционально)
    """
    
    name: str = ""

    schema: Dict[str, Any] = {}

    @abstractmethod
    def execute(self, ctx: dict, **kwargs) -> Optional[Any]:
        """
        Выполнить команду.
        
        Args:
            ctx: Контекст выполнения (словарь как псевдо-БД)
            **kwargs: Параметры команды
            
        Returns:
            Результат выполнения или None
        """
        pass
