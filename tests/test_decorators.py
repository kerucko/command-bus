import pytest
from unittest.mock import Mock, patch, MagicMock

from src.decorators.validated import validated
from src.decorators.instrumented import instrumented
from src.validation.exceptions import ValidationError
from src.metrics.metrics import Metrics
from src.exceptions import BusinessError


class TestValidatedDecorator:

    def test_validates_required_field(self):
        schema = {
            "username": {"required": True, "type": str},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["username"]
        
        mock_self = Mock()
        mock_self.name = "test_cmd"
        
        result = execute(mock_self, {}, username="john")
        assert result == "john"
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {})
        
        assert "username" in str(exc_info.value)
        assert "required" in str(exc_info.value)
    
    def test_validates_type(self):
        schema = {
            "age": {"required": True, "type": int},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["age"]
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, age=25)
        assert result == 25
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, age="25")
        
        assert "int" in str(exc_info.value)
    
    def test_validates_min_length(self):
        schema = {
            "username": {"required": True, "type": str, "min_len": 3},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["username"]
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, username="john")
        assert result == "john"
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, username="ab")
        
        assert "3" in str(exc_info.value)
    
    def test_validates_max_length(self):
        schema = {
            "username": {"required": True, "type": str, "max_len": 10},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["username"]
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, username="john")
        assert result == "john"
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, username="verylongusername")
        
        assert "10" in str(exc_info.value)
    
    def test_validates_min_max(self):
        schema = {
            "age": {"required": True, "type": int, "min": 0, "max": 130},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["age"]
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, age=25)
        assert result == 25
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, age=-1)
        
        assert "0" in str(exc_info.value)
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, age=200)
        
        assert "130" in str(exc_info.value)
    
    def test_validates_allowed_values(self):
        schema = {
            "role": {"required": True, "type": str, "allowed_values": ["admin", "user"]},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs["role"]
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, role="admin")
        assert result == "admin"
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, role="superadmin")
        
        assert "admin" in str(exc_info.value)
        assert "user" in str(exc_info.value)
    
    def test_optional_field(self):
        schema = {
            "username": {"required": True, "type": str},
            "age": {"required": False, "type": int},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs.get("age", 18)
        
        mock_self = Mock()
        
        result = execute(mock_self, {}, username="john")
        assert result == 18
        
        result = execute(mock_self, {}, username="john", age=25)
        assert result == 25
    
    def test_multiple_errors(self):
        schema = {
            "username": {"required": True, "type": str, "min_len": 3},
            "age": {"required": True, "type": int, "min": 0},
        }
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            return kwargs
        
        mock_self = Mock()
        
        with pytest.raises(ValidationError) as exc_info:
            execute(mock_self, {}, username="ab", age=-5)
        
        error_msg = str(exc_info.value)
        assert "username" in error_msg
        assert "age" in error_msg
    
    def test_schema_attribute(self):
        schema = {"name": {"required": True, "type": str}}
        
        @validated(schema)
        def execute(self, ctx, **kwargs):
            pass
        
        assert hasattr(execute, "_schema")


class TestInstrumentedDecorator:

    def setup_method(self):
        Metrics().reset()
    
    def test_records_success_metrics(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            return {"result": "success"}
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        result = execute(mock_self, {}, arg="value")
        
        assert result == {"result": "success"}
        
        metrics = Metrics().snapshot()
        assert "test_command" in metrics
        assert metrics["test_command"]["calls"] == 1
        assert metrics["test_command"]["errors"] == 0
    
    def test_records_error_metrics(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            raise ValueError("Test error")
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        with pytest.raises(ValueError):
            execute(mock_self, {}, arg="value")
        
        metrics = Metrics().snapshot()
        assert "test_command" in metrics
        assert metrics["test_command"]["calls"] == 0
        assert metrics["test_command"]["errors"] == 1
    
    def test_records_duration(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            import time
            time.sleep(0.01)
            return {"result": "success"}
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        execute(mock_self, {})
        
        metrics = Metrics().snapshot()
        assert metrics["test_command"]["avg_duration"] >= 0.01
    
    def test_records_error_type(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            raise ValidationError("Validation failed")
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        with pytest.raises(ValidationError):
            execute(mock_self, {})
        
        metrics = Metrics().snapshot()
        assert metrics["test_command"]["errors"] >= 1
    
    def test_reraises_exception(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            raise BusinessError("Business error")
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        with pytest.raises(Exception) as exc_info:
            execute(mock_self, {})
        
        assert "Business error" in str(exc_info.value)
    
    def test_multiple_calls(self):
        @instrumented
        def execute(self, ctx, **kwargs):
            return {"result": "success"}
        
        mock_self = Mock()
        mock_self.name = "test_command"
        
        for _ in range(5):
            execute(mock_self, {})
        
        metrics = Metrics().snapshot()
        assert metrics["test_command"]["calls"] == 5
        assert metrics["test_command"]["errors"] == 0


