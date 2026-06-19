# RLM CLI (Python Port)

Recursive Language Models (RLM) CLI tool for solving complex problems through iterative Python code execution and LLM assistance.

This is a Python port of the original [rlm-cli](https://github.com/vipulmaheshwari/rlm-cli) implementation.

## Features

- **Recursive problem solving**: Decomposes complex problems into sub-queries
- **Interactive Python REPL**: Execute Python code to explore and analyze
- **Multi-provider support**: OpenAI, Anthropic Claude, Google Gemini, and custom OpenAI-compatible APIs
- **Batch processing**: Run benchmarks on multiple problems
- **Configurable**: Customizable via `rlm_config.yaml`

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd rlm-cli

# Install dependencies
pip install -e .

# Or with uv (recommended)
uv pip install -e .
```

## Configuration

RLM uses a configuration file `rlm_config.yaml` in the current directory or `~/.rlm/config.yaml`.

Example configuration:

```yaml
max_iterations: 20
max_sub_queries: 50
truncate_len: 5000
metadata_preview_lines: 20
sub_model: "gpt-4"
custom_providers:
  - id: "my-model"
    name: "My Custom Model"
    provider: "custom"
    base_url: "https://api.custom.com/v1"
    context_window: 128000
    max_tokens: 4096
```

### API Keys

API keys can be set via environment variables or `~/.rlm/credentials` file:

```bash
# Environment variables
export ANTHROPIC_API_KEY="your-key"
export OPENAI_API_KEY="your-key"
export GEMINI_API_KEY="your-key"

# Or create ~/.rlm/credentials
echo "ANTHROPIC_API_KEY=your-key" >> ~/.rlm/credentials
echo "OPENAI_API_KEY=your-key" >> ~/.rlm/credentials
```

## Usage

### Solve a Problem

```bash
rlm run "Your problem description here"
```

Example:

```bash
rlm run "Write a Python function to calculate factorial"
```

### Interactive Mode

Start an interactive REPL session:

```bash
rlm interactive
```

In interactive mode, you can:
- Type Python code to execute
- Type `clear` to reset the REPL
- Type `exit` to quit

### Benchmark Mode

Run multiple problems from a JSON file:

```bash
rlm benchmark problems.json --output results.json
```

`problems.json` format:

```json
[
  {
    "problem": "Calculate 2+2",
    "expected": "4"
  },
  {
    "problem": "Write a hello world program",
    "expected": "Hello, World!"
  }
]
```

### Command Options

```
--provider, -p:     LLM provider (openai, anthropic, google, custom)
--model, -m:        Model name (overrides config)
--max-iterations:   Maximum iterations (default: 20)
--max-sub-queries:  Maximum sub-queries per iteration (default: 50)
--verbose, -v:      Enable verbose logging
--config, -c:       Path to config file
```

## Architecture

The implementation follows the RLM algorithm from [arXiv:2512.24601](https://arxiv.org/abs/2512.24601):

1. **Problem Exploration**: Execute Python code to understand the problem
2. **Sub-query Generation**: When stuck, use LLM to generate sub-queries
3. **Recursive Solving**: Apply RLM recursively to sub-problems
4. **Integration**: Combine results into context
5. **Final Answer**: Generate final answer with `FINAL` marker

### Key Components

- `src/providers.py`: LLM provider abstraction (OpenAI, Anthropic, Google, Custom)
- `src/repl.py`: Python REPL manager with JSON protocol
- `runtime/runtime.py`: High-level runtime wrapping REPL
- `src/rlm_algorithm.py`: Core RLM algorithm implementation
- `src/cli.py`: CLI interface with Typer

## Development

### Project Structure

```
rlm-cli/
├── src/                  # Main package
│   ├── __init__.py
│   ├── config.py         # Config loading
│   ├── models.py         # Pydantic models
│   ├── providers.py      # LLM providers
│   ├── repl.py           # REPL manager
│   ├── rlm_algorithm.py  # RLM algorithm
│   └── cli.py            # CLI interface
├── runtime/              # Runtime components
│   ├── __init__.py
│   └── runtime.py        # PythonRuntime wrapper
├── tests/                # Test suite
│   ├── test_config.py
│   ├── test_providers.py
│   ├── test_repl.py
│   ├── test_runtime.py
│   ├── test_rlm_algorithm.py
│   └── test_cli.py
├── pyproject.toml        # Package configuration
└── rlm_config.yaml       # Default configuration (optional)
```

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest tests/

# Run specific test
pytest tests/test_config.py
```

### Code Style

- Python 3.10+
- PEP 8 compliant
- Type hints required
- Asyncio patterns for I/O

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

- Original implementation: [vipulmaheshwari/rlm-cli](https://github.com/vipulmaheshwari/rlm-cli)
- Algorithm: [Recursive Language Models](https://arxiv.org/abs/2512.24601)
