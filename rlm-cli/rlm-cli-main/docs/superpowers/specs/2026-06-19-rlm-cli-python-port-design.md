# Дизайн: Переписывание rlm-cli на Python (минимальная версия)

**Дата:** 19 июня 2026 г.
**Тема:** Полный порт rlm-cli с TypeScript/Node.js на Python с упрощением архитектуры
**Версия:** 1.0

## Резюме

Проект rlm-cli — CLI для Recursive Language Models (RLM), реализующий Algorithm 1 из статьи arXiv:2512.24601. Текущая версия написана на TypeScript/Node.js с поддержкой sandbox, интерактивного REPL, benchmark viewer и множества LLM провайдеров.

**Цель:** Полностью переписать проект на Python, избавившись от зависимостей от Node.js, с минимальным набором функций и поддержкой кастомных API endpoints через конфигурационный файл.

**Требования от пользователя:**
- Минимальный набор: только базовый RLM цикл без sandbox и интерактивного режима
- Полностью избавиться от Node.js — Python должен работать независимо
- Только Linux/macOS (без Windows)
- Кастомный API URL только через конфиг-файл

## 1. Архитектура и компоненты

```
rlm-cli-python/
├── bin/
│   └── rlm                 # Главный исполняемый файл (shebang + python)
├── src/
│   ├── __init__.py
│   ├── cli.py              # CLI interface (typer/click)
│   ├── config.py           # Конфигурация и загрузка провайдеров
│   ├── repl.py             # Python REPL manager (аналог repl.ts)
│   ├── rlm_algorithm.py    # Алгоритм RLM (Algorithm 1 из статьи)
│   ├── models.py           # Pydantic модели для данных
│   └── providers.py        # Абстракция LLM провайдеров
├── runtime/
│   └── runtime.py          # Python runtime (аналог src/runtime.py)
├── pyproject.toml          # Конфигурация Python пакета
└── README.md
```

### Компоненты

1. **cli.py** — точка входа, парсинг аргументов, выбор режимов
2. **config.py** — загрузка `rlm_config.yaml`, кастомных провайдеров, API ключей
3. **providers.py** — абстракция над LLM API (аналог pi-ai, но на Python)
4. **repl.py** — управление Python subprocess с протоколом JSON
5. **rlm_algorithm.py** — реализация Algorithm 1 из статьи
6. **runtime.py** — выполнение кода в изолированном пространстве

## 2. Данные и модели

### Конфигурация (rlm_config.yaml)

```yaml
max_iterations: 20
max_sub_queries: 50
truncate_len: 5000
metadata_preview_lines: 20

# Опционально: дешевая модель для sub-queries
sub_model: gpt-4o-mini

# Кастомные провайдеры
custom_providers:
  - name: "My Company AI"
    url: "https://internal-api.company.com/v1"
    api_key_env: "MY_COMPANY_API_KEY"
    models:
      - id: "my-company-sonnet"
        name: "Company Sonnet 4"
        context_window: 128000
```

### Pydantic модели

```python
from pydantic import BaseModel
from typing import List, Optional

class ModelConfig(BaseModel):
    id: str
    name: str
    provider: str
    base_url: Optional[str] = None
    context_window: int
    max_tokens: int
    cost_input: float = 0
    cost_output: float = 0

class Config(BaseModel):
    max_iterations: int
    max_sub_queries: int
    truncate_len: int
    sub_model: Optional[str] = None
    custom_providers: List[ModelConfig] = []
```

## 3. Работа с LLM провайдерами

### Абстракция (providers.py)

```python
from abc import ABC, abstractmethod
from typing import Optional, AsyncIterator
import aiohttp

class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        pass
    
    @abstractmethod
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        pass

class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.base_url = base_url
    
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        # Реализация вызова OpenAI API
        ...

class AnthropicProvider(LLMProvider):
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        # Реализация вызова Anthropic API
        ...

class CustomOpenAICompatibleProvider(OpenAIProvider):
    """Наследник для кастомных endpoints, совместимых с OpenAI API"""
    pass
```

### Загрузка провайдеров

1. Проверка env-переменных (ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY)
2. Загрузка `~/.rlm/credentials` (формат .env)
3. Чтение `rlm_config.yaml` для кастомных провайдеров
4. Создание клиента на основе конфигурации

### Кастомный API URL

- Пользователь добавляет запись в `custom_providers` в конфиге
- Provider определяет, что это OpenAI-совместимый API → использует `CustomOpenAICompatibleProvider`
- При вызове LLM используется `base_url` из конфига

## 4. Python REPL Manager (repl.py)

### Класс PythonREPL

```python
import subprocess
import json
import threading
import queue
import time
import uuid
from typing import Optional, Dict, Any

class PythonREPL:
    def __init__(self, timeout: int = 300):
        self.proc: Optional[subprocess.Popen] = None
        self.reader_thread: Optional[threading.Thread] = None
        self.message_queue = queue.Queue()
        self.pending_queries: Dict[str, threading.Event] = {}
        self.result_store: Dict[str, str] = {}
        self.write_lock = threading.Lock()
        self.timeout = timeout
        
    def start(self, sandbox: bool = False) -> None:
        """Запуск Python subprocess"""
        # Если sandbox=True, использовать bwrap/sandbox-exec (но по требованию - упрощаем)
        cmd = [sys.executable, "-u", str(runtime_path)]
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env={"PYTHONUNBUFFERED": "1"}
        )
        self.reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self.reader_thread.start()
        self._wait_for_message("ready", timeout=10)
    
    def execute(self, code: str) -> Dict[str, Any]:
        """Выполнить код в REPL"""
        msg_id = str(uuid.uuid4())
        self._send({"type": "exec", "code": code, "id": msg_id})
        event = threading.Event()
        self.pending_queries[msg_id] = event
        
        # Ждем результат
        if not event.wait(timeout=self.timeout):
            raise TimeoutError(f"REPL execution timeout: {msg_id}")
        
        result = self.result_store.pop(msg_id, {})
        return result
    
    def set_context(self, context: str) -> None:
        self._send({"type": "set_context", "value": context})
        self._wait_for_message("context_set")
    
    def shutdown(self) -> None:
        self._send({"type": "shutdown"})
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=2)
```

### Протокол сообщений (JSON, line-delimited)

**От Python к Python (запрос):**
```json
{
  "type": "llm_query",
  "id": "uuid",
  "sub_context": "...",
  "instruction": "..."
}
```

**От Python к Python (ответ):**
```json
{
  "type": "llm_result",
  "id": "uuid",
  "result": "..."
}
```

## 5. RLM Algorithm (rlm_algorithm.py)

### Algorithm 1 из статьи

```python
from typing import List, Optional
import asyncio

class RLMAlgorithm:
    def __init__(self, config: Config, repl: PythonREPL):
        self.config = config
        self.repl = repl
        self.conversation: List[Dict] = []
    
    async def run(self, context: str, query: str) -> str:
        """Algorithm 1: RLM loop"""
        # Инициализация
        self.repl.set_context(context)
        
        # Метаданные для system prompt
        metadata = self._build_metadata(context)
        
        # Начальный system prompt + query
        self.conversation = [
            {"role": "system", "content": metadata},
            {"role": "user", "content": f"Query: {query}"}
        ]
        
        for iteration in range(1, self.config.max_iterations + 1):
            # 1. Получить код от LLM
            code = await self._call_model(self.conversation, iteration)
            
            # 2. Выполнить код
            exec_result = await self._execute_code(code)
            
            # 3. Проверка на FINAL()
            if exec_result.get("has_final"):
                return exec_result["final_value"]
            
            # 4. Добавить output в историю
            self.conversation.append({
                "role": "user",
                "content": self._build_next_message(exec_result, iteration)
            })
        
        return "Maximum iterations reached without FINAL()"
    
    async def _call_model(self, conversation: List[Dict], iteration: int) -> str:
        """Вызов LLM для получения Python кода"""
        # Выбор модели: если iteration == 1 и есть sub_model, использовать основную
        # иначе использовать sub_model если настроено
        model = self._select_model(iteration)
        
        prompt = self._build_prompt(conversation, iteration)
        response = await provider.complete(model=model, prompt=prompt)
        return response
    
    async def _execute_code(self, code: str) -> Dict[str, Any]:
        """Выполнить код в Python REPL"""
        result = self.repl.execute(code)
        return result
    
    def _select_model(self, iteration: int) -> str:
        """Выбор модели для вызова"""
        if iteration == 1 and self.config.sub_model:
            return self.config.sub_model
        return "main-model"  # основная модель из конфига
```

## 6. CLI Interface (cli.py)

### Команды

```python
import typer
from pathlib import Path

app = typer.Typer(pretty_exceptions_show_locals=False)

@app.command()
def run(
    query: str,
    file: Optional[Path] = typer.Option(None, "--file", "-f", help="Load file as context"),
    url: Optional[str] = typer.Option(None, "--url", "-u", help="Fetch URL as context"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Override default model"),
    config: Optional[Path] = typer.Option("rlm_config.yaml", "--config", "-c", help="Path to config file")
):
    """Run RLM on a query with optional context from file or URL"""
    # Загрузка конфига
    cfg = load_config(config)
    
    # Загрузка контекста
    context = ""
    if file:
        context = read_file(file)
    elif url:
        context = fetch_url(url)
    
    # Инициализация REPL
    repl = PythonREPL()
    repl.start(sandbox=False)  # Упрощение: без sandbox
    
    # Запуск RLM
    algorithm = RLMAlgorithm(cfg, repl)
    result = asyncio.run(algorithm.run(context, query))
    
    print(result)
    repl.shutdown()

@app.command()
def interactive():
    """Start interactive REPL (не в минимальной версии, но можно добавить позже)"""
    typer.echo("Interactive mode not implemented in minimal version")
    typer.echo("Use 'rlm run' for single-shot queries")

@app.command()
def benchmark(dataset: str, index: Optional[int] = None):
    """Run benchmark on a dataset (не в минимальной версии)"""
    typer.echo("Benchmark not implemented in minimal version")

def main():
    app()
```

## 7. Конфигурация и безопасность

### Приоритет загрузки API ключей

1. Shell environment variables (высший приоритет)
2. `.env` файл в cwd или package root
3. `~/.rlm/credentials` (персистентные ключи)

### Структура `~/.rlm/`

```
~/.rlm/
├── credentials          # API ключи (формат .env)
├── settings.json        # Дополнительные настройки (не используется в минимале)
└── sessions/            # Папка сессий (не используется в минимале)
```

### Безопасность

- **Без sandbox** — предупреждение при запуске
- **Контекст** — только файлы/URL, которые пользователь явно указал
- **Осторожность** — документация с предупреждениями

## 8. Тестирование

### Тестовые сценарии

```python
# test_repl.py
def test_repl_execute():
    repl = PythonREPL()
    repl.start(sandbox=False)
    repl.set_context("test context")
    result = repl.execute("FINAL('test')")
    assert result["has_final"]
    assert result["final_value"] == "test"
    repl.shutdown()

# test_rlm.py
def test_rlm_simple():
    cfg = Config(max_iterations=3)
    repl = PythonREPL()
    repl.start(sandbox=False)
    algo = RLMAlgorithm(cfg, repl)
    result = asyncio.run(algo.run(context, query))
    assert result != ""
    repl.shutdown()
```

### Запуск тестов

```bash
pytest test/
```

## План реализации

1. **Создание проекта** — `pyproject.toml`, структура папок
2. **Реализация `runtime.py`** — минимальный Python REPL с протоколом
3. **Реализация `config.py`** — загрузка конфига и провайдеров
4. **Реализация `providers.py`** — абстракция LLM провайдеров
5. **Реализация `repl.py`** — PythonREPL менеджер
6. **Реализация `rlm_algorithm.py`** — Algorithm 1
7. **Реализация `cli.py`** — CLI с typer
8. **Написание README.md** — инструкции по установке и использованию
9. **Тесты** — базовые юнит-тесты
10. **Документация** — примеры конфигурации кастомных провайдеров

## Сборка и установка

```bash
# Разработка
pip install -e .
rlm run "Explain RLM" --file document.txt

# Сборка для PyPI
python -m build
twine upload dist/*
```

## Вопросы и решения

### Вопрос: Как быть с `@mariozechner/pi-ai`?
**Решение:** Не использовать эту библиотеку. Написать свою абстракцию на Python с поддержкой OpenAI, Anthropic, Google и кастомных endpoints.

### Вопрос: Sandbox?
**Решение:** В минимальной версии sandbox не реализовывать. Добавить предупреждение при запуске. В будущем можно добавить опцию `--sandbox`.

### Вопрос: Интерактивный режим?
**Решение:** Не включать в минимальную версию. CLI только для `rlm run`. Интерактивный режим — будущее улучшение.

### Вопрос: Windows?
**Решение:** Не поддерживать. Только Linux/macOS.

### Вопрос: Кастомный API URL?
**Решение:** Только через `rlm_config.yaml` в секции `custom_providers`.

---

## Статус

✅ **Дизайн одобрен пользователем** — 19 июня 2026 г.

**Следующий шаг:** Инвокировать навык `writing-plans` для создания детального плана реализации.
