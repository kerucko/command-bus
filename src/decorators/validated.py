"""Декоратор @validated для валидации входных параметров."""

from functools import wraps
from typing import Any, Callable, Dict, TypeVar, Generic

from src.validation.schema import SchemaValidator
from src.validation.exceptions import ValidationError

F = TypeVar('F', bound=Callable[..., Any])


def validated(schema: Dict[str, Any]) -> Callable[[F], F]:
    """
    Декоратор для валидации входных параметров команды.
    
    Пример схемы:
    ```python
    @validated({
        "username": {"required": True, "type": str, "min_len": 3},
        "age": {"required": True, "type": int, "min": 0, "max": 130},
    })
    def execute(self, ctx, **kwargs):
        ...
    ```
    
    Args:
        schema: Словарь с правилами валидации для каждого поля
        
    Returns:
        Декоратор, который валидирует kwargs перед вызовом функции
    """
    validator = SchemaValidator(schema)
    
    def decorator(func: F) -> F:
        func._schema = validator
        
        @wraps(func)
        def wrapper(self, ctx: dict, **kwargs) -> Any:
            validated_kwargs = validator.validate(kwargs)
            return func(self, ctx, **validated_kwargs)
        
        wrapper._schema = validator
        
        return wrapper
    
    return decorator