# Инструкция по сборке EXE файла для игры Arkanoid

## Требования

1. **Python 3.15+** (уже установлен)
2. **PyInstaller** (будет установлен автоматически, если отсутствует)
3. Все зависимости проекта

## Быстрая сборка

Просто запустите скрипт:

```bash
utils\build_exe.bat
```

Скрипт автоматически:
1. Проверит наличие PyInstaller
2. Установит PyInstaller при необходимости
3. Очистит предыдущие сборки
4. **Создаст spec-файл** (если отсутствует)
5. Соберёт exe файл
6. Покажет результат

## Ручная сборка

Если хотите собрать вручную:

```bash
# 1. Установите PyInstaller (если ещё не установлен)
python -m pip install pyinstaller

# 2. Создайте spec-файл (выполняется один раз)
python -m PyInstaller --name Arkanoid --onefile --windowed --add-data ".resources;.resources" --hidden-import pygame --hidden-import numpy --hidden-import sklearn --hidden-import PIL --hidden-import pyglet game\PyGameBall.py

# 3. Для повторной сборки используйте spec
python -m PyInstaller Arkanoid.spec --clean --noconfirm
```

## Результат

После успешной сборки exe файл будет находиться в:
```
dist\Arkanoid.exe
```

## Размер файла

Размер exe файла: примерно 50-150 МБ (зависит от зависимостей).

## Структура ресурсов

Убедитесь, что в папке `.resources/` находятся:
- `FVCK_AI.mp3` — фоновая музыка
- `settings.json` — настройки игры
- `images/` — папка с изображениями

Ресурсы добавляются в сборку через флаг `--add-data ".resources;.resources"`.

## Возможные проблемы и решения

### Проблема: "ModuleNotFoundError"

**Решение**: Добавьте недостающий модуль через `--hidden-import` при создании spec:
```bash
--hidden-import ai.trajectory.trajectory_prediction
--hidden-import ai.learning.learning_core
```

### Проблема: Ресурсы не загружаются

**Решение**: Убедитесь, что ресурсы находятся в папке `.resources/` и правильно добавлены в `--add-data`.

### Проблема: Игра не запускается

**Решение**: Соберите с `--console` (временно), чтобы видеть ошибки:
```bash
python -m PyInstaller Arkanoid.spec --clean --noconfirm --console
```

### Проблема: Антивирус блокирует exe

**Решение**: Это нормально для PyInstaller exe файлов. Добавьте в исключения антивируса.

## Настройка spec файла

### Изменить название exe

Отредактируйте `Arkanoid.spec`:
```python
name='Arkanoid',  # Измените на желаемое имя
```

### Добавить иконку

1. Создайте файл иконки `icon.ico`
2. Поместите его в папку `.resources/`
3. При создании spec добавьте:
```bash
--icon ".resources\icon.ico"
```

## Распространение exe

Вы можете распространять только файл `dist\Arkanoid.exe` — все зависимости уже включены.

**Важно**: Файл будет работать только на Windows с той же разрядностью (32/64 бит), на которой он был собран.
