"""Команда выдачи роли пользователю."""

from src.commands.base import Command
from src.decorators.validated import validated
from src.decorators.instrumented import instrumented
from src.exceptions import BusinessError


class GrantRoleCommand(Command):
    """Выдача роли пользователю."""
    
    ALLOWED_ROLES = ["admin", "user", "moderator", "guest"]
    
    name = "grant_role"
    
    schema = {
        "user_id": {
            "required": True,
            "type": int,
        },
        "role": {
            "required": True,
            "type": str,
            "allowed_values": ALLOWED_ROLES,
        },
    }
    
    @instrumented
    @validated(schema)
    def execute(self, ctx: dict, **kwargs) -> dict:
        """
        Выдать роль пользователю.
        
        Args:
            ctx: Контекст с данными пользователей
            user_id: ID пользователя
            role: Роль для выдачи
            
        Returns:
            Словарь с результатом выдачи роли
            
        Raises:
            BusinessError: При нарушении бизнес-правил
        """
        user_id = kwargs["user_id"]
        role = kwargs["role"]
        
        user = None
        for u in ctx.get("users", []):
            if u.get("id") == user_id:
                user = u
                break
        
        if not user:
            raise BusinessError(f"User with id={user_id} not found")
        
        if role in user.get("roles", []):
            raise BusinessError(f"User already has role '{role}'")
        
        user["roles"].append(role)
        
        return {
            "user_id": user_id,
            "role": role,
            "status": "granted",
        }