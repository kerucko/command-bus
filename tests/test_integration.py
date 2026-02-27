"""Интеграционные тесты Command Bus."""

import pytest

from src.bus.command_bus import CommandBus
from src.commands.business import (
    CreateUserCommand,
    GrantRoleCommand,
    UpdateUserAgeCommand,
)
from src.exceptions import (
    CommandNotFoundError,
    CommandExecutionError,
    BusinessError,
)
from src.validation.exceptions import ValidationError
from src.metrics.metrics import Metrics


class TestCommandBus:
    """Тесты CommandBus."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        Metrics().reset()
        self.bus = CommandBus()
        self.bus.register(CreateUserCommand)
        self.bus.register(GrantRoleCommand)
        self.bus.register(UpdateUserAgeCommand)
    
    def test_successful_command_execution(self):
        """Тест: успешное выполнение команды."""
        ctx = {"users": []}
        
        result = self.bus.run(
            "create_user",
            ctx,
            username="john",
            email="john@test.com",
            age=25
        )
        
        assert result["username"] == "john"
        assert result["email"] == "john@test.com"
        assert result["age"] == 25
        assert result["id"] == 1
        assert len(ctx["users"]) == 1
    
    def test_validation_error(self):
        """Тест: ошибка валидации входных данных."""
        ctx = {"users": []}
        
        with pytest.raises(ValidationError) as exc_info:
            self.bus.run(
                "create_user",
                ctx,
                username="ab",  # меньше 3 символов
                email="test@test.com"
            )
        
        assert "username" in str(exc_info.value).lower()
        assert "3" in str(exc_info.value)
    
    def test_validation_error_wrong_type(self):
        """Тест: ошибка валидации неверного типа."""
        ctx = {"users": []}
        
        with pytest.raises(ValidationError) as exc_info:
            self.bus.run(
                "create_user",
                ctx,
                username="john",
                email="test@test.com",
                age="not_a_number"
            )
        
        assert "int" in str(exc_info.value).lower()
    
    def test_validation_error_missing_required(self):
        """Тест: ошибка валидации отсутствующего обязательного поля."""
        ctx = {"users": []}
        
        with pytest.raises(ValidationError) as exc_info:
            self.bus.run(
                "create_user",
                ctx,
                username="john"
                # email отсутствует, но он required
            )
        
        assert "email" in str(exc_info.value).lower()
        assert "required" in str(exc_info.value).lower()
    
    def test_business_error_duplicate_username(self):
        """Тест: бизнес-ошибка - дубликат имени пользователя."""
        ctx = {"users": [{"id": 1, "username": "john", "email": "john@test.com"}]}
        
        with pytest.raises(BusinessError) as exc_info:
            self.bus.run(
                "create_user",
                ctx,
                username="john",
                email="other@test.com"
            )
        
        assert "john" in str(exc_info.value)
        assert "already exists" in str(exc_info.value)
    
    def test_business_error_user_not_found(self):
        """Тест: бизнес-ошибка - пользователь не найден."""
        ctx = {"users": []}
        
        with pytest.raises(BusinessError) as exc_info:
            self.bus.run(
                "grant_role",
                ctx,
                user_id=999,
                role="admin"
            )
        
        assert "not found" in str(exc_info.value)
    
    def test_business_error_role_already_granted(self):
        """Тест: бизнес-ошибка - роль уже выдана."""
        ctx = {
            "users": [
                {"id": 1, "username": "john", "roles": ["admin"]}
            ]
        }
        
        with pytest.raises(BusinessError) as exc_info:
            self.bus.run(
                "grant_role",
                ctx,
                user_id=1,
                role="admin"
            )
        
        assert "already has role" in str(exc_info.value)
    
    def test_metrics_success(self):
        """Тест: корректность метрик при успешном выполнении."""
        ctx = {"users": []}
        
        self.bus.run("create_user", ctx, username="john", email="john@test.com")
        
        metrics = Metrics().snapshot()
        
        assert "create_user" in metrics
        assert metrics["create_user"]["calls"] == 1
        assert metrics["create_user"]["errors"] == 0
        assert metrics["create_user"]["success_rate"] == 1.0
        assert metrics["create_user"]["avg_duration"] > 0
    
    def test_metrics_error(self):
        """Тест: корректность метрик при ошибке валидации."""
        ctx = {"users": []}
        
        with pytest.raises(ValidationError):
            self.bus.run("create_user", ctx, username="ab")

        metrics = Metrics().snapshot()
        assert "create_user" in metrics
        assert metrics["create_user"]["errors"] >= 1
    
    def test_metrics_business_error(self):
        """Тест: корректность метрик при бизнес-ошибке."""
        ctx = {"users": [{"id": 1, "username": "john"}]}
        
        with pytest.raises(BusinessError):
            self.bus.run("create_user", ctx, username="john", email="test@test.com")
        
        metrics = Metrics().snapshot()
        assert "create_user" in metrics
        assert metrics["create_user"]["errors"] == 1
    
    def test_no_shared_state_between_commands(self):
        """Тест: отсутствие побочных эффектов между командами."""
        ctx1 = {"users": []}
        ctx2 = {"users": []}
        
        self.bus.run(
            "create_user",
            ctx1,
            username="user1",
            email="user1@test.com"
        )
        
        assert len(ctx1["users"]) == 1
        assert len(ctx2["users"]) == 0
        
        self.bus.run(
            "create_user",
            ctx2,
            username="user2",
            email="user2@test.com"
        )
        
        assert len(ctx1["users"]) == 1
        assert len(ctx2["users"]) == 1
        assert ctx1["users"][0]["username"] == "user1"
        assert ctx2["users"][0]["username"] == "user2"
    
    def test_command_not_found(self):
        """Тест: команда не найдена."""
        ctx = {"users": []}
        
        with pytest.raises(CommandNotFoundError):
            self.bus.run("unknown_command", ctx)
    
    def test_multiple_commands_same_context(self):
        """Тест: несколько команд в одном контексте."""
        ctx = {"users": []}
        
        user = self.bus.run(
            "create_user",
            ctx,
            username="john",
            email="john@test.com",
            age=25
        )
        
        result = self.bus.run(
            "grant_role",
            ctx,
            user_id=user["id"],
            role="admin"
        )
        assert result["status"] == "granted"
        
        result = self.bus.run(
            "update_user_age",
            ctx,
            user_id=user["id"],
            age=30
        )
        assert result["old_age"] == 25
        assert result["new_age"] == 30
        
        assert len(ctx["users"]) == 1
        assert ctx["users"][0]["roles"] == ["admin"]
        assert ctx["users"][0]["age"] == 30
    
    def test_metrics_aggregated(self):
        """Тест: агрегация метрик по нескольким вызовам."""
        Metrics().reset()
        
        ctx = {"users": []}
        
        self.bus.run("create_user", ctx, username="user1", email="u1@test.com")
        self.bus.run("create_user", ctx, username="user2", email="u2@test.com")
        
        with pytest.raises(BusinessError):
            self.bus.run("create_user", ctx, username="user1", email="u3@test.com")
        
        metrics = Metrics().snapshot()
        
        assert "create_user" in metrics
        assert metrics["create_user"]["calls"] >= 2
        assert metrics["create_user"]["errors"] >= 1


class TestMetrics:
    """Тесты класса Metrics."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        Metrics().reset()
    
    def test_singleton(self):
        """Тест: singleton паттерн."""
        m1 = Metrics()
        m2 = Metrics()
        assert m1 is m2
    
    def test_record_success(self):
        """Тест: запись успешного выполнения."""
        metrics = Metrics()
        
        metrics.record_success("test_cmd", 0.1)
        metrics.record_success("test_cmd", 0.2)
        
        snapshot = metrics.snapshot()
        
        assert snapshot["test_cmd"]["calls"] == 2
        assert snapshot["test_cmd"]["errors"] == 0
        assert snapshot["test_cmd"]["avg_duration"] == pytest.approx(0.15)
    
    def test_record_error(self):
        """Тест: запись ошибки."""
        metrics = Metrics()
        
        metrics.record_error("test_cmd", 0.1, "ValueError")
        metrics.record_error("test_cmd", 0.2, "KeyError")
        
        snapshot = metrics.snapshot()
        
        assert snapshot["test_cmd"]["calls"] == 0
        assert snapshot["test_cmd"]["errors"] == 2
    
    def test_reset(self):
        """Тест: сброс метрик."""
        metrics = Metrics()
        
        metrics.record_success("test_cmd", 0.1)
        metrics.reset()
        
        snapshot = metrics.snapshot()
        assert snapshot == {}


class TestValidationSchema:
    """Тесты валидатора схемы."""
    
    def test_required_field(self):
        """Тест: обязательное поле."""
        from src.validation.schema import SchemaValidator
        
        schema = {"name": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"name": "John"})
        assert result["name"] == "John"
        
        with pytest.raises(ValidationError):
            validator.validate({})
    
    def test_type_check(self):
        """Тест: проверка типа."""
        from src.validation.schema import SchemaValidator
        
        schema = {"age": {"required": True, "type": int}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 25})
        assert result["age"] == 25
        
        with pytest.raises(ValidationError):
            validator.validate({"age": "25"})
    
    def test_min_max(self):
        """Тест: проверка диапазона."""
        from src.validation.schema import SchemaValidator
        
        schema = {"age": {"required": True, "type": int, "min": 0, "max": 130}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 25})
        assert result["age"] == 25
        
        with pytest.raises(ValidationError):
            validator.validate({"age": -1})
        
        with pytest.raises(ValidationError):
            validator.validate({"age": 200})
    
    def test_allowed_values(self):
        """Тест: допустимые значения."""
        from src.validation.schema import SchemaValidator
        
        schema = {
            "role": {"required": True, "type": str, "allowed_values": ["admin", "user"]}
        }
        validator = SchemaValidator(schema)
        
        # OK
        result = validator.validate({"role": "admin"})
        assert result["role"] == "admin"
        
        # Недопустимое значение
        with pytest.raises(ValidationError):
            validator.validate({"role": "superadmin"})
    
    def test_no_mutation(self):
        """Тест: отсутствие мутации входных данных."""
        from src.validation.schema import SchemaValidator
        
        schema = {"name": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        original_data = {"name": "John"}
        result = validator.validate(original_data)
        
        # Оригинальные данные не изменились
        assert original_data == {"name": "John"}
        # Результат - копия
        assert result is not original_data