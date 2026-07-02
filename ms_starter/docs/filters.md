# Универсальная фильтрация запросов

## Обзор

Модуль `src/base/filters.py` предоставляет механизм универсальной фильтрации для SQLAlchemy-запросов. Используется в внутренних роутах (`/internal/`) для динамической фильтрации данных без хардкода условий в коде.

## Расположение

```
src/base/filters.py
```

> **Примечание:** Файл находится в `src/base/`, а не в `src/core/`, как указано в некоторых местах документации.

## Архитектура

### Операторы фильтрации

Поддерживаемые операторы определены в `FilterOperator`:

| Оператор | Описание | Пример |
|----------|----------|--------|
| `eq` | Равно (`=`) | `auth_id+eq+550e8400-...` |
| `ne` | Не равно (`!=`) | `status+ne+deleted` |
| `gt` | Больше (`>`) | `age+gt+18` |
| `ge` | Больше или равно (`>=`) | `age+ge+18` |
| `lt` | Меньше (`<`) | `age+lt+65` |
| `le` | Меньше или равно (`<=`) | `age+le+65` |
| `like` | LIKE (регистрозависимый) | `name+like+%test%` |
| `ilike` | ILIKE (регистронезависимый) | `name+ilike+%ivan%` |
| `in` | В списке | `status+in+active,pending` |

### Структура данных

#### `Filter`

Pydantic-модель, представляющая один фильтр:

```python
class Filter(PydanticModel):
    field: str                # Имя поля модели
    operator: FilterOperator  # Оператор сравнения
    value: str                # Значение (для IN — строка через запятую)
```

## API

### `parse_filters(raw: list[str]) -> list[Filter]`

Парсит список строк формата `field+operator+value` в объекты `Filter`.

**Параметры:**
- `raw` — список строк, например: `["auth_id+eq+uuid", "email+ilike+%test%"]`

**Возвращает:**
- Список объектов `Filter`
- Некорректные строки silently пропускаются

**Пример:**
```python
raw_filters = ["auth_id+eq+550e8400-e29b-41d4-a716-446655440000", "email+ilike+%test%"]
filters = parse_filters(raw_filters)
# Результат: [Filter(field="auth_id", operator=FilterOperator.EQ, value="550e8400-..."), ...]
```

### `apply_filters(stmt: Select, model: type, filters: list[Filter]) -> Select`

Применяет список фильтров к SQLAlchemy `select()`-запросу.

**Параметры:**
- `stmt` — исходный SQLAlchemy select-запрос
- `model` — SQLAlchemy модель (для доступа к полям)
- `filters` — список объектов `Filter`

**Возвращает:**
- Модифицированный select-запрос (immutable pattern)

**Особенности:**
- Неизвестные поля модели silently пропускаются
- Возвращает новый объект запроса (не мутирует исходный)

**Пример:**
```python
from sqlalchemy import select
from src.modules.users.models import User
from src.base.filters import parse_filters, apply_filters

# Исходный запрос
stmt = select(User)

# Применяем фильтры
raw = ["auth_id+eq+550e8400-e29b-41d4-a716-446655440000"]
filters = parse_filters(raw)
stmt = apply_filters(stmt, User, filters)

# Выполняем
result = await session.execute(stmt)
```

## Использование в роутах

Все роуты, возвращающие списки, поддерживают фильтрацию через параметр `filters`:

### Пример: `/internal/users/`

```python
from fastapi import APIRouter
from sqlalchemy import select
from src.core.database import get_db_session
from src.modules.users.models import User
from src.base.filters import parse_filters, apply_filters

router = APIRouter(prefix="/internal/users", tags=["Internal Users"])


@router.get("/")
async def get_users(
    filters: list[str] = Query(default_factory=list, description="field+operator+value"),
    db_session=Depends(get_db_session),
):
    stmt = select(User)

    # Применяем фильтры
    if filters:
        parsed_filters = parse_filters(filters)
        stmt = apply_filters(stmt, User, parsed_filters)

    result = await db_session.execute(stmt)
    users = result.scalars().all()

    return users
```

**Запрос:**
```
GET /internal/users/?filters=auth_id+eq+550e8400-...&filters=email+ilike+%test%
```

### Доступные эндпоинты с фильтрацией

| Модуль | Эндпоинт | Описание |
|--------|----------|----------|
| **users** | `GET /internal/users/` | Список пользователей |
| **media** | `GET /internal/media/` | Список файлов |
| **notifications** | `GET /notifications/templates/` | Список шаблонов уведомлений |
| **notifications** | `GET /notifications/history/` | История отправленных уведомлений |
| **telegram_clients** | `GET /telegram/` | Список Telegram-аккаунтов пользователя |

**Примеры запросов:**

```bash
# Фильтрация файлов по имени
GET /internal/media/?filters=filename+like+report

# Фильтрация шаблонов по типу канала
GET /notifications/templates/?filters=channel+eq+email

# Фильтрация аккаунтов по статусу подключения
GET /telegram/?filters=is_connected+eq+true

# Комбинированная фильтрация
GET /internal/media/?filters=is_public+eq+true&filters=filename+like+doc
```

## Тестирование

Фильтры легко тестируются благодаря чистым функциям:

```python
from src.base.filters import parse_filters, apply_filters, FilterOperator


def test_parse_filters():
    raw = ["age+gt+18", "status+eq+active"]
    result = parse_filters(raw)
    
    assert len(result) == 2
    assert result[0].field == "age"
    assert result[0].operator == FilterOperator.GT
    assert result[0].value == "18"


def test_apply_filters():
    from src.modules.users.models import User
    from sqlalchemy import select

    stmt = select(User)
    filters = parse_filters(["auth_id+eq+550e8400-..."])
    stmt = apply_filters(stmt, User, filters)

    # Проверка сгенерированного SQL
    print(stmt)  # SELECT ... WHERE auth_id = :param_1
```

## Особенности реализации

### Обработка `IN` оператора

Значение для `in` передаётся как строка через запятую:

```python
# Вход
"status+in+active,pending,deleted"

# Парсинг
Filter(field="status", operator=FilterOperator.IN, value="active,pending,deleted")

# Применение
col.in_("active,pending,deleted".split(","))  # ['active', 'pending', 'deleted']
```

### Silent пропуск ошибок

- Некорректные строки в `parse_filters` пропускаются без ошибки
- Неизвестные поля модели в `apply_filters` пропускаются без ошибки

Это позволяет использовать фильтры в API без риска 500-х ошибок при некорректном запросе.

### Типы значений

Все значения передаются как `str`. Преобразование типов происходит неявно:
- UUID — как строка (совпадает с SQLAlchemy)
- Числа — SQLAlchemy автоматически конвертирует
- Даты — как ISO 8601 строки

## Интеграция с Pydantic

`Filter` использует Pydantic v2 для валидации:

```python
from pydantic import TypeAdapter
from src.base.filters import Filter

adapter = TypeAdapter(list[Filter])
data = [
    {"field": "age", "operator": "gt", "value": "18"},
    {"field": "status", "operator": "eq", "value": "active"}
]
filters = adapter.validate_python(data)
```

## См. также

- [Архитектура](architecture.md) — раздел "Фильтрация"
- [Internal API](api.md#internal) — использование фильтров в `/internal/` роутах
- [BaseRepository](architecture.md#слои-внутри-модуля) — где применяется фильтрация
