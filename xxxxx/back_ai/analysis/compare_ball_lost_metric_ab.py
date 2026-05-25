"""
A/B-анализатор для двух метрик:
1) BALL LOST метрика:
   distance_to_optimal <= 5px AND abs(offset) > 60px
2) LOOP (качели) метрика:
   в окне N кадров частая смена направления -1/+1 при малом position_span

Скрипт ищет в текстовых логах строки формата:
[BALL LOST] ... offset=68px, расст. до цели=0px

и считает:
- total_ball_lost
- metric_hits (по условию выше)
- hit_rate
- loop_windows (окна "качелей")
- loop_window_rate

Поддерживает вход как файлом, так и директорией (рекурсивный обход).
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from typing import Iterable, List, Tuple

BALL_LOST_PATTERN = re.compile(
    r"\[BALL LOST\].*?offset=([+-]?\d+)px.*?расст\.\s*до\s*цели=([+-]?\d+)px",
    re.IGNORECASE,
)
MOVEMENT_PATTERN = re.compile(r"Движение:\s*([+-]?\d+)")
CURRENT_X_PATTERN = re.compile(r"current_x=([+-]?\d+(?:\.\d+)?)")
MOVE_RETURN_PATTERN = re.compile(r"paddle_movement_strategy\s+вернул:\s*([+-]?\d+)")

LOOP_WINDOW_SIZE = 10
LOOP_MIN_DIRECTION_CHANGES = 7
LOOP_POSITION_SPAN_THRESHOLD = 140.0


@dataclass
class VariantStats:
    name: str
    source_path: str
    files_scanned: int
    total_ball_lost: int
    metric_hits: int
    examples: List[str]
    movement_samples: int
    loop_windows: int
    loop_examples: List[str]

    @property
    def hit_rate(self) -> float:
        if self.total_ball_lost == 0:
            return 0.0
        return (self.metric_hits / self.total_ball_lost) * 100.0

    @property
    def loop_window_rate(self) -> float:
        if self.movement_samples < LOOP_WINDOW_SIZE:
            return 0.0
        total_windows = self.movement_samples - LOOP_WINDOW_SIZE + 1
        return (self.loop_windows / total_windows) * 100.0


def _iter_text_files(path: str) -> Iterable[str]:
    """Возвращает список текстовых файлов для анализа (файл или рекурсивно папка)."""
    if os.path.isfile(path):
        yield path
        return

    for root, _, files in os.walk(path):
        for file_name in files:
            # Для мини-анализатора достаточно самых частых форматов.
            if file_name.lower().endswith((".log", ".txt", ".json")):
                yield os.path.join(root, file_name)


def _parse_line(line: str) -> Tuple[int, int] | None:
    """Парсит offset и distance_to_optimal из строки BALL LOST."""
    match = BALL_LOST_PATTERN.search(line)
    if not match:
        return None
    offset = int(match.group(1))
    distance_to_optimal = int(match.group(2))
    return offset, distance_to_optimal


def _parse_movement_sample_same_line(line: str) -> Tuple[int, float] | None:
    """
    Парсит sample движения платформы из строки логов.
    Требуются оба значения:
    - movement: -1/0/+1
    - current_x: текущая позиция платформы
    """
    m_move = MOVEMENT_PATTERN.search(line)
    m_x = CURRENT_X_PATTERN.search(line)
    if not m_move or not m_x:
        return None
    movement = int(m_move.group(1))
    current_x = float(m_x.group(1))
    return movement, current_x


def analyze_variant(name: str, source_path: str, max_examples: int = 8) -> VariantStats:
    files_scanned = 0
    total_ball_lost = 0
    metric_hits = 0
    examples: List[str] = []
    movement_trace: List[Tuple[int, float, str]] = []

    for file_path in _iter_text_files(source_path):
        files_scanned += 1
        try:
            last_current_x: float | None = None
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                for raw_line in f:
                    parsed = _parse_line(raw_line)
                    if parsed is None:
                        # 1) Извлекаем current_x из строк вызова движения.
                        # Пример: "... move_paddle_towards вызван: current_x=717, paddle_speed=60"
                        m_x = CURRENT_X_PATTERN.search(raw_line)
                        if m_x is not None:
                            last_current_x = float(m_x.group(1))

                        # 2) Формат "Движение: ... current_x=..." в одной строке
                        movement_sample = _parse_movement_sample_same_line(raw_line)
                        if movement_sample is not None:
                            movement_trace.append(
                                (
                                    movement_sample[0],
                                    movement_sample[1],
                                    raw_line.strip(),
                                )
                            )
                            continue

                        # 3) Формат из ai_player логов:
                        # "... paddle_movement_strategy вернул: -1/0/1"
                        m_ret = MOVE_RETURN_PATTERN.search(raw_line)
                        if m_ret is not None and last_current_x is not None:
                            movement_trace.append(
                                (int(m_ret.group(1)), last_current_x, raw_line.strip())
                            )
                        continue

                    total_ball_lost += 1
                    offset, distance_to_optimal = parsed
                    if distance_to_optimal <= 5 and abs(offset) > 60:
                        metric_hits += 1
                        if len(examples) < max_examples:
                            examples.append(raw_line.strip())
        except OSError:
            # Пропускаем битые/недоступные файлы, чтобы скрипт не падал в batch-анализе.
            continue

    loop_windows = 0
    loop_examples: List[str] = []
    if len(movement_trace) >= LOOP_WINDOW_SIZE:
        for i in range(len(movement_trace) - LOOP_WINDOW_SIZE + 1):
            window = movement_trace[i : i + LOOP_WINDOW_SIZE]
            movements = [w[0] for w in window]
            positions = [w[1] for w in window]

            direction_changes = 0
            for j in range(1, len(movements)):
                prev = movements[j - 1]
                cur = movements[j]
                if prev != 0 and cur != 0 and prev != cur:
                    direction_changes += 1

            position_span = max(positions) - min(positions)
            if (
                direction_changes >= LOOP_MIN_DIRECTION_CHANGES
                and position_span <= LOOP_POSITION_SPAN_THRESHOLD
            ):
                loop_windows += 1
                if len(loop_examples) < max_examples:
                    loop_examples.append(
                        f"window_start={i}, changes={direction_changes}, "
                        f"span={position_span:.1f}px, line='{window[0][2]}'"
                    )

    return VariantStats(
        name=name,
        source_path=source_path,
        files_scanned=files_scanned,
        total_ball_lost=total_ball_lost,
        metric_hits=metric_hits,
        examples=examples,
        movement_samples=len(movement_trace),
        loop_windows=loop_windows,
        loop_examples=loop_examples,
    )


def _print_variant(stats: VariantStats) -> None:
    print(f"\n=== Variant {stats.name} ===")
    print(f"source: {stats.source_path}")
    print(f"files_scanned: {stats.files_scanned}")
    print(f"total_ball_lost: {stats.total_ball_lost}")
    print(f"metric_hits: {stats.metric_hits}")
    print(f"hit_rate: {stats.hit_rate:.2f}%")
    print(f"movement_samples: {stats.movement_samples}")
    print(f"loop_windows: {stats.loop_windows}")
    print(f"loop_window_rate: {stats.loop_window_rate:.2f}%")
    if stats.examples:
        print("ball_lost_examples:")
        for ex in stats.examples:
            print(f"  - {ex}")
    if stats.loop_examples:
        print("loop_examples:")
        for ex in stats.loop_examples:
            print(f"  - {ex}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Сравнение A/B метрики: " "distance_to_optimal <= 5px && abs(offset) > 60px"
        )
    )
    parser.add_argument(
        "--a", required=True, help="Путь к логам варианта A (файл или папка)"
    )
    parser.add_argument(
        "--b", required=True, help="Путь к логам варианта B (файл или папка)"
    )
    parser.add_argument(
        "--examples",
        type=int,
        default=8,
        help="Сколько примеров строк метрики печатать для каждого варианта",
    )
    args = parser.parse_args()

    stats_a = analyze_variant("A", args.a, max_examples=args.examples)
    stats_b = analyze_variant("B", args.b, max_examples=args.examples)

    print("BALL LOST A/B METRIC COMPARISON")
    print("metric condition: distance_to_optimal <= 5px AND abs(offset) > 60px")
    print(
        "loop condition: in 10-sample window direction_changes>=7 "
        "and position_span<=140px"
    )

    _print_variant(stats_a)
    _print_variant(stats_b)

    delta_hits = stats_b.metric_hits - stats_a.metric_hits
    delta_rate = stats_b.hit_rate - stats_a.hit_rate
    delta_loops = stats_b.loop_windows - stats_a.loop_windows
    delta_loop_rate = stats_b.loop_window_rate - stats_a.loop_window_rate
    print("\n=== Delta (B - A) ===")
    print(f"metric_hits_delta: {delta_hits:+d}")
    print(f"hit_rate_delta: {delta_rate:+.2f} pp")
    print(f"loop_windows_delta: {delta_loops:+d}")
    print(f"loop_window_rate_delta: {delta_loop_rate:+.2f} pp")


if __name__ == "__main__":
    main()
