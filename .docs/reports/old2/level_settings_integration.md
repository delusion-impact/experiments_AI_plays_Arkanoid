# План интеграции LevelSettingsManager

## Статус
- **Документ**: План интеграции
- **Модуль**: `game/config/level_settings.py`
- **Создан**: `fbe1474` — refactor(game): split game/settings.py into game/config/
- **Выполнен**: 2026-06-09
- **Причина ожидания**: Модуль был написан в рамках рефакторинга, но интеграция в игровой цикл не была завершена

## Цель
Заменить текущий подход (хардкодные константы + ad-hoc `SettingsManager`) на централизованный `LevelSettingsManager` с валидацией, версионированием и JSON-персистентностью.

---

## ✅ Шаг 1: Добавить LevelSettingsManager в настройки игры

**Файлы:** `game/config/game_settings.py`, `game/config/__init__.py`, `game/config/settings_manager_base.py`

**Что сделано:**
- ✅ `LevelSettingsManager()` создаётся в `SettingsManagerBase.__init__()` как `self.level_settings`
- ✅ Экспортирован через `game/config/__init__.py` и `game/config/game_settings.py`

---

## ✅ Шаг 2: Заменить `_load_settings_max_blocks()` в level_generator.py

**Файл:** `game/level_generator.py`

**Что сделано:**
- ✅ `_load_settings_max_blocks()` удалена
- ✅ `generate_new_level()` принимает параметр `level_settings: Any = None`
- ✅ При наличии `level_settings` использует `get_brick_count()` и `get_min_distance_to_paddle()`
- ✅ Хардкод `min_distance_to_paddle=325` заменён на значение из менеджера

---

## ✅ Шаг 3: Передать LevelSettingsManager в точки генерации уровня

**Файлы:**
- ✅ `game/physics/game_state_restart_helpers.py:create_new_game_objects()` — использует `settings_manager.level_settings`
- ✅ `game/game_loop_physics_restart_training.py` — использует `settings_manager.level_settings`

---

## ✅ Шаг 4: Интегрировать difficulty и seed в генерацию уровней

**Файл:** `game/level_generator.py`

**Что сделано:**
- ✅ `LevelGenerator.__init__()` принимает `difficulty: int = 1`
- ✅ `_select_weighted_pattern()` выбирает паттерн по весам в зависимости от сложности
- ✅ `generate_new_level()` передаёт seed и difficulty из `LevelSettingsManager`
- ✅ `brick_count` привязан к сложности: `min_bricks + difficulty * 4`

---

## ✅ Шаг 5: Добавить тесты для LevelSettingsManager

**Новый файл:** `tests/game/config/test_level_settings.py` (25 тестов)

**Проверено:**
- ✅ `LevelSettingsConstants.validate_difficulty()` — граничные значения
- ✅ `LevelSettingsValidator.validate_difficulty()` — некорректные типы, выход за диапазон
- ✅ `LevelSettingsValidator.validate_brick_count()` — то же самое
- ✅ `LevelSettingsValidator.validate_level_settings()` — полная валидация словаря
- ✅ `LevelSettingsManager` с mock-файловой системой
- ✅ `get_*()` — чтение настроек
- ✅ `load_settings()` — загрузка из JSON
- ✅ `save_settings()` — атомарное сохранение через `.tmp`
- ✅ `get_levels_directory()` и `get_level_file_path()`

---

## Затрагиваемые модули (полный список)

| Модуль | Роль | Изменения | Статус |
|--------|------|-----------|--------|
| `game/config/level_settings.py` | **Интегрируемый модуль** | Добавить экспорт, проверить API | ✅ |
| `game/config/__init__.py` | Экспорт | Добавить `LevelSettingsManager` в `__all__` | ✅ |
| `game/config/game_settings.py` | Настройки игры | Добавить импорт и экспорт `LevelSettingsManager` | ✅ |
| `game/config/settings_manager_base.py` | Инициализация | Создавать `LevelSettingsManager` как `self.level_settings` | ✅ |
| `game/level_generator.py` | Генерация уровней | Использовать `LevelSettingsManager` для параметров | ✅ |
| `game/physics/game_state_restart_helpers.py` | Перезапуск игры | Передавать настройки в `generate_new_level()` | ✅ |
| `game/game_loop_physics_restart_training.py` | Рестарт тренировки | То же | ✅ |
| `tests/game/config/test_level_settings.py` | **Новый файл** | 25 тестов для менеджера | ✅ |

## Примечание
LevelSettingsManager интегрирован в игровой цикл. Все 509 тестов проходят.
