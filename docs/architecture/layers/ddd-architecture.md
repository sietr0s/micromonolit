# Domain-Driven Design в микросервисах BCM

## Основные концепции DDD

### 1. Bounded Context (Ограниченный контекст)
Каждый микросервис представляет собой ограниченный контекст с четкими границами.

**Примеры в BCM:**
- `ms_community` - Управление сообществами и профилями
- `ms_auth` - Аутентификация и авторизация  
- `ms_messenger` - Обмен сообщениями
- `ms_public_events` - Публичные мероприятия

### 2. Ubiquitous Language (Единый язык)
Один язык для обсуждения домена в коде, документации и коммуникации.

**Реализация:**
- Имена классов и методов отражают доменные понятия
- Комментарии и документация используют доменные термины
- Схемы данных (Pydantic) названы в соответствии с доменом

### 3. Aggregate Root (Корень агрегата)
Сущность, которая контролирует доступ к группе связанных объектов.

**Пример в ms_community:**
```python
class Community(Model):
    """Корень агрегата Сообщество."""
    id = fields.UUIDField(pk=True)
    name = fields.CharField(max_length=255)
    slug = fields.CharField(max_length=255, unique=True)
    
    # Связанные сущности
    profiles: fields.ReverseRelation["Profile"]
    events: fields.ReverseRelation["Event"]
    
    class Meta:
        table = "communities"
```

### 4. Value Objects (Объекты-значения)
Неизменяемые объекты без идентификатора, определяемые своими атрибутами.

**Реализация через Enum:**
```python
class CommunityStatusEnum(str, Enum):
    """Статусы сообщества."""
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    BANNED = "banned"
```

## Тактические паттерны DDD в BCM

### Доменные модели (Models)
```python
# app/models/community.py
class Community(Model):
    id = fields.UUIDField(pk=True)
    name = fields.CharField(max_length=255)
    status = fields.CharEnumField(CommunityStatusEnum, default=CommunityStatusEnum.DRAFT)
    created_at = fields.DatetimeField(auto_now_add=True)
    
    class Meta:
        table = "communities"
```

### Репозитории (Repositories)
```python
# app/repositories/community.py
class CommunityRepository(BaseRepository[Community]):
    model = Community
    
    async def get_by_slug(self, slug: str) -> Community | None:
        return await self.get(slug=slug)
    
    async def get_active_communities(self) -> list[Community]:
        return await self.get_list(status=CommunityStatusEnum.ACTIVE)
```

### Сервисы приложения (Services)
```python
# app/services/community.py
class CommunityService:
    def __init__(self, repository: CommunityRepository):
        self._repository = repository
    
    async def create_community(self, name: str, slug: str) -> Community:
        # Бизнес-правила
        if await self._repository.get_by_slug(slug):
            raise ValidationError(f"Community with slug {slug} already exists")
        
        # Создание агрегата
        community = await self._repository.create(
            name=name,
            slug=slug,
            status=CommunityStatusEnum.DRAFT
        )
        
        # Доменные события
        await self._publish_community_created(community)
        
        return community
```

## Стратегическое проектирование

### Контекстные карты (Context Mapping)
```
ms_auth (Аутентификация)
    ↑
    | Shared Kernel (общее ядро)
    ↓
ms_community (Сообщества) ←→ ms_messenger (Сообщения)
    ↑
    | Conformist (соответствие)
    ↓
ms_public_events (Мероприятия)
```

### Стили интеграции
1. **Shared Kernel** - Общие библиотеки (bcp_project)
2. **Customer-Supplier** - Явные контракты между микросервисами
3. **Conformist** - Следование стандартам платформы
4. **Anti-Corruption Layer** - Защита от изменений во внешних системах

## Практические рекомендации

### 1. Начинайте с доменного моделирования
- Определите bounded contexts
- Выявите aggregate roots
- Спроектируйте value objects

### 2. Используйте единый язык
- Названия в коде = термины домена
- Избегайте технических терминов в доменном слое
- Документируйте глоссарий домена

### 3. Защищайте инварианты
- Бизнес-правила в доменных моделях
- Валидация в агрегатах
- Транзакционная целостность

### 4. Проектируйте для изменений
- Изолируйте volatile части
- Используйте интерфейсы для инфраструктуры
- Поддерживайте backward compatibility

## Пример полного цикла DDD

```python
# 1. Доменная модель
class Order(Model):
    status = fields.CharEnumField(OrderStatusEnum)
    items: fields.ReverseRelation["OrderItem"]
    
    def add_item(self, product_id: UUID, quantity: int):
        # Доменная логика
        if self.status != OrderStatusEnum.DRAFT:
            raise DomainError("Cannot modify confirmed order")
        # ...

# 2. Репозиторий  
class OrderRepository(BaseRepository[Order]):
    model = Order
    
    async def get_draft_orders(self, user_id: UUID) -> list[Order]:
        return await self.get_list(user_id=user_id, status=OrderStatusEnum.DRAFT)

# 3. Сервис приложения
class OrderService:
    async def create_order(self, user_id: UUID, items: list[OrderItemDTO]) -> Order:
        # Создание агрегата
        order = await self._repository.create(
            user_id=user_id,
            status=OrderStatusEnum.DRAFT
        )
        
        # Добавление элементов
        for item in items:
            order.add_item(item.product_id, item.quantity)
        
        # Сохранение
        await order.save()
        
        # Публикация события
        await self._event_publisher.publish(OrderCreatedEvent(order_id=order.id))
        
        return order
```