"""Декоратор @instrumented для инструментирования выполнения команды."""

from functools import wraps
from typing import Any, Callable, TypeVar
import time

from src.metrics.metrics import Metrics
from src.validation.exceptions import ValidationError

F = TypeVar('F', bound=Callable[..., Any])


def instrumented(func: F) -> F:
    """
    Декоратор для инструментирования выполнения команды.
    
    Замеряет время выполнения и записывает метрики:
    - record_success при успешном выполнении
    - record_error при ошибке
    
    Args:
        func: Функция execute команды
        
    Returns:
        Обернутая функция с инструментированием
    """
    @wraps(func)
    def wrapper(self, ctx: dict, **kwargs) -> Any:
        metrics = Metrics()
        command_name = self.name
        start_time = time.perf_counter()
        
        try:
            result = func(self, ctx, **kwargs)
            duration = time.perf_counter() - start_time
            metrics.record_success(command_name, duration)
            return result
        except Exception as e:
            duration = time.perf_counter() - start_time
            metrics.record_error(command_name, duration, type(e).__name__)
            raise
    
    return wrapper