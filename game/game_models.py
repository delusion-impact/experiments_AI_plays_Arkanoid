"""
Модели данных для игры Арканоид.

Содержит классы Ball, Paddle и GameState, которые представляют
игровые объекты и состояние игры.
"""

import random
import math
from dataclasses import dataclass, field
from typing import List, Optional

import pygame  # pyright: ignore[reportMissingImports]

from .game_config import (
    BALL_SIZE,
    BALL_SPEED_DEFAULT,
    PADDLE_HEIGHT,
    PADDLE_SPEED,
    PADDLE_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from .settings import SettingsManager


@dataclass
class Paddle:
    """Модель платформы (ракетки) игрока."""

    rect: pygame.Rect = field(
        default_factory=lambda: pygame.Rect(
            (SCREEN_WIDTH - PADDLE_WIDTH) // 2,
            SCREEN_HEIGHT - 60,
            PADDLE_WIDTH,
            PADDLE_HEIGHT,
        )
    )

    def move(self, direction: int) -> None:
        """
        Перемещает платформу в указанном направлении.

        Args:
            direction: -1 (влево) или 1 (вправо)
        """
        self.rect.x += direction * PADDLE_SPEED
        paddle_half_width: int = PADDLE_WIDTH // 2
        min_center_x: int = paddle_half_width
        max_center_x: int = SCREEN_WIDTH - paddle_half_width
        self.rect.centerx = max(min_center_x, min(max_center_x, self.rect.centerx))


@dataclass
class Ball:
    """Модель мяча с интегрированным управлением скоростью."""

    rect: pygame.Rect = field(
        default_factory=lambda: pygame.Rect(
            (SCREEN_WIDTH - BALL_SIZE) // 2,
            SCREEN_HEIGHT // 2,
            BALL_SIZE,
            BALL_SIZE,
        )
    )
    vel_x: int = field(
        default_factory=lambda: random.choice([-BALL_SPEED_DEFAULT, BALL_SPEED_DEFAULT])
    )
    vel_y: int = field(default_factory=lambda: -BALL_SPEED_DEFAULT)
    current_speed: int = field(default_factory=lambda: BALL_SPEED_DEFAULT)
    _last_vel_x: int = field(default=0)
    _just_bounced: bool = field(default=False)
    _bounce_frame: int = field(default=0)
    _wall_bounce_count: int = field(default=0)

    # Отслеживание последних отскоков для диагностики (флаг Space)
    last_bounce_type: str = field(default="none")   # "wall", "ceiling", "paddle", "none"
    last_bounce_x: int = field(default=0)
    last_bounce_y: int = field(default=0)
    last_bounce_frame: int = field(default=-1)
    _debug_update_count: int = field(default=0)     # внутренний счётчик вызовов update()

    def update(self) -> None:
        """Обновляет позицию мяча и обрабатывает столкновения со стенами."""
        self._debug_update_count += 1
        ball_radius: int = BALL_SIZE // 2
        min_center_x: int = ball_radius
        max_center_x: int = SCREEN_WIDTH - ball_radius
        min_center_y: int = ball_radius

        new_center_x: int = self.rect.centerx + self.vel_x
        new_center_y: int = self.rect.centery + self.vel_y

        # Проверяем столкновение со стенами по горизонтали
        if new_center_x < min_center_x:
            new_center_x = min_center_x
            self.vel_x *= -1
            self.last_bounce_type = "wall"
            self.last_bounce_x = new_center_x
            self.last_bounce_y = self.rect.centery
        elif new_center_x > max_center_x:
            new_center_x = max_center_x
            self.vel_x *= -1
            self.last_bounce_type = "wall"
            self.last_bounce_x = new_center_x
            self.last_bounce_y = self.rect.centery

        self.rect.centerx = new_center_x

        # Проверяем столкновение с потолком
        if new_center_y < min_center_y:
            new_center_y = min_center_y
            self.vel_y *= -1
            self._wall_bounce_count = 0
            self.last_bounce_type = "ceiling"
            self.last_bounce_x = self.rect.centerx
            self.last_bounce_y = min_center_y
            self.last_bounce_frame = self._debug_update_count
            # При столкновении корректируем позицию до границы
            self.rect.centery = min_center_y
        else:
            # Обновляем позицию только когда нет столкновения
            self.rect.centery = new_center_y

        # Защита от зацикливания у стен
        if self.rect.left <= 0 or self.rect.right >= SCREEN_WIDTH:
            self._wall_bounce_count += 1

            if self._wall_bounce_count > 10:
                self.vel_y += random.choice([-1, 0, 1])
                self._wall_bounce_count = 0

    def bounce_vertical(self) -> None:
        """Отражает мяч по вертикали."""
        if self.vel_y == 0:
            self.vel_y = -self.current_speed
        else:
            self.vel_y *= -1

    def reset(self, paddle_rect: pygame.Rect) -> None:
        """Сбрасывает мяч на платформу с текущей скоростью."""
        from .game_config import RANDOM_BALL_START_DIRECTION

        ball_radius: int = BALL_SIZE // 2
        self.rect.centerx = paddle_rect.centerx
        self.rect.centery = paddle_rect.top - ball_radius - 5
        # ✅ Рандомизация направления мяча (если включена)
        if RANDOM_BALL_START_DIRECTION:
            # ✅ ИСПРАВЛЕНО: Используем секторы 30-60° влево или вправо, исключая почти вертикальные углы
            # Сектор 1: от -60° до -30° (влево)
            # Сектор 2: от +30° до +60° (вправо)
            # Исключен: от -30° до +30° (почти вертикально)

            # Выбираем случайно левый или правый сектор
            use_left_sector = random.choice([True, False])

            if use_left_sector:
                # Левый сектор: от -60° до -30°
                angle_degrees = random.uniform(-60, -30)
            else:
                # Правый сектор: от +30° до +60°
                angle_degrees = random.uniform(30, 60)

            angle_radians = math.radians(angle_degrees)
            speed = self.current_speed
            # Вычисляем компоненты скорости
            self.vel_x = round(speed * math.sin(angle_radians))
            self.vel_y = round(-speed * math.cos(angle_radians))
            # Убеждаемся, что vel_y всегда отрицательный (мяч движется вверх)
            if self.vel_y > 0:
                self.vel_y = -self.vel_y
            # Убеждаемся, что скорость не равна нулю
            if self.vel_x == 0 and self.vel_y == 0:
                self.vel_x = speed if random.choice([True, False]) else -speed
                self.vel_y = -speed
        else:
            self.vel_x = self.current_speed  # Направление вправо (по умолчанию)
            self.vel_y = -self.current_speed

    def set_speed(
        self,
        speed: int,
        settings_manager: Optional[SettingsManager] = None,
    ) -> None:
        """
        Устанавливает скорость мяча и пересчитывает компоненты скорости.

        ⛔ ВАЖНО: settings_manager НЕ используется для записи в файл настроек.
        Файл настроек — ТОЛЬКО для чтения при старте игры.
        Любая запись в файл настроек во время игры является критической ошибкой.
        """
        from .game_config import BALL_SPEED_MAX

        max_speed: int = BALL_SPEED_MAX
        if 1 <= speed <= max_speed:
            old_speed: int = self.current_speed
            self.current_speed = speed
            self.vel_x = (
                round(self.vel_x * speed / old_speed) if old_speed != 0 else speed
            )
            self.vel_y = (
                round(self.vel_y * speed / old_speed) if old_speed != 0 else -speed
            )

            # ⛔ НИКОГДА не перезаписываем файл настроек из этой функции!
            # settings_manager.set_ball_speed(speed) — УДАЛЕНО

    def increase_speed(
        self, settings_manager: Optional[SettingsManager] = None
    ) -> None:
        """Увеличивает скорость на 1."""
        from .game_config import BALL_SPEED_MAX

        max_speed: int = BALL_SPEED_MAX
        if self.current_speed < max_speed:
            self.set_speed(self.current_speed + 1, settings_manager)

    def decrease_speed(
        self, settings_manager: Optional[SettingsManager] = None
    ) -> None:
        """Уменьшает скорость на 1 (минимум 1)."""
        if self.current_speed > 1:
            self.set_speed(self.current_speed - 1, settings_manager)

    def get_speed(self) -> int:
        """Возвращает текущую скорость мяча."""
        return self.current_speed


@dataclass
class GameState:
    """Состояние игры, содержащее все игровые данные."""

    score: int = 0
    lives_left: int = 3
    game_started: bool = False
    game_over: bool = False
    bricks: List[pygame.Rect] = field(default_factory=list)
    game_start_time: float = 0.0

    def reset(self) -> None:
        """Сбрасывает состояние игры к начальным значениям."""
        self.score = 0
        self.lives_left = 3
        self.game_started = False
        self.game_over = False
        self.bricks = []
        self.game_start_time = 0.0
