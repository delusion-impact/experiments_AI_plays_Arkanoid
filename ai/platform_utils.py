"""
Утилиты для определения платформы и окружения выполнения.

Содержит функции для проверки, запущено ли приложение как скомпилированный
исполняемый файл или как скрипт Python.
"""

import os
import shutil
import sys


def is_frozen() -> bool:
    """
    Проверяет, является ли приложение скомпилированным исполняемым файлом.

    Поддерживает следующие компиляторы:
    - PyInstaller: устанавливает sys.frozen = True
    - cx_Freeze: устанавливает sys.frozen = True
    - py2exe: устанавливает sys.frozen = True и sys._MEIPASS
    - py2app (macOS): устанавливает sys.frozen = True

    Returns:
        True, если приложение скомпилировано, False если запущено как скрипт Python
    """
    # PyInstaller, cx_Freeze, py2exe устанавливают sys.frozen
    if getattr(sys, "frozen", False):
        return True

    # PyInstaller также создает sys._MEIPASS
    if hasattr(sys, "_MEIPASS"):
        return True

    # py2exe может создавать sys.frozendllhandle
    if hasattr(sys, "frozendllhandle"):
        return True

    return False


_SENTINEL_FILE = ".extracted"
_KNOWN_DATA_FILES = [
    "models/ai_model.json",
    "analysis/all_game_results.json",
]


def _extract_bundled_ai_files(ai_dir: str) -> None:
    """
    Копирует встроенные AI-файлы из sys._MEIPASS в целевую директорию.
    Копирует только известные data-файлы (не .py), которых ещё нет в target.
    Выполняется однократно — при повторных вызовах пропускает копирование.
    """
    sentinel = os.path.join(ai_dir, _SENTINEL_FILE)
    if os.path.isfile(sentinel):
        return

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass is None:
        return
    src = os.path.join(meipass, "ai")
    if not os.path.isdir(src):
        return

    for rel_path in _KNOWN_DATA_FILES:
        src_file = os.path.join(src, rel_path)
        if not os.path.isfile(src_file):
            continue
        dst_file = os.path.join(ai_dir, rel_path)
        if os.path.isfile(dst_file):
            continue
        os.makedirs(os.path.dirname(dst_file), exist_ok=True)
        try:
            shutil.copy2(src_file, dst_file)
        except (OSError, PermissionError):
            pass

    try:
        with open(sentinel, "w") as f:
            f.write("1")
    except (OSError, PermissionError):
        pass


def get_ai_directory() -> str:
    """
    Определяет каталог для AI файлов (логи и модели).
    Для разработки: ai в корне проекта
    Для exe: каталог установки Windows или директория exe файла
    """
    # Для разработки (запуск из IDE) всегда используем ai в корне проекта
    if not is_frozen():
        current_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    # Для exe файлов пытаемся использовать LOCALAPPDATA
    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            # Создаем директории если их нет
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            _extract_bundled_ai_files(ai_dir)
            return ai_dir
    except (OSError, TypeError, ValueError):
        pass

    # Fallback для exe: директория exe файла
    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    _extract_bundled_ai_files(ai_dir)
    return ai_dir
