"""
Скрипт разбиения ai/strategy/paddle_movement.py на части по ~200 строк.
Создаёт paddle_movement_part1.py ... part9 в ai/strategy/.
Запуск: python utils/split_paddle_movement.py
"""

import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO_ROOT, "ai", "strategy", "paddle_movement.py")
LINES_PER_PART = 200


def main():
    with open(SRC, "r", encoding="utf-8") as f:
        lines = f.readlines()
    total = len(lines)
    part = 1
    start = 0
    while start < total:
        end = min(start + LINES_PER_PART, total)
        part_lines = lines[start:end]
        out_path = os.path.join(
            REPO_ROOT, "ai", "strategy", f"paddle_movement_part{part}.py"
        )
        with open(out_path, "w", encoding="utf-8") as f:
            f.writelines(part_lines)
        print(f"Written {out_path}: lines {start + 1}-{end} ({len(part_lines)} lines)")
        start = end
        part += 1
    print(f"Done. Total {part - 1} parts.")


if __name__ == "__main__":
    main()
