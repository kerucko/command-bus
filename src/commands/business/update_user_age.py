"""Команда обновления возраста пользователя."""

from src.commands.base import Command
from src.decorators.validated import validated
from src.decorators.instrumented import instrumented
from src.exceptions import BusinessError


class UpdateUserAgeCommand(Command):
    """Обновление возраста пользователя."""
    
    name = "update_user_age"
    
    schema = {
        "user_id": {
            "required": True,
            "type": int,
        },
        "age": {
            "required": True,
            "type": int,
            "min": 0,
            "max": 130,
        },
    }
    
    @instrumented
    @validated(schema)
    def execute(self, ctx: dict, **kwargs) -> dict:
        """
        Обновить возраст пользователя.
        
        Args:
            ctx: Контекст с данными пользователей
            user_id: ID пользователя
            age: Новый возраст
            
        Returns:
            Словарь с результатом обновления
            
        Raises:
            BusinessError: При нарушении бизнес-правил
        """
        user_id = kwargs["user_id"]
        new_age = kwargs["age"]
        
        user = None
        for u in ctx.get("users", []):
            if u.get("id") == user_id:
                user = u
                break
        
        if not user:
            raise BusinessError(f"User with id={user_id} not found")
        
        old_age = user.get("age", 0)
        
        user["age"] = new_age
        
        return {
            "user_id": user_id,
            "old_age": old_age,
            "new_age": new_age,
        }