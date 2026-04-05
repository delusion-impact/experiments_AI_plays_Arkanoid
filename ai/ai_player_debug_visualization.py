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

    def visualize_debug_info(self, screen: Any) -> None:
        """
        Отображает отладочную информацию AI системы на экране.

        Args:
            screen: Объект поверхности pygame для отрисовки.
        """
        try:
            # Отладочная информация для диагностики статистики
            self._logger.debug(
                f"[DEBUG STATS] performance_metrics = {self.performance_metrics}"
            )

            # Информация о состоянии AI
            accuracy = 0.0
            learning_progress = 0.0
            game_session = 1

            try:
                # ✅ Защита: проверяем что performance_metrics действительно словарь
                if isinstance(self.performance_metrics, dict):
                    game_session = self.performance_metrics.get(
                        "game_session_counter", 1
                    )
                    if game_session == 0:
                        game_session = 1
                    learning_progress = self.performance_metrics.get(
                        "learning_progress", 0.0
                    )
                    accuracy = self.performance_metrics.get("average_accuracy", 0.0)
                    self._logger.debug(
                        f"[DEBUG STATS] game_session from performance_metrics: {game_session}"
                    )
                else:
                    self._logger.warning(
                        f"[DEBUG STATS] performance_metrics НЕ СЛОВАРЬ! Тип: {type(self.performance_metrics)}, Значение: {self.performance_metrics}"
                    )
                    game_session = 1
                    learning_progress = 0.01
                    accuracy = 0.9472
            except Exception as e:
                self._logger.error(
                    f"[DEBUG STATS] ERROR getting stats: {e}", exc_info=True
                )

            self._logger.debug(
                f"[DEBUG STATS] FINAL VALUES: accuracy={accuracy:.2%}, learning={learning_progress:.2%}, games={game_session}"
            )

            info_lines = [
                f"Learning: {learning_progress:.2%}",
                f"Games: {game_session}",
            ]

            # ✅ НОВОЕ: Добавляем информацию о времени реакции
            if (
                hasattr(self, "reaction_time_tracker")
                and self.reaction_time_tracker is not None
            ):
                try:
                    # Всегда вычисляем метрики, чтобы получить актуальные данные
                    self.reaction_time_tracker.calculate_metrics()
                    metrics = self.reaction_time_tracker.get_metrics()

                    # Также проверяем напрямую длину списка событий
                    events_count = len(self.reaction_time_tracker._metrics.events)

                    if metrics.total_events > 0 or events_count > 0:
                        info_lines.append(
                            f"Reaction: {metrics.avg_reaction_time_ms:.3f}ms"
                        )
                        info_lines.append(
                            f"Intercept: {metrics.intercept_success_rate:.1%}"
                        )
                    else:
                        info_lines.append("Reaction: -- (waiting for data)")
                except Exception as e:
                    print(f"[REACTION ERROR] {e}")

            # ✅ НОВОЕ: Добавляем информацию о зацикливании
            ceiling_bounces = 0
            if isinstance(self.empty_bounce_tracker, dict):
                ceiling_bounces = (
                    self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
                )

            if ceiling_bounces > 0:
                info_lines.append(f"[WARNING] Ceiling bounces: {ceiling_bounces}")

            # Добавляем лучшее время для матча с 50 блоками
            best_time = None
            if isinstance(self.performance_metrics, dict):
                best_time = self.performance_metrics.get("best_time_50_bricks")
            if best_time is not None and best_time > 0:
                # Форматируем время: если больше 60 секунд, показываем минуты и секунды
                if best_time >= 60:
                    minutes = int(best_time // 60)
                    seconds = best_time % 60
                    info_lines.append(f"Best: {minutes}m {seconds:.1f}s (50 blocks)")
                else:
                    info_lines.append(f"Best: {best_time:.1f}s (50 blocks)")
            else:
                info_lines.append(f"Best: -- (50 blocks)")

            # Отрисовка фона для текста
            if pygame is None:
                return
            font = pygame.font.SysFont("arial", 16)
            line_height = 20
            box_width = 250  # Увеличена для отображения Reaction времени
            box_height = len(info_lines) * line_height + 10

            # Полупрозрачный фон
            debug_surface = pygame.Surface((box_width, box_height))
            debug_surface.set_alpha(128)
            debug_surface.fill((0, 0, 0))
            screen.blit(debug_surface, (10, 10))

            # Текст
            y_offset = 15
            for line in info_lines:
                # Проверяем, есть ли предупреждение в строке
                if "[WARNING]" in line:
                    text_surface = font.render(
                        line, True, (255, 100, 100)
                    )  # Красный для предупреждений
                else:
                    text_surface = font.render(line, True, (255, 255, 0))
                screen.blit(text_surface, (15, y_offset))
                y_offset += line_height

            # Визуализация предсказанной траектории
            if (
                self.is_active
                and self.current_game_state
                and self.is_ball_moving_towards_paddle()
                and self.debug_mode
            ):
                self._draw_predicted_trajectory(screen)

        except (AttributeError, TypeError) as e:
            # Игнорируем ошибки типов при визуализации, чтобы не прерывать игру
            self._logger.debug(f"Ошибка типов при визуализации: {e}", exc_info=True)
        except (ImportError, NameError) as e:
            # Игнорируем ошибки импорта pygame при визуализации
            self._logger.debug(f"Ошибка импорта при визуализации: {e}", exc_info=True)

    def _draw_predicted_trajectory(self, screen: Any) -> None:
        """
        Рисует предсказанную траекторию мяча для отладки.

        Args:
            screen: Объект поверхности pygame для отрисовки.
        """
        try:
            if not self.current_game_state:
                return

            # ✅ Защита: проверяем существует ли trajectory_predictor
            if (
                not hasattr(self, "trajectory_predictor")
                or self.trajectory_predictor is None
            ):
                return

            # Предсказываем траекторию (используем оптимизированную для визуализации)
            trajectory = self.trajectory_predictor.get_optimized_trajectory(
                self.current_game_state, max_relevant_points=50
            )

            if not trajectory:
                return

            # Рисуем точки траектории
            for i, point in enumerate(
                trajectory[::3]
            ):  # Каждая 3-я точка для оптимизации
                if hasattr(point, "x") and hasattr(point, "y"):
                    # Цвет зависит от типа точки
                    if i < len(trajectory) // 3:
                        color = (0, 255, 0)  # Зеленый - начало траектории
                    else:
                        color = (255, 255, 0)  # Желтый - конец траектории

                    if pygame is not None:
                        pygame.draw.circle(
                            screen, color, (int(point.x), int(point.y)), 2
                        )

            # Рисуем точку пересечения с платформой
            intersection = self.trajectory_predictor.predict_paddle_intersection(
                self.current_game_state,
                self.current_game_state.paddle_position.y,
            )

            if (
                intersection
                and hasattr(intersection, "x")
                and hasattr(intersection, "y")
                and pygame is not None
            ):
                pygame.draw.circle(
                    screen, (255, 0, 0), (int(intersection.x), int(intersection.y)), 5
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
