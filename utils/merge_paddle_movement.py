"""
Скрипт слияния частей ai/strategy/paddle_movement_part*.py в один файл paddle_movement.py.
Запуск: python utils/merge_paddle_movement.py
Использование: после правок в part-файлах выполните merge, чтобы обновить paddle_movement.py.
"""

import os
import glob

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRATEGY_DIR = os.path.join(REPO_ROOT, "ai", "strategy")
OUTPUT_FILE = os.path.join(STRATEGY_DIR, "paddle_movement.py")


def main():
    pattern = os.path.join(STRATEGY_DIR, "paddle_movement_part*.py")
    part_files = glob.glob(pattern)
    if not part_files:
        print("Part files not found:", pattern)
        return

    parts = []
    for path in part_files:
        try:
            basename = os.path.basename(path)
            # paddle_movement_part1.py -> 1
            num = int(basename.replace("paddle_movement_part", "").replace(".py", ""))
            parts.append((num, path))
        except ValueError:
            continue
    parts.sort(key=lambda x: x[0])

    lines = []
    for _num, path in parts:
        with open(path, "r", encoding="utf-8") as f:
            lines.extend(f.readlines())

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"Merged {len(parts)} parts into {OUTPUT_FILE} ({len(lines)} lines).")


if __name__ == "__main__":
    main()
