# AI plays Arkanoid

Игра Арканоид с авторежимом на основе машинного обучения.

## 🚀 Быстрый старт

1. **Установка зависимостей:**
   ```bat
   install_dependencies.bat
   ```

2. **Запуск игры:**
   ```bat
   .venv\Scripts\activate.bat
   python game\PyGameBall.py
   ```

   Или без активации:
   ```bat
   .venv\Scripts\python.exe game\PyGameBall.py
   ```

## 📋 Требования

- Python 3.11+
- Зависимости: pygame, numpy, scikit-learn, pyglet, pillow

## 📁 Структура проекта

- `ai/` — AI-система (предсказание траекторий, обучение, стратегии)
- `game/` — игровая логика (физика, отрисовка, события)
- `resources/` — ресурсы (изображения, звуки, настройки)
- `docs/` — документация
- `tests/` — тесты

## 🧪 Тесты

```bat
.venv\Scripts\activate.bat
pytest tests/ -v --tb=short
```

## 📚 Документация

- [Структура проекта](docs/PROJECT_STRUCTURE.md)
- [Архитектура AI](docs/AI_ARCHITECTURE.md)
- [Многопоточность](docs/MULTITHREADING_GUIDE.md)
