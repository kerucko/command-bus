"""Валидатор схемы для команд."""

from typing import Any, Dict, get_origin, get_args
from .exceptions import ValidationError


class SchemaValidator:
    """
    Валидатор схемы входных данных.
    
    Поддерживаемые правила:
    - required: обязательное поле
    - type: ожидаемый тип (int, str, bool)
    - min_len: минимальная длина (для строк)
    - min/max: диапазон значений (для чисел)
    - allowed_values: допустимые значения
    """
    
    def __init__(self, schema: Dict[str, Dict[str, Any]]):
        self.schema = schema
    
    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Валидировать данные по схеме.
        
        Args:
            data: Словарь с входными данными
            
        Returns:
            Валидированные данные (копия, без мутации оригинала)
            
        Raises:
            ValidationError: При нарушении правил валидации
        """
        validated_data = data.copy()
        errors: list[str] = []
        
        for field_name, rules in self.schema.items():
            value = validated_data.get(field_name)
            
            if rules.get("required", False) and value is None:
                errors.append(f"Field '{field_name}' is required")
                continue
            
            if value is None:
                continue
            
            expected_type = rules.get("type")
            if expected_type and not isinstance(value, expected_type):
                errors.append(
                    f"Field '{field_name}' must be {expected_type.__name__}, "
                    f"got {type(value).__name__}"
                )
                continue
            
            if "min_len" in rules and isinstance(value, str):
                if len(value) < rules["min_len"]:
                    errors.append(
                        f"Field '{field_name}' must be at least "
                        f"{rules['min_len']} characters, got {len(value)}"
                    )
            
            if "max_len" in rules and isinstance(value, str):
                if len(value) > rules["max_len"]:
                    errors.append(
                        f"Field '{field_name}' must be at most "
                        f"{rules['max_len']} characters, got {len(value)}"
                    )
            
            if "min" in rules and isinstance(value, (int, float)):
                if value < rules["min"]:
                    errors.append(
                        f"Field '{field_name}' must be >= {rules['min']}, "
                        f"got {value}"
                    )
            
            if "max" in rules and isinstance(value, (int, float)):
                if value > rules["max"]:
                    errors.append(
                        f"Field '{field_name}' must be <= {rules['max']}, "
                        f"got {value}"
                    )
            
            if "allowed_values" in rules:
                if value not in rules["allowed_values"]:
                    errors.append(
                        f"Field '{field_name}' must be one of "
                        f"{rules['allowed_values']}, got '{value}'"
                    )
        
        if errors:
            raise ValidationError("; ".join(errors))
        
        return validated_data