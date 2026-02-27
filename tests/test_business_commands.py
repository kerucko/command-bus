import pytest

from src.commands.business import (
    CreateUserCommand,
    GrantRoleCommand,
    UpdateUserAgeCommand,
)
from src.exceptions import BusinessError
from src.validation.exceptions import ValidationError
from src.metrics.metrics import Metrics


class TestCreateUserCommand:

    def setup_method(self):
        Metrics().reset()
        self.command = CreateUserCommand()
    
    def test_create_user_success(self):
        ctx = {"users": []}
        
        result = self.command.execute(
            ctx,
            username="john",
            email="john@test.com",
            age=25
        )
        
        assert result["username"] == "john"
        assert result["email"] == "john@test.com"
        assert result["age"] == 25
        assert result["id"] == 1
        assert result["roles"] == []
        assert len(ctx["users"]) == 1
    
    def test_create_user_default_age(self):
        ctx = {"users": []}
        
        result = self.command.execute(
            ctx,
            username="john",
            email="john@test.com"
        )
        
        assert result["age"] == 18
    
    def test_create_user_duplicate_username(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "email": "john@test.com", "age": 25, "roles": []}
        ]}
        
        with pytest.raises(BusinessError) as exc_info:
            self.command.execute(
                ctx,
                username="john",
                email="other@test.com"
            )
        
        assert "john" in str(exc_info.value)
        assert "already exists" in str(exc_info.value)
    
    def test_create_user_duplicate_email(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "email": "john@test.com", "age": 25, "roles": []}
        ]}
        
        with pytest.raises(BusinessError) as exc_info:
            self.command.execute(
                ctx,
                username="other",
                email="john@test.com"
            )
        
        assert "john@test.com" in str(exc_info.value)
        assert "already in use" in str(exc_info.value)
    
    def test_create_user_increments_id(self):
        ctx = {"users": [
            {"id": 1, "username": "user1", "email": "u1@test.com", "age": 20, "roles": []},
            {"id": 2, "username": "user2", "email": "u2@test.com", "age": 30, "roles": []},
        ]}
        
        result = self.command.execute(
            ctx,
            username="user3",
            email="u3@test.com"
        )
        
        assert result["id"] == 3
    
    def test_create_user_initializes_empty_users_list(self):
        ctx = {}
        
        result = self.command.execute(
            ctx,
            username="john",
            email="john@test.com"
        )
        
        assert "users" in ctx
        assert len(ctx["users"]) == 1


class TestGrantRoleCommand:

    def setup_method(self):
        Metrics().reset()
        self.command = GrantRoleCommand()
    
    def test_grant_role_success(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "roles": []}
        ]}
        
        result = self.command.execute(ctx, user_id=1, role="admin")
        
        assert result["user_id"] == 1
        assert result["role"] == "admin"
        assert result["status"] == "granted"
        assert "admin" in ctx["users"][0]["roles"]
    
    def test_grant_role_user_not_found(self):
        ctx = {"users": []}
        
        with pytest.raises(BusinessError) as exc_info:
            self.command.execute(ctx, user_id=999, role="admin")
        
        assert "not found" in str(exc_info.value)
    
    def test_grant_role_already_has_role(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "roles": ["admin"]}
        ]}
        
        with pytest.raises(BusinessError) as exc_info:
            self.command.execute(ctx, user_id=1, role="admin")
        
        assert "already has role" in str(exc_info.value)
    
    def test_grant_multiple_roles(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "roles": []}
        ]}
        
        self.command.execute(ctx, user_id=1, role="admin")
        self.command.execute(ctx, user_id=1, role="moderator")
        
        assert ctx["users"][0]["roles"] == ["admin", "moderator"]
    
    def test_grant_role_allowed_values(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "roles": []}
        ]}
        
        for role in ["admin", "user", "moderator", "guest"]:
            result = self.command.execute(ctx, user_id=1, role=role)
            assert result["status"] == "granted"


class TestUpdateUserAgeCommand:

    def setup_method(self):
        Metrics().reset()
        self.command = UpdateUserAgeCommand()
    
    def test_update_age_success(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "age": 25}
        ]}
        
        result = self.command.execute(ctx, user_id=1, age=30)
        
        assert result["user_id"] == 1
        assert result["old_age"] == 25
        assert result["new_age"] == 30
        assert ctx["users"][0]["age"] == 30
    
    def test_update_age_user_not_found(self):
        ctx = {"users": []}
        
        with pytest.raises(BusinessError) as exc_info:
            self.command.execute(ctx, user_id=999, age=30)
        
        assert "not found" in str(exc_info.value)
    
    def test_update_age_from_zero(self):
        ctx = {"users": [
            {"id": 1, "username": "john"}
        ]}
        
        result = self.command.execute(ctx, user_id=1, age=18)
        
        assert result["old_age"] == 0
        assert result["new_age"] == 18
    
    def test_update_age_boundary_values(self):
        ctx = {"users": [
            {"id": 1, "username": "john", "age": 0}
        ]}
        
        result = self.command.execute(ctx, user_id=1, age=0)
        assert result["new_age"] == 0
        
        result = self.command.execute(ctx, user_id=1, age=130)
        assert result["new_age"] == 130