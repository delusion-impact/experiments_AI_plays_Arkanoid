"""
Модуль для визуализации отладочной информации в AIPlayer.

Содержит методы для отображения отладочной информации и предсказанной траектории.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Callable, Dict, Optional

try:
    import pygame  # pyright: ignore[reportMissingImports]
except ImportError:
    pygame = None

if TYPE_CHECKING:
    from .game_state import GameState
    from .trajectory.trajectory_predictor import TrajectoryPredictor

from .ai_player_protocol import AIPlayerProtocol

# Константы визуализации отладочной панели
DEBUG_FONT_SIZE: int = 16
DEBUG_LINE_HEIGHT: int = 20
DEBUG_BOX_WIDTH: int = 250
DEBUG_BOX_PADDING: int = 10
DEBUG_BOX_ALPHA: int = 128
DEBUG_BOX_POSITION_X: int = 10
DEBUG_BOX_POSITION_Y: int = 10
DEBUG_TEXT_OFFSET_X: int = 15
DEBUG_TEXT_START_Y: int = 15

# Константы визуализации траектории
TRAJECTORY_MAX_POINTS: int = 500
TRAJECTORY_STEP: int = 3
TRAJECTORY_POINT_RADIUS: int = 2
INTERSECTION_POINT_RADIUS: int = 5

# Цветовые константы RGB
COLOR_RED: tuple = (255, 0, 0)
COLOR_GREEN: tuple = (0, 255, 0)
COLOR_YELLOW: tuple = (255, 255, 0)
COLOR_WARNING: tuple = (255, 100, 100)


class AIPlayerDebugVisualizationMixin(AIPlayerProtocol):
    """
    Миксин для методов визуализации отладочной информации.
    Добавляет методы для отображения отладочной информации на экране.
    """

    # Аннотации типов для статического анализатора
    performance_metrics: Dict[str, Any]
    session_metrics: Dict[str, Any]
    empty_bounce_tracker: Dict[str, Any]
    is_active: bool
    current_game_state: Optional["GameState"]
    is_ball_moving_towards_paddle: Callable[[], bool]
    debug_mode: bool
    _logger: logging.Logger
    trajectory_predictor: Optional["TrajectoryPredictor"]
    learning_system: Optional[Any]
    reaction_time_tracker: Optional[Any]

    def _collect_debug_metrics(self) -> Tuple[float, float, int]:
        """Собирает метрики производительности и обучения"""
        try:
            if isinstance(self.performance_metrics, dict):
                game_session = self.performance_metrics.get("game_session_counter", 1)
                if game_session == 0:
                    game_session = 1
                learning_progress = self.performance_metrics.get(
                    "learning_progress", 0.0
                )
                accuracy = self.performance_metrics.get("average_accuracy", 0.0)
            else:
                print(f"[DEBUG STATS] performance_metrics НЕ СЛОВАРЬ! Тип: {type(self.performance_metrics)}, Значение: {self.performance_metrics}")
                game_session = 1
                learning_progress = 0.01
                accuracy = 0.9472
        except Exception as e:
            print(f"[DEBUG STATS] ERROR getting stats: {e}")
            import traceback
            traceback.print_exc()
            game_session = 1
            learning_progress = 0.0
            accuracy = 0.0

        return accuracy, learning_progress, game_session

    def _add_reaction_metrics(self, info_lines: List[str]) -> None:
        """Добавляет метрики времени реакции в информационные строки"""
        if (
            hasattr(self, "reaction_time_tracker")
            and self.reaction_time_tracker is not None
        ):
            try:
                self.reaction_time_tracker.calculate_metrics()
                metrics = self.reaction_time_tracker.get_metrics()
                events_count = len(self.reaction_time_tracker._metrics.events)

                self._logger.debug(f"[HUD] events_count = {events_count}")
                self._logger.debug(
                    f"[HUD] metrics.total_events = {metrics.total_events}"
                )
                self._logger.debug(
                    f"[HUD] metrics.intercept_success_rate = {metrics.intercept_success_rate:.1%}"
                )

                if metrics.total_events > 0 or events_count > 0:
                    info_lines.append(f"Reaction: {metrics.avg_reaction_time_ms:.3f}ms")
                    info_lines.append(
                        f"Intercept: {metrics.intercept_success_rate:.1%}"
                    )
                    self._logger.debug(
                        f"[HUD] ✅ SHOWING Intercept: {metrics.intercept_success_rate:.1%}"
                    )
                else:
                    info_lines.append("Reaction: -- (waiting for data)")
                    info_lines.append("Intercept: 0.0%")
                    self._logger.debug(f"[HUD] ❌ Showing 0% - no events")
            except Exception as e:
                print(f"[REACTION ERROR] {e}")

    def _add_warning_metrics(self, info_lines: List[str]) -> None:
        """Добавляет предупреждающие метрики в информационные строки"""
        ceiling_bounces = 0
        if isinstance(self.empty_bounce_tracker, dict):
            ceiling_bounces = self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        if ceiling_bounces > 0:
            info_lines.append(f"[WARNING] Ceiling bounces: {ceiling_bounces}")

    def _add_best_time_metric(self, info_lines: List[str]) -> None:
        """Добавляет метрику лучшего времени прохождения уровня"""
        best_time = None
        if isinstance(self.performance_metrics, dict):
            best_time = self.performance_metrics.get("best_time_50_bricks")

        if best_time is not None and best_time > 0:
            if best_time >= 60:
                minutes = int(best_time // 60)
                seconds = best_time % 60
                info_lines.append(f"Best: {minutes}m {seconds:.1f}s (50 blocks)")
            else:
                info_lines.append(f"Best: {best_time:.1f}s (50 blocks)")
        else:
            info_lines.append(f"Best: -- (50 blocks)")

    def _render_debug_panel(self, screen: Any, info_lines: List[str]) -> None:
        """Отрисовывает панель отладочной информации на экране"""
        if pygame is None:
            return

        font = pygame.font.SysFont("arial", DEBUG_FONT_SIZE)
        box_height = len(info_lines) * DEBUG_LINE_HEIGHT + DEBUG_BOX_PADDING

        debug_surface = pygame.Surface((DEBUG_BOX_WIDTH, box_height))
        debug_surface.set_alpha(DEBUG_BOX_ALPHA)
        debug_surface.fill((0, 0, 0))
        screen.blit(debug_surface, (DEBUG_BOX_POSITION_X, DEBUG_BOX_POSITION_Y))

        y_offset = DEBUG_TEXT_START_Y
        for line in info_lines:
            if "[WARNING]" in line:
                text_surface = font.render(line, True, COLOR_WARNING)
            else:
                text_surface = font.render(line, True, COLOR_YELLOW)
            screen.blit(text_surface, (DEBUG_TEXT_OFFSET_X, y_offset))
            y_offset += DEBUG_LINE_HEIGHT

    def visualize_debug_info(self, screen: Any) -> None:
        """
        Отображает отладочную информацию AI системы на экране.

        Args:
            screen: Объект поверхности pygame для отрисовки.
        """
        try:
            self._logger.debug(
                f"[DEBUG STATS] performance_metrics = {self.performance_metrics}"
            )

            accuracy, learning_progress, game_session = self._collect_debug_metrics()
            self._logger.debug(
                f"[DEBUG STATS] FINAL VALUES: accuracy={accuracy:.2%}, learning={learning_progress:.2%}, games={game_session}"
            )

            info_lines = [
                f"Learning: {learning_progress:.2%}",
                f"Games: {game_session}",
            ]

            # ✅ Старый блок HUD полностью отключен по требованию задачи
            # Все метрики перенесены в верхнюю строку интерфейса
            # self._add_warning_metrics(info_lines)
            # self._add_best_time_metric(info_lines)
            # self._render_debug_panel(screen, info_lines)

            if (
                self.is_active
                and self.current_game_state
                and self.debug_mode
            ):
                self._draw_predicted_trajectory(screen)

        except (AttributeError, TypeError) as e:
            self._logger.debug(f"Ошибка типов при визуализации: {e}", exc_info=True)
        except (ImportError, NameError) as e:
            self._logger.debug(f"Ошибка импорта при визуализации: {e}", exc_info=True)

    def _draw_predicted_trajectory(self, screen: Any) -> None:
        """
        Рисует предсказанную траекторию мяча для отладки.

        Args:
            screen: Объект поверхности pygame для отрисовки.
        """
        try:
            if not self.current_game_state:
                self._logger.debug("[TRAJECTORY] 🚫 Отрисовка пропущена: нет текущего состояния игры")
                return

            # ✅ Защита: проверяем существует ли trajectory_predictor
            if (
                not hasattr(self, "trajectory_predictor")
                or self.trajectory_predictor is None
            ):
                self._logger.debug("[TRAJECTORY] 🚫 Отрисовка пропущена: trajectory_predictor отсутствует")
                return

            # Предсказываем траекторию (используем оптимизированную для визуализации)
            trajectory = self.trajectory_predictor.get_optimized_trajectory(
                self.current_game_state, max_relevant_points=TRAJECTORY_MAX_POINTS
            )

            if not trajectory:
                self._logger.debug("[TRAJECTORY] 🚫 Отрисовка пропущена: траектория пустая")
                return

            self._logger.debug("[TRAJECTORY] 🎨 Начало отрисовки траектории, всего точек: %d, будет отрисовано: %d",
                              len(trajectory), len(trajectory[::TRAJECTORY_STEP]))
            
            # Получаем точку пересечения с платформой (красная точка)
            intersection = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state,
                self.current_game_state.paddle_position.y,
            )

            # Уровень отсечки: точка пересечения с платформой (paddle_top - радиус мяча).
            # Используем intersection.y если доступен, иначе fallback.
            if intersection is not None and hasattr(intersection, "y"):
                paddle_top_draw = intersection.y
            else:
                paddle_top_draw = (self.current_game_state.paddle_position.y
                                   if self.current_game_state else 0) - 38

            # Рисуем ВСЮ траекторию от мяча (подход + отскок + полёт вверх/вниз),
            # НО не рисуем точки ниже уровня платформы (фантом).
            # V-образная форма в точке отскока — корректная физика.
            # Чтобы убрать "зеркальное отражение" (второй подход к платформе после
            # отскока от потолка), останавливаем отрисовку когда мяч снова опускается
            # до уровня платформы (y >= paddle_top_draw).
            drawn_points = 0
            post_bounce = False
            for point in trajectory[::TRAJECTORY_STEP]:
                if not (hasattr(point, "x") and hasattr(point, "y")):
                    continue
                # Пропускаем фантомные точки ниже платформы
                if point.y >= paddle_top_draw:
                    if not post_bounce:
                        continue  # Ещё не было отскока — просто пропускаем точку
                    else:
                        break  # Было отскок, идём обратно вниз — останавливаем отрисовку
                # Определяем момент отскока: y начинает уменьшаться после подхода
                if not post_bounce:
                    post_bounce = True  # Первая точка выше paddle_top = отскок
                color = COLOR_GREEN
                if pygame is not None:
                    pygame.draw.circle(
                        screen,
                        color,
                        (int(point.x), int(point.y)),
                        TRAJECTORY_POINT_RADIUS,
                    )
                    drawn_points += 1

            self._logger.debug("[TRAJECTORY] ✅ Отрисовка траектории завершена, отрисовано точек: %d", drawn_points)

            # Рисуем точку пересечения с платформой
            # Показываем ТОЛЬКО когда мяч падает вниз (vel_y > 0).
            # Когда мяч летит вверх — красная точка на уровне платформы
            # вводит в заблуждение (это проекция через весь цикл потолок→пол).
            ball_going_down = self.current_game_state.ball_velocity.y > 0
            if (
                ball_going_down
                and intersection
                and hasattr(intersection, "x")
                and hasattr(intersection, "y")
                and pygame is not None
            ):
                pygame.draw.circle(
                    screen,
                    COLOR_RED,
                    (int(intersection.x), int(intersection.y)),
                    INTERSECTION_POINT_RADIUS,
                )

        except (AttributeError, TypeError) as e:
            # Игнорируем ошибки типов при визуализации
            self._logger.debug(
                f"Ошибка типов при отрисовке траектории: {e}", exc_info=True
            )
        except (ImportError, NameError) as e:
            # Игнорируем ошибки импорта pygame
            self._logger.debug(
                f"Ошибка импорта при отрисовке траектории: {e}", exc_info=True
            )
        except Exception as e:
            # Игнорируем ошибки предсказания при отрисовке
            if hasattr(self, "_logger"):
                self._logger.debug(
                    f"Ошибка предсказания при отрисовке: {e}", exc_info=True
                )
