# План интеграции LevelSettingsManager

## Статус
- **Документ**: План интеграции
- **Модуль**: `game/config/level_settings.py`
- **Создан**: `fbe1474` — refactor(game): split game/settings.py into game/config/
- **Причина ожидания**: Модуль был написан в рамках рефакторинга, но интеграция в игровой цикл не была завершена

## Цель
Заменить текущий подход (хардкодные константы + ad-hoc `SettingsManager`) на централизованный `LevelSettingsManager` с валидацией, версионированием и JSON-персистентностью.

---

## Шаг 1: Добавить LevelSettingsManager в настройки игры

**Файлы:** `game/config/game_settings.py`, `game/config/__init__.py`

**Что сделать:**
- В `SettingsManager.__init__()` (или `initialize_managers()` в `game_loop_initialization.py`) добавить создание экземпляра `LevelSettingsManager`
- Экспортировать его через `game/config/__init__.py`

**Затрагиваемые функции:**
- `game/game_loop_initialization.py:initialize_managers()` — центральная фабрика менеджеров

---

## Шаг 2: Заменить `_load_settings_max_blocks()` в level_generator.py

**Файл:** `game/level_generator.py`

**Текущий код (строки 330-339):**
```python
def _load_settings_max_blocks() -> int:
    try:
        from .config.game_settings import SettingsManager
        manager = SettingsManager(lazy_load=True)
        return manager.get_max_blocks()
    except Exception:
        return MAX_BRICKS_PER_LEVEL
```

**Проблемы:**
- Создаёт новый `SettingsManager` при каждом вызове (no caching)
- Использует только `max_blocks` — остальные настройки уровня игнорируются

**Что сделать:**
- Заменить на вызов `LevelSettingsManager.get_brick_count()`
- Передавать `LevelSettingsManager` (или его настройки) как параметр в `generate_new_level()`
- Убрать хардкодный `min_distance_to_paddle=325` (строка 51), читать из менеджера

**Затрагиваемые функции:**
- `_load_settings_max_blocks()` — удалить или перенаправить в `LevelSettingsManager`
- `generate_new_level(target_brick_count, min_distance_to_paddle)` — добавить параметр `level_settings: Optional[LevelSettingsManager] = None`
- `_calculate_brick_offset_top(min_distance_to_paddle)` — уже принимает параметр

---

## Шаг 3: Передать LevelSettingsManager в точки генерации уровня

**Файлы:**
- `game/physics/game_state_restart_helpers.py:create_new_game_objects()` — строка 55-57
- `game/game_loop_physics_restart_training.py` — строка 241-248
- `game/PyGameBall.py:_handle_level_generation()` — строка 263-271

**Что сделать:**
- Передавать `LevelSettingsManager` (через `settings_manager`) в `create_new_game_objects()` и `_handle_level_generation()`
- Эти функции уже получают `settings_manager` или `ai_player` — можно добавить ещё один параметр или расширить существующий

**Вариант реализации:**
```python
# В create_new_game_objects:
level_settings = settings_manager.level_settings if hasattr(settings_manager, 'level_settings') else None
if is_victory and ENABLE_LEVEL_GENERATION and generate_new_level is not None:
    if level_settings:
        new_bricks = generate_new_level(
            target_brick_count=level_settings.get_brick_count(),
            min_distance_to_paddle=level_settings.get_min_distance_to_paddle(),
        )
    else:
        new_bricks = generate_new_level()
```

---

## Шаг 4: Интегрировать difficulty и seed в генерацию уровней

**Файл:** `game/level_generator.py`

**Текущее поведение:**
- Паттерн выбирается случайно (строка 78): `_rng.randint(0, 4)`
- Seed — `time.time()` (строка 45)
- Никакого влияния сложности на генерацию

**Что сделать:**
- Использовать `LevelSettingsManager.get_level_seed()` для воспроизводимости уровней
- Использовать `LevelSettingsManager.get_difficulty()` для взвешивания выбора паттерна:
  - Низкая сложность (1-3): больше grid/rows-паттернов (простые)
  - Средняя сложность (4-7): смешанные паттерны
  - Высокая сложность (8-10): больше diagonal/scattered (сложные)
- Привязать `brick_count` к сложности: `brick_count = min_bricks + difficulty * scale`

**Затрагиваемые функции:**
- `generate_new_level()` — добавить логику взвешивания паттернов
- `LevelGenerator.__init__()` — добавить параметр `difficulty: int = 1`

---

## Шаг 5: Добавить тесты для LevelSettingsManager

**Новый файл:** `tests/game/config/test_level_settings.py`

**Что тестировать:**
- `LevelSettingsConstants.validate_difficulty()` — граничные значения
- `LevelSettingsValidator.validate_difficulty()` — некорректные типы, выход за диапазон
- `LevelSettingsValidator.validate_brick_count()` — то же самое
- `LevelSettingsValidator.validate_level_settings()` — полная валидация словаря
- `LevelSettingsManager` с mock-файловой системой (`LevelFileSystemInterface`)
- `LevelSettingsManager.get_*()` / `set_*()` — чтение и запись настроек
- `LevelSettingsManager.load_settings()` — загрузка из JSON
- `LevelSettingsManager.save_settings()` — атомарное сохранение через `.tmp`
- `get_levels_directory()` и `get_level_file_path()` — пути при разных режимах (frozen/development)

---

## Затрагиваемые модули (полный список)

| Модуль | Роль | Изменения |
|--------|------|-----------|
| `game/config/level_settings.py` | **Интегрируемый модуль** | Добавить экспорт, проверить API |
| `game/config/__init__.py` | Экспорт | Добавить `LevelSettingsManager` в `__all__` |
| `game/config/game_settings.py` | Настройки игры | Добавить создание `LevelSettingsManager` |
| `game/game_loop_initialization.py` | Инициализация | Создавать `LevelSettingsManager` в `initialize_managers()` |
| `game/level_generator.py` | Генерация уровней | Использовать `LevelSettingsManager` для параметров |
| `game/physics/game_state_restart_helpers.py` | Перезапуск игры | Передавать настройки в `generate_new_level()` |
| `game/game_loop_physics_restart_training.py` | Рестарт тренировки | То же |
| `game/PyGameBall.py` | Main loop | То же |
| `game/game_config.py` | Константы | Могут быть заменены настройками из менеджера |
| `tests/game/config/test_level_settings.py` | **Новый файл** | Тесты для менеджера |

## Примечание
LevelSettingsManager НЕ является мёртвым кодом.
Это отложенная функциональность, ожидающая интеграции.
