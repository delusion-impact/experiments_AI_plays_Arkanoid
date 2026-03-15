# Тесты для проекта Arkanoid Game

Этот каталог содержит тесты для всех модулей проекта.

## Структура

```
tests/
├── conftest.py              # Общие фикстуры и настройки
├── ai/                     # Тесты для AI модулей
│   ├── test_ai_player_ball_tracking.py
│   ├── test_ai_player_basic.py
│   ├── test_ai_player_cache.py
│   ├── test_ai_player_init.py
│   ├── test_ai_player_loop_prevention.py
│   ├── test_ai_player_models.py
│   ├── test_ai_player_movement_core_part1.py
│   ├── test_ai_player_movement_core_part2.py
│   ├── test_ai_player_movement_core_part3.py
│   ├── test_ai_player_movement.py
│   ├── test_ai_player_position_optimization_part1.py
│   ├── test_ai_player_position_optimization_part2.py
│   ├── test_ai_player_positioning.py
│   ├── test_ai_player_target_calculation.py
│   ├── test_ai_player_targeting.py
│   ├── test_ai_player_utils.py
│   ├── test_async_trajectory_predictor.py
│   ├── test_config.py
│   ├── test_exceptions.py
│   ├── test_game_state.py
│   ├── test_lazy_learning_system.py
│   ├── test_learning_system.py
│   ├── test_logging_config.py
│   ├── test_performance_logger.py
│   ├── test_performance_monitor.py
│   ├── test_platform_utils.py
│   ├── test_position_optimizer.py
│   ├── test_reaction_time_metrics.py
│   ├── test_rotating_file_handler.py
│   └── test_trajectory_predictor.py
├── game/                   # Тесты для game модулей
│   ├── test_game_config.py
│   ├── test_game_models.py
│   ├── test_game_models_extended.py
│   ├── test_game_utils.py
│   └── test_settings.py
└── utils/                 # Тесты для utils модулей
```

## Установка зависимостей

Проект использует pip для управления зависимостями. Для установки запустите:

```bash
install_dependencies.bat
```

Или вручную:

```bash
pip install pytest pytest-cov
```

## Запуск тестов

### Вариант 1: С абсолютным путём

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests
```

### Вариант 2: Перейдя в директорию проекта

```cmd
cd C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid
.venv\Scripts\python.exe -m pytest tests
```

### Вариант 3: С активацией venv

```cmd
cd C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid
.venv\Scripts\activate.bat
python -m pytest tests
```

### Запуск всех тестов

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests
```

### Запуск тестов для конкретного модуля

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests\ai\
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests\game\
```

### Запуск конкретного тестового файла

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests\ai\test_game_state.py
```

### Запуск с подробным выводом

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests -v
```

### Запуск с покрытием кода

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests --cov=ai --cov=game --cov-report=html
```

Это создаст HTML отчет в `htmlcov/index.html`.

### Запуск только быстрых тестов

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests -m "not slow"
```

## Структура тестов

### Фикстуры (conftest.py)

Общие фикстуры доступны для всех тестов:
- `mock_pygame` - мокирование pygame
- `mock_game_state` - создание мокового GameState
- `mock_ball` - создание мокового мяча
- `mock_paddle` - создание моковой платформы
- `mock_bricks` - создание списка кирпичей
- `screen_dimensions` - размеры экрана

### Пример использования фикстур

```python
def test_something(mock_game_state, screen_dimensions):
    state = mock_game_state
    width = screen_dimensions['width']
    # ... ваш тест
```

## Написание новых тестов

### Шаблон тестового файла

```python
"""
Тесты для модуля example.py
"""

import pytest
from module import ClassName


class TestClassName:
    """Тесты для класса ClassName."""
    
    def test_method_name(self):
        """Тест метода method_name."""
        obj = ClassName()
        result = obj.method_name()
        assert result == expected_value
```

### Рекомендации

1. **Именование**: Тестовые файлы должны начинаться с `test_`
2. **Классы**: Группируйте связанные тесты в классы
3. **Документация**: Добавляйте docstrings для классов и методов
4. **Изоляция**: Каждый тест должен быть независимым
5. **Моки**: Используйте моки для внешних зависимостей (pygame, файловая система)

## Покрытие кода

Цель - достичь покрытия кода не менее 80% для основных модулей.

Проверить текущее покрытие:

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests --cov=ai --cov=game --cov-report=term-missing
```

## Отладка тестов

### Запуск с выводом print

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests -s
```

### Запуск конкретного теста

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests\ai\test_game_state.py::TestGameState::test_game_state_creation -v
```

### Использование отладчика

```bash
.venv\Scripts\python.exe -m pytest C:\Users\adm\PycharmProjects\new2\AI_plays_Arkanoid\tests --pdb
```

Это запустит отладчик при падении теста.

## CI/CD

Тесты автоматически запускаются в CI/CD пайплайне. Убедитесь, что все тесты проходят перед созданием PR.

## Известные проблемы

- Некоторые тесты могут требовать инициализации pygame (используйте фикстуру `mock_pygame`)
- Тесты, работающие с файловой системой, должны использовать временные директории

## Дополнительные ресурсы

- [Документация pytest](https://docs.pytest.org/)
- [Документация по фикстурам](https://docs.pytest.org/en/stable/fixture.html)
- [Моки в Python](https://docs.python.org/3/library/unittest.mock.html)

