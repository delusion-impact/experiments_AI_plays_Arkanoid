"""Модуль визуализации отладочной информации AIPlayer."""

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

from game.game_config import PADDLE_HEIGHT
from game.game_state_container import game_state as gs_container

from .ai_player_protocol import AIPlayerProtocol
from .trajectory.ball_simulation import BALL_RADIUS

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
TRAJECTORY_MAX_POINTS: int = 2000
TRAJECTORY_STEP: int = 3
TRAJECTORY_POINT_RADIUS: int = 2
INTERSECTION_POINT_RADIUS: int = 5

# Цветовые константы RGB
COLOR_RED: tuple = (255, 0, 0)
COLOR_GREEN: tuple = (0, 255, 0)
COLOR_YELLOW: tuple = (255, 255, 0)
COLOR_CYAN: tuple = (0, 200, 200)
COLOR_WARNING: tuple = (255, 100, 100)


class AIPlayerDebugVisualizationMixin(AIPlayerProtocol):
    """Миксин для визуализации отладочной информации AI."""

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
                game_session = self.performance_metrics.get(
                    "game_session_counter", 1
                )
                if game_session == 0:
                    game_session = 1
                learning_progress = self.performance_metrics.get(
                    "learning_progress", 0.0
                )
                accuracy = self.performance_metrics.get(
                    "average_accuracy", 0.0
                )
            else:
                print(
                    f"[DEBUG STATS] performance_metrics НЕ СЛОВАРЬ! Тип: {type(self.performance_metrics)}, Значение: {self.performance_metrics}"
                )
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
                    info_lines.append(
                        f"Reaction: {metrics.avg_reaction_time_ms:.3f}ms"
                    )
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
            ceiling_bounces = (
                self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
            )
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
                info_lines.append(
                    f"Best: {minutes}m {seconds:.1f}s (50 blocks)"
                )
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
        screen.blit(
            debug_surface, (DEBUG_BOX_POSITION_X, DEBUG_BOX_POSITION_Y)
        )

        y_offset = DEBUG_TEXT_START_Y
        for line in info_lines:
            if "[WARNING]" in line:
                text_surface = font.render(line, True, COLOR_WARNING)
            else:
                text_surface = font.render(line, True, COLOR_YELLOW)
            screen.blit(text_surface, (DEBUG_TEXT_OFFSET_X, y_offset))
            y_offset += DEBUG_LINE_HEIGHT

    def visualize_debug_info(self, screen: Any) -> None:
        """Отображает отладочную информацию AI системы на экране."""
        try:
            self._logger.debug(
                f"[DEBUG STATS] performance_metrics = {self.performance_metrics}"
            )

            accuracy, learning_progress, game_session = (
                self._collect_debug_metrics()
            )
            self._logger.debug(
                f"[DEBUG STATS] FINAL VALUES: accuracy={accuracy:.2%}, learning={learning_progress:.2%}, games={game_session}"
            )

            show_vec = gs_container.game.show_vectors
            info_lines = [
                f"Learning: {learning_progress:.2%}",
                f"Games: {game_session}",
                f"Vectors: {'ON' if show_vec else 'OFF'} [CTRL]",
            ]

            if (
                self.is_active
                and self.current_game_state
                and self.debug_mode
                and show_vec
            ):
                self._draw_predicted_trajectory(screen)

        except (AttributeError, TypeError) as e:
            self._logger.debug(
                f"Ошибка типов при визуализации: {e}", exc_info=True
            )
        except (ImportError, NameError) as e:
            self._logger.debug(
                f"Ошибка импорта при визуализации: {e}", exc_info=True
            )

    def _draw_predicted_trajectory(self, screen: Any) -> None:
        """Рисует предсказанную траекторию мяча для отладки."""
        try:
            if not self.current_game_state:
                self._logger.warning(
                    "[TRAJ] _draw_predicted_trajectory: current_game_state is None"
                )
                return
            if (
                not hasattr(self, "trajectory_predictor")
                or self.trajectory_predictor is None
            ):
                self._logger.warning(
                    "[TRAJ] _draw_predicted_trajectory: trajectory_predictor is None"
                )
                return

            gs = self.current_game_state
            bx, by = gs.ball_position.x, gs.ball_position.y
            bvx, bvy = gs.ball_velocity.x, gs.ball_velocity.y

            trajectory = self.trajectory_predictor.get_optimized_trajectory(
                gs, max_relevant_points=TRAJECTORY_MAX_POINTS
            )
            if not trajectory:
                self._logger.warning(
                    f"[TRAJ] get_optimized_trajectory empty | "
                    f"ball=({bx:.0f},{by:.0f}) vel=({bvx},{bvy}) "
                    f"paddle_cx={gs.paddle_position.x:.0f} bricks={len(gs.remaining_bricks)}"
                )
                return

            intersection = (
                self.trajectory_predictor.predict_paddle_intersection(
                    gs,
                    gs.paddle_position.y,
                )
            )

            paddle_top_y = (
                intersection.y
                if intersection is not None and hasattr(intersection, "y")
                else gs.paddle_position.y - PADDLE_HEIGHT // 2 - BALL_RADIUS
            )

            cross_idx = None
            for i, pt in enumerate(trajectory):
                if pt.y >= paddle_top_y:
                    cross_idx = i
                    break

            if intersection is not None:
                draw_end = (
                    cross_idx if cross_idx is not None else len(trajectory)
                )
                for i in range(0, draw_end, TRAJECTORY_STEP):
                    pt = trajectory[i]
                    if (
                        hasattr(pt, "x")
                        and hasattr(pt, "y")
                        and pygame is not None
                    ):
                        pygame.draw.circle(
                            screen,
                            COLOR_GREEN,
                            (int(pt.x), int(pt.y)),
                            TRAJECTORY_POINT_RADIUS,
                        )

            paddle_at_landing = False
            if intersection is not None and hasattr(intersection, "x"):
                px = gs.paddle_position.x
                pw = gs.paddle_width
                paddle_at_landing = abs(intersection.x - px) <= pw // 2

            if (
                intersection is not None
                and hasattr(intersection, "x")
                and hasattr(intersection, "y")
                and paddle_at_landing
            ):
                from ai.game_state import Point as GSPoint

                bounce_pt = GSPoint(intersection.x, paddle_top_y)
                # ✅ ИСПРАВЛЕНИЕ: используем РЕАЛЬНУЮ позицию платформы (gs.paddle_position.x),
                # а не предсказанную predict_paddle_center. Раньше бирюзовая линия
                # рисовала траекторию с позиции landing_x - offset, но AI двигает
                # платформу на позицию TrajectoryEvaluator — они разные.
                # Теперь пост-отскок считается от точки, где платформа реально стоит.
                post_traj = (
                    self.trajectory_predictor.predict_after_bounce_trajectory(
                        self.current_game_state,
                        bounce_pt,
                        intersection.x,
                        paddle_center_x=gs.paddle_position.x,
                    )
                )
                if post_traj:
                    apex = min(
                        range(len(post_traj)), key=lambda i: post_traj[i].y
                    )
                    post_traj = post_traj[: apex + 1]
                    for pt in post_traj[::TRAJECTORY_STEP]:
                        if (
                            hasattr(pt, "x")
                            and hasattr(pt, "y")
                            and pygame is not None
                        ):
                            pygame.draw.circle(
                                screen,
                                COLOR_CYAN,
                                (int(pt.x), int(pt.y)),
                                TRAJECTORY_POINT_RADIUS,
                            )

            has_int = intersection is not None
            int_x = intersection.x if has_int else -1
            self._logger.warning(
                f"[TRAJ] ball=({bx:.0f},{by:.0f}) vel=({bvx},{bvy}) "
                f"traj_len={len(trajectory)} cross={cross_idx} "
                f"int={has_int} int_x={int_x:.0f} "
                f"paddle_at={paddle_at_landing} | "
                f"green={has_int} "
                f"cyan={has_int and paddle_at_landing} "
                f"red={has_int}"
            )

            # Красная точка пересечения — всегда, когда есть валидное предсказание пересечения
            if (
                intersection is not None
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

            # Векторы прицеливания от точки падения до блоков
            # Показываем ТОЛЬКО когда мяч падает вниз (bvy > 0)
            if bvy > 0:
                try:
                    from ai.targeting.targeting_visualization import (
                        draw_targeting_vectors,
                    )
                    from ai.trajectory.trajectory_evaluation import (
                        TrajectoryEvaluator,
                    )

                    half = gs.paddle_width // 2
                    paddle_top_y = (
                        gs.paddle_position.y - PADDLE_HEIGHT // 2 - BALL_RADIUS
                    )
                    if intersection is not None and hasattr(intersection, "x"):
                        bricks_list = (
                            gs.remaining_bricks
                            if hasattr(gs, "remaining_bricks")
                            else []
                        )
                        target_brick = None
                        if hasattr(self, "targeting_system"):
                            target_brick = getattr(
                                self.targeting_system, "target_brick", None
                            )

                        evaluator = TrajectoryEvaluator(
                            screen_width=(
                                self.screen_width
                                if hasattr(self, "screen_width")
                                else 800
                            ),
                            paddle_half=half,
                        )
                        bounce_angle = evaluator._bounce_angle_for_position(
                            intersection.x,
                            gs.paddle_position.x,
                            gs.paddle_width,
                            gs.ball_speed,
                            bricks_count=len(bricks_list),
                            vel_x=gs.ball_velocity.x,
                        )
                        draw_targeting_vectors(
                            screen,
                            intersection.x,
                            paddle_top_y,
                            bricks_list,
                            target_brick,
                            bounce_angle,
                            gs.paddle_width,
                            gs.ball_speed,
                            len(bricks_list),
                        )
                except Exception:
                    pass

        except (AttributeError, TypeError) as e:
            self._logger.debug(f"Ошибка типов: {e}")
        except (ImportError, NameError) as e:
            self._logger.debug(f"Ошибка импорта: {e}")
        except Exception as e:
            if hasattr(self, "_logger"):
                self._logger.debug(f"Ошибка: {e}")
