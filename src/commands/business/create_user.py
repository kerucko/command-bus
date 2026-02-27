"""Команда создания пользователя."""

from src.commands.base import Command
from src.decorators.validated import validated
from src.decorators.instrumented import instrumented
from src.exceptions import BusinessError


class CreateUserCommand(Command):
    """Создание нового пользователя."""
    
    name = "create_user"
    
    schema = {
        "username": {
            "required": True,
            "type": str,
            "min_len": 3,
            "max_len": 50,
        },
        "email": {
            "required": True,
            "type": str,
        },
        "age": {
            "required": False,
            "type": int,
            "min": 0,
            "max": 130,
        },
    }

    @instrumented
    @validated(schema)
    def execute(self, ctx: dict, **kwargs) -> dict:
        """
        Создать нового пользователя.
        
        Args:
            ctx: Контекст с данными пользователей
            username: Имя пользователя
            email: Email пользователя
            age: Возраст (опционально)
            
        Returns:
            Словарь с данными созданного пользователя
            
        Raises:
            BusinessError: При нарушении бизнес-правил
        """
        username = kwargs["username"]
        email = kwargs["email"]
        age = kwargs.get("age", 18)
        
        for user in ctx.get("users", []):
            if user.get("username") == username:
                raise BusinessError(f"User '{username}' already exists")
        
        for user in ctx.get("users", []):
            if user.get("email") == email:
                raise BusinessError(f"Email '{email}' already in use")
        
        user_id = len(ctx.get("users", [])) + 1
        new_user = {
            "id": user_id,
            "username": username,
            "email": email,
            "age": age,
            "roles": [],
        }
        
        if "users" not in ctx:
            ctx["users"] = []
        ctx["users"].append(new_user)
        
        return new_user