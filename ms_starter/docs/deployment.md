# Запуск и развёртывание

## Локальная разработка

### Установка

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Настройка окружения

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```env
# Обязательно укажите реальный URL БД и секретный ключ
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/modular_monolith
JWT_SECRET_KEY=your-secret-key-here
```

### Запуск

```bash
uvicorn src.main:app --reload
```

- Приложение: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Тесты

```bash
pytest tests/ -v
```

Тесты используют SQLite в памяти — не требуют PostgreSQL.

### Линтинг

```bash
ruff check src/ tests/
```

Автофикс:

```bash
ruff check src/ tests/ --fix
```

---

## Переменные окружения

| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | URL подключения к PostgreSQL |
| `DATABASE_POOL_SIZE` | `5` | Размер пула подключений |
| `JWT_SECRET_KEY` | — | Секретный ключ для JWT (**обязательно сменить!**) |
| `JWT_ALGORITHM` | `HS256` | Алгоритм подписи JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Время жизни токена (минуты) |
| `MESSAGE_BUS` | `in_memory` | Реализация шины: `in_memory` или `kafka` |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Адрес Kafka-брокера |
| `KAFKA_GROUP_ID` | `modular-monolith` | ID consumer group Kafka |
| `APP_TITLE` | `Modular Monolith` | Название приложения в Swagger |
| `DEBUG` | `false` | Режим отладки (SQL-логирование) |
| `TG_API_ID` | `0` | API ID из my.telegram.org (**обязательно для Telegram**) |
| `TG_API_HASH` | — | API Hash из my.telegram.org (**обязательно для Telegram**) |
| `TG_SESSION_DIR` | `sessions` | Директория для хранения session-файлов Telethon |
| `SMTP_HOST` | `localhost` | SMTP сервер |
| `SMTP_PORT` | `587` | Порт SMTP |
| `SMTP_USERNAME` | — | Логин SMTP |
| `SMTP_PASSWORD` | — | Пароль SMTP |
| `SMTP_USE_TLS` | `true` | Использовать TLS |
| `SMTP_FROM_EMAIL` | `noreply@example.com` | Email отправителя |
| `SMTP_FROM_NAME` | `App` | Имя отправителя |
| `TEMPLATES_DIR` | `templates` | Директория файловых Jinja2-шаблонов |
| `MEDIA_STORAGE_PROVIDER` | `local` | Провайдер хранилища: `local` (LocalStorage), `s3` (будущее) |
| `MEDIA_STORAGE_PATH` | `uploads` | Директория для хранения файлов |
| `MEDIA_MAX_SIZE_MB` | `5` | Максимальный размер файла (MB) |

---

## Переключение на Kafka

### 1. Запустите Kafka

```bash
# Docker Compose (пример)
docker-compose up -d kafka zookeeper
```

### 2. Обновите `.env`

```env
MESSAGE_BUS=kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_GROUP_ID=modular-monolith
```

### 3. Перезапустите приложение

```bash
uvicorn src.main:app --reload
```

При `MESSAGE_BUS=kafka` приложение автоматически использует:
- `KafkaProducerBus` вместо `InMemoryProducer`
- `KafkaConsumerRouter` вместо `InMemoryConsumer`

Бизнес-логика модулей **не меняется** — они зависят от интерфейса `MessageBus`.

---

## Вынос модуля в микросервис

Когда модуль нужно выделить в отдельный сервис:

### 1. Скопируйте модуль

Скопируйте `src/modules/<module_name>/` в новый проект.

### 2. Скопируйте общие абстракции

В новый проект понадобятся:
- `src/base/` — BaseModel, BaseRepository, BaseService
- `src/core/config.py` — Settings
- `src/core/database.py` — подключение к БД
- `src/core/exceptions.py` — исключения
- `src/core/security.py` — JWT (если нужно)
- `src/bus/` — шина сообщений

### 3. Замените InMemory на Kafka

В новом сервисе установите `MESSAGE_BUS=kafka`. Модуль уже умеет работать с Kafka — ничего менять не нужно.

### 4. Обновите DI-контейнер

Создайте собственный `dependencies.py` в новом сервисе. Если модуль обращался к данным другого модуля — замените репозиторий на HTTP-клиент:

```python
# Было (монолит):
class UserRepository(BaseRepository[UserProfile]):
    async def get_by_auth_id(self, session, auth_id): ...

# Стало (микросервис):
class UserHTTPClient:
    def __init__(self, http_client: httpx.AsyncClient):
        self._client = http_client

    async def get_by_auth_id(self, _, auth_id):
        response = await self._client.get(f"/users/{auth_id}")
        return response.json()
```

### 5. Обновите main.py

Подключите только нужные роутеры и обработчики:

```python
app = FastAPI(lifespan=lifespan)
app.include_router(my_module_router, prefix="/my-module")
```

### Что НЕ меняется

- **Бизнес-логика** в `service.py` — остаётся без изменений
- **События** — топики и форматы те же самые
- **API-схемы** — Pydantic-модели те же
- **Обработчики** — подписки на шину те же

---

## Настройка Telegram-модуля

### 1. Получите API credentials

1. Перейдите на [my.telegram.org](https://my.telegram.org)
2. Создайте приложение → получите `API ID` и `API Hash`

### 2. Укажите в `.env`

```env
TG_API_ID=12345678
TG_API_HASH=your_api_hash_here
TG_SESSION_DIR=sessions
```

### 3. Запустите приложение

При старте приложение:
- Создаёт директорию `sessions/` (если не существует)
- Подключает все ранее авторизованные Telegram-аккаунты
- Начинает слушать входящие сообщения

### Восстановление сессий

При перезапуске приложения все аккаунты с `is_connected=True` автоматически подключаются из session-файлов. Если сессия устарела — аккаунт помечается как отключённый.
