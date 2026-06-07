#!/usr/bin/env python3
"""
Скрипт для подсчёта количества строк кода в Python-файлах проекта.
Включает каталоги: ai, game, tests, utils
"""

import os
import sys


def count_lines_in_file(file_path: str) -> int:
    """
    Подсчитывает количество строк в файле, игнорируя пустые строки и комментарии.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            count = 0
            for line in lines:
                stripped_line = line.strip()
                if stripped_line and not stripped_line.startswith("#"):
                    count += 1
            return count
    except Exception as e:
        print(f"Ошибка при чтении файла {file_path}: {e}")
        return 0


def main():
    # Проверяем, что запускаем из корневого каталога проекта
    if not os.path.exists("ai") and not os.path.exists("game"):
        print(
            "Ошибка: Скрипт должен быть запущен из корневого каталога проекта"
        )
        sys.exit(1)

    # Исключаемые каталоги (виртуальное окружение, сборки, кэш)
    exclude_dirs = {
        ".venv",
        ".pytest_cache",
        "__pycache__",
        "build",
        "dist",
        ".git",
        ".idea",
    }

    directories = ["ai", "game", "tests", "utils"]
    total_lines = 0
    dir_stats = {}

    for dir_name in directories:
        if os.path.exists(dir_name):
            print(f"Анализ каталога: {dir_name}")
            dir_stats[dir_name] = {"files": [], "total_lines": 0}
            for root, dirs, files in os.walk(dir_name):
                # Исключаем ненужные каталоги
                dirs[:] = [d for d in dirs if d not in exclude_dirs]
                for file in files:
                    if file.endswith(".py"):
                        file_path = os.path.join(root, file)
                        lines = count_lines_in_file(file_path)
                        dir_stats[dir_name]["files"].append(file_path)
                        dir_stats[dir_name]["total_lines"] += lines
                        total_lines += lines

    # Генерируем таблицу
    print("\n" + "-" * 80)
    print(
        f"{'Каталог':<10} | {'Количество файлов':<20} | {'Общее количество строк':<20}"
    )
    print("-" * 80)
    for dir_name in directories:
        if dir_name in dir_stats:
            print(
                f"{dir_name:<10} | {len(dir_stats[dir_name]['files']):<20} | {dir_stats[dir_name]['total_lines']:<20}"
            )

    print("-" * 80)
    print(
        f"{'Итого':<10} | {sum(len(stats['files']) for stats in dir_stats.values()):<20} | {total_lines:<20}"
    )

    # Сохраняем результат в файл
    with open("loc_stats.txt", "w", encoding="utf-8") as f:
        f.write("Статистика строк кода в Python-файлах проекта\n")
        f.write("=" * 80 + "\n")
        f.write(
            f"{'Каталог':<10} | {'Количество файлов':<20} | {'Общее количество строк':<20}\n"
        )
        f.write("-" * 80 + "\n")
        for dir_name in directories:
            if dir_name in dir_stats:
                f.write(
                    f"{dir_name:<10} | {len(dir_stats[dir_name]['files']):<20} | {dir_stats[dir_name]['total_lines']:<20}\n"
                )
        f.write("-" * 80 + "\n")
        f.write(
            f"{'Итого':<10} | {sum(len(stats['files']) for stats in dir_stats.values()):<20} | {total_lines:<20}\n"
        )

    print("\nРезультат сохранён в файл: loc_stats.txt")


if __name__ == "__main__":
    main()
