from src.bus.command_bus import CommandBus
from src.commands.business import (
    CreateUserCommand,
    GrantRoleCommand,
    UpdateUserAgeCommand,
)
from src.metrics.metrics import Metrics
from src.exceptions import BusinessError
from src.validation.exceptions import ValidationError


def main():
    bus = CommandBus()
    bus.register(CreateUserCommand)
    bus.register(GrantRoleCommand)
    bus.register(UpdateUserAgeCommand)
    
    print("Зарегистрированные команды:")
    for cmd in bus.get_registered_commands():
        print(f"   - {cmd}")

    ctx = {"users": []}

    print("\n1. Создаём пользователя 'john'")

    try:
        user = bus.run(
            "create_user",
            ctx,
            username="john",
            email="john@test.com",
            age=25
        )
        print(f"Пользователь создан: {user}")
    except (ValidationError, BusinessError) as e:
        print(f"Ошибка: {e}")

    print("\n2. Выдаём роль 'admin' пользователю john")

    try:
        result = bus.run(
            "grant_role",
            ctx,
            user_id=1,
            role="admin"
        )
        print(f"Роль выдана: {result}")
    except (ValidationError, BusinessError) as e:
        print(f"Ошибка: {e}")

    print("\n3. Обновляем возраст пользователя")

    try:
        result = bus.run(
            "update_user_age",
            ctx,
            user_id=1,
            age=30
        )
        print(f"Возраст обновлён: {result}")
    except (ValidationError, BusinessError) as e:
        print(f"Ошибка: {e}")

    print("\n4. Попытка создать пользователя с существующим именем")

    try:
        bus.run(
            "create_user",
            ctx,
            username="john",
            email="other@test.com"
        )
    except BusinessError as e:
        print(f"Бизнес-ошибка: {e}")

    print("\n5. Попытка создать пользователя с коротким именем")

    try:
        bus.run(
            "create_user",
            ctx,
            username="ab",
            email="test@test.com"
        )
    except ValidationError as e:
        print(f"Ошибка валидации: {e}")

    print("\n6. Сбор метрик")

    metrics = Metrics().snapshot()
    print("Метрики выполнения команд:")

    for cmd_name, data in metrics.items():
        print(f"\nКоманда: {cmd_name}")
        print(f"   Вызовов: {data['calls']}")
        print(f"   Ошибок: {data['errors']}")
        print(f"   Среднее время: {data['avg_duration']:.6f} сек")
        print(f"   Success rate: {data['success_rate']:.1%}")

    print("Финальное состояние контекста:")
    for user in ctx["users"]:
        print(f"   {user}")


if __name__ == "__main__":
    main()