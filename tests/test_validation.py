import pytest

from src.validation.schema import SchemaValidator
from src.validation.exceptions import ValidationError


class TestSchemaValidator:
    def test_required_field_present(self):
        schema = {"username": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"username": "john"})
        assert result["username"] == "john"
    
    def test_required_field_missing(self):
        schema = {"username": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({})
        
        assert "username" in str(exc_info.value)
        assert "required" in str(exc_info.value)
    
    def test_optional_field_missing(self):
        schema = {
            "username": {"required": True, "type": str},
            "age": {"required": False, "type": int},
        }
        validator = SchemaValidator(schema)
        
        result = validator.validate({"username": "john"})
        assert "age" not in result or result.get("age") is None
    
    def test_type_check_correct(self):
        schema = {"age": {"required": True, "type": int}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 25})
        assert result["age"] == 25
    
    def test_type_check_incorrect(self):
        schema = {"age": {"required": True, "type": int}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"age": "25"})
        
        assert "int" in str(exc_info.value)
    
    def test_type_check_string(self):
        schema = {"name": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"name": "John"})
        assert result["name"] == "John"
        
        with pytest.raises(ValidationError):
            validator.validate({"name": 123})
    
    def test_type_check_bool(self):
        schema = {"active": {"required": True, "type": bool}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"active": True})
        assert result["active"] is True
    
    def test_min_len_valid(self):
        schema = {"username": {"required": True, "type": str, "min_len": 3}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"username": "john"})
        assert result["username"] == "john"
    
    def test_min_len_invalid(self):
        schema = {"username": {"required": True, "type": str, "min_len": 3}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"username": "ab"})
        
        assert "3" in str(exc_info.value)
    
    def test_max_len_valid(self):
        schema = {"username": {"required": True, "type": str, "max_len": 10}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"username": "john"})
        assert result["username"] == "john"
    
    def test_max_len_invalid(self):
        schema = {"username": {"required": True, "type": str, "max_len": 10}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"username": "verylongname"})
        
        assert "10" in str(exc_info.value)
    
    def test_min_valid(self):
        schema = {"age": {"required": True, "type": int, "min": 0}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 25})
        assert result["age"] == 25
    
    def test_min_invalid(self):
        schema = {"age": {"required": True, "type": int, "min": 0}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"age": -1})
        
        assert "0" in str(exc_info.value)
    
    def test_max_valid(self):
        schema = {"age": {"required": True, "type": int, "max": 130}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 25})
        assert result["age"] == 25
    
    def test_max_invalid(self):
        schema = {"age": {"required": True, "type": int, "max": 130}}
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"age": 200})
        
        assert "130" in str(exc_info.value)
    
    def test_min_max_boundary(self):
        schema = {"age": {"required": True, "type": int, "min": 0, "max": 130}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"age": 0})
        assert result["age"] == 0
        
        result = validator.validate({"age": 130})
        assert result["age"] == 130
    
    def test_allowed_values_valid(self):
        schema = {
            "role": {"required": True, "type": str, "allowed_values": ["admin", "user"]}
        }
        validator = SchemaValidator(schema)
        
        result = validator.validate({"role": "admin"})
        assert result["role"] == "admin"
    
    def test_allowed_values_invalid(self):
        schema = {
            "role": {"required": True, "type": str, "allowed_values": ["admin", "user"]}
        }
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"role": "superadmin"})
        
        assert "admin" in str(exc_info.value)
        assert "user" in str(exc_info.value)
    
    def test_multiple_fields(self):
        schema = {
            "username": {"required": True, "type": str, "min_len": 3},
            "age": {"required": True, "type": int, "min": 0, "max": 130},
            "email": {"required": True, "type": str},
        }
        validator = SchemaValidator(schema)
        
        result = validator.validate({
            "username": "john",
            "age": 25,
            "email": "john@test.com"
        })
        
        assert result["username"] == "john"
        assert result["age"] == 25
        assert result["email"] == "john@test.com"
    
    def test_multiple_errors_collected(self):
        schema = {
            "username": {"required": True, "type": str, "min_len": 3},
            "age": {"required": True, "type": int, "min": 0},
        }
        validator = SchemaValidator(schema)
        
        with pytest.raises(ValidationError) as exc_info:
            validator.validate({"username": "ab", "age": -5})
        
        error_msg = str(exc_info.value)
        assert "username" in error_msg
        assert "age" in error_msg
    
    def test_no_mutation_of_input(self):
        schema = {"name": {"required": True, "type": str}}
        validator = SchemaValidator(schema)
        
        original_data = {"name": "John"}
        result = validator.validate(original_data)
        
        assert original_data == {"name": "John"}
        assert result is not original_data
    
    def test_none_value_not_required(self):
        schema = {
            "name": {"required": True, "type": str},
            "nickname": {"required": False, "type": str},
        }
        validator = SchemaValidator(schema)
        
        result = validator.validate({"name": "John", "nickname": None})
        assert result["nickname"] is None
    
    def test_empty_schema(self):
        schema = {}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"any": "data"})
        assert result == {"any": "data"}
    
    def test_float_type(self):
        schema = {"price": {"required": True, "type": float}}
        validator = SchemaValidator(schema)
        
        result = validator.validate({"price": 19.99})
        assert result["price"] == 19.99
        
        with pytest.raises(ValidationError):
            validator.validate({"price": "19.99"})


class TestValidationError:

    def test_inherits_from_command_error(self):
        from src.exceptions import CommandError
        
        error = ValidationError("Test error")
        assert isinstance(error, CommandError)
    
    def test_error_message(self):
        error = ValidationError("Field is required")
        assert str(error) == "Field is required"
    
    def test_error_with_multiple_messages(self):
        error = ValidationError("Field 'name' is required; Field 'age' must be > 0")
        assert "name" in str(error)
        assert "age" in str(error)
    
    def test_error_can_be_caught_as_exception(self):
        with pytest.raises(ValidationError):
            raise ValidationError("Test error")
    
    def test_error_chaining(self):
        try:
            raise ValueError("Original error")
        except ValueError as e:
            error = ValidationError("Wrapped error")
            error.__cause__ = e
            
            assert error.__cause__ is not None