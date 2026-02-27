# Command Bus

## Установка и запуск

1. Установите зависимости 
```bash
pip install -r requirements.txt
```

2. Запустите пример:

```bash
python main.py
```

3. Запустите тесты:

```bash
pytest tests/ -v
```

---

## Архитектура решения

### Общая структура

```
src/
├── bus/
│   └── command_bus.py      # CommandBus — диспетчер команд
├── commands/
│   ├── base.py             # Абстрактный класс Command
│   └── business/           # Бизнес-команды
│       ├── create_user.py
│       ├── grant_role.py
│       └── update_user_age.py
├── decorators/
│   ├── validated.py        # @validated — валидация входных данных
│   └── instrumented.py     # @instrumented — сбор метрик
├── metrics/
│   └── metrics.py          # Metrics — сбор метрик выполнения
├── validation/
│   ├── schema.py           # SchemaValidator — валидация по схеме
│   └── exceptions.py       # ValidationError
└── exceptions.py           # Базовые исключения
```

### Ядро системы

#### 1. Command (базовый класс)

Абстрактный класс команды, содержащий только бизнес-логику:

```python
from src.commands.base import Command

class MyCommand(Command):
    name = "my_command"
    schema = {...}  # Схема валидации
    
    @instrumented
    @validated(schema)
    def execute(self, ctx: dict, **kwargs):
        # Только бизнес-логика
        pass
```

Инварианты:
- Команда не должна логировать
- Команда не должна собирать метрики
- Команда не должна валидировать параметры вручную

#### 2. CommandBus

Отвечает за регистрацию и выполнение команд:

```python
from src.bus.command_bus import CommandBus
from src.commands.business import CreateUserCommand

bus = CommandBus()
bus.register(CreateUserCommand)

result = bus.run("create_user", ctx, username="john", email="john@test.com")
```

Pipeline выполнения:
1. Поиск команды по имени
2. Замер времени выполнения и метрики (`@instrumented`)
2. Валидация входных параметров (`@validated`)
5. Вызов `command.execute(...)`
6. Обработка ошибок

#### 3. Metrics

Сбор метрик выполнения команд (singleton, thread-safe):

```python
from src.metrics.metrics import Metrics

metrics = Metrics()
metrics.record_success("create_user", 0.025)
metrics.record_error("create_user", 0.010, "ValidationError")

snapshot = metrics.snapshot()
# {
#     "create_user": {
#         "calls": 1,
#         "errors": 1,
#         "avg_duration": 0.0175,
#         "success_rate": 0.5
#     }
# }
```

Метрики:
- Количество успешных вызовов
- Количество ошибок
- Среднее время выполнения
- Процент успешных выполнений

---

## Декораторы

### @validated

Валидация входных параметров на основе схемы команды.

Пример схемы:

```python
schema = {
    "username": {
        "required": True,
        "type": str,
        "min_len": 3,
        "max_len": 50,
    },
    "age": {
        "required": False,
        "type": int,
        "min": 0,
        "max": 130,
    },
    "role": {
        "required": True,
        "type": str,
        "allowed_values": ["admin", "user", "moderator"],
    },
}
```

Поддерживаемые правила:

| Правило | Описание | Типы |
|---------|----------|------|
| `required` | Обязательное поле | все |
| `type` | Ожидаемый тип | int, str, bool |
| `min_len` | Минимальная длина | str |
| `max_len` | Максимальная длина | str |
| `min` | Минимальное значение | int, float |
| `max` | Максимальное значение | int, float |
| `allowed_values` | Допустимые значения | все |

Использование:

```python
from src.decorators.validated import validated

class CreateUserCommand(Command):
    schema = {
        "username": {"required": True, "type": str, "min_len": 3},
    }
    
    @validated(schema)
    def execute(self, ctx, **kwargs):
        # kwargs уже валидированы
        username = kwargs["username"]
```

Особенности:
- При ошибке выбрасывается `ValidationError`
- Входные данные не мутируются (создаётся копия)
- Использует `functools.wraps` для сохранения метаданных функции

### @instrumented

Замер времени и запись метрик.

Особенности:
- Запись успеха или ошибки в Metrics
- Использует `functools.wraps`

Порядок декораторов:

```python
@instrumented 
@validated(schema) 
def execute(self, ctx, **kwargs):
    pass
```

Если поменять порядок, валидация не будет включена в замер времени и метрика не будет записана при ошибке валидации.

---

## Пример потенциального production-бага

### Контекст как mutable state

Проблема:

Команды модифицируют `ctx` напрямую:

```python
def execute(self, ctx, **kwargs):
    ...
    ctx["users"].append(new_user)
```

Это может привести к неожиданным побочным эффектам, если один `ctx` передаётся в несколько команд.

Способ предотвращения:

1. Документировать контракт: Явно указать, что `ctx` — это mutable state, который команды могут модифицировать
2. Использовать копию контекста:

```python
def run(self, name: str, ctx: dict, **kwargs):
    ctx_copy = copy.deepcopy(ctx)
    return command.execute(ctx_copy, **kwargs)
```

3. Или использовать immutable context:

```python
@dataclass
class CommandContext:
    users: List[User]
    ...
```

---

## Тестирование

```bash
pytest tests/ -v
```

Тест-сценарии:

1. Успешное выполнение команды
2. Ошибка валидации (неверный тип, недостаточная длина, отсутствующее поле)
3. Бизнес-ошибка (дубликат пользователя, пользователь не найден)
4. Корректность метрик (подсчёт вызовов, ошибок, времени)
5. Отсутствие побочных эффектов (shared state между разными контекстами)
6. Агрегация метрик при множественных вызовах
