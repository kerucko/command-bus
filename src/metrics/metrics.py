"""Сбор метрик выполнения команд (thread-safe singleton)."""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from threading import Lock


@dataclass
class CommandMetrics:
    """Метрики для одной команды."""
    calls: int = 0
    errors: int = 0
    total_duration: float = 0.0

    @property
    def avg_duration(self) -> float:
        """Среднее время выполнения (включая ошибки)."""
        total = self.calls + self.errors
        return self.total_duration / total if total > 0 else 0.0

    @property
    def success_rate(self) -> float:
        """Процент успешных выполнений."""
        if self.calls == 0:
            return 0.0
        return self.calls  / (self.calls + self.errors)

    def to_dict(self) -> Dict[str, Any]:
        """Преобразовать в словарь."""
        return {
            "calls": self.calls,
            "errors": self.errors,
            "avg_duration": self.avg_duration,
            "success_rate": self.success_rate,
        }


class Metrics:
    """
    Сбор метрик выполнения команд.
    
    Реализован как singleton для глобального доступа.
    Thread-safe с использованием Lock.
    """
    
    _instance: Optional["Metrics"] = None
    _lock = Lock()

    def __new__(cls) -> "Metrics":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._metrics: Dict[str, CommandMetrics] = {}
                    cls._instance._metrics_lock = Lock()
        return cls._instance

    def record_success(self, name: str, duration: float) -> None:
        """Записать успешное выполнение команды."""
        with self._metrics_lock:
            if name not in self._metrics:
                self._metrics[name] = CommandMetrics()
            self._metrics[name].calls += 1
            self._metrics[name].total_duration += duration

    def record_error(self, name: str, duration: float, exc_type: str) -> None:
        """Записать ошибку выполнения команды."""
        with self._metrics_lock:
            if name not in self._metrics:
                self._metrics[name] = CommandMetrics()
            self._metrics[name].errors += 1
            self._metrics[name].total_duration += duration

    def snapshot(self) -> Dict[str, Dict[str, Any]]:
        """Получить текущее состояние всех метрик."""
        with self._metrics_lock:
            return {
                name: metrics.to_dict()
                for name, metrics in self._metrics.items()
            }

    def reset(self) -> None:
        """Сбросить все метрики (для тестирования)."""
        with self._metrics_lock:
            self._metrics.clear()

    def get_command_metrics(self, name: str) -> Optional[CommandMetrics]:
        """Получить метрики конкретной команды."""
        with self._metrics_lock:
            return self._metrics.get(name)