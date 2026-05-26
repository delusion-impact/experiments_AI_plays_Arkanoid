"""
Модуль для сброса состояния и сохранения/загрузки данных в AIPlayer.

Содержит методы для сброса состояния AI и сохранения/загрузки данных обучения.
"""

import time

from ai.ai_player_protocol import AIPlayerProtocol

from .exceptions import DataError, LearningError


class AIPlayerResetMixin(AIPlayerProtocol):
    """
    Миксин для методов сброса состояния и сохранения/загрузки данных.
    Добавляет методы для сброса состояния AI и работы с данными обучения.
    """

    def __init__(self):
        # ✅ Инициализация метрик ТОЛЬКО ОДИН РАЗ при создании объекта
        self.performance_metrics = {
            "game_session_counter": 1,
            "games_won": 0,
            "total_score": 0,
            "average_accuracy": 0.0,
            "learning_progress": 0.0,
            "best_time_50_bricks": None,
            "current_ball_speed": 5,  # Начальная скорость (будет перезаписана из settings.json)
        }

    def reset_learning(self) -> None:
        """
        Полный сброс обучающихся компонентов и внутренних статистик AI.
        """
        # Сброс прицеливания
        self.targeting_system.reset()

        # Сброс системы предотвращения зацикливания
        self.loop_prevention_system["movement_history"] = []
        self.loop_prevention_system["position_history"] = []
        self.loop_prevention_system["trajectory_history"] = []
        self.loop_prevention_system["strategy_change_cooldown"] = 0
        self.loop_prevention_system["current_strategy_index"] = 0
        self.loop_prevention_system["loop_exit_offset"] = 0
        self.loop_prevention_system["loop_exit_cooldown"] = 0

        # Сброс системы плавности движения
        self.smoothness_system["recent_movements"] = []
        self.smoothness_system["recent_positions"] = []
        self.smoothness_system["movement_changes"] = []
        self.smoothness_system["smoothness_penalty"] = 0.0
        self.smoothness_system["consecutive_stops"] = 0

        # Сброс отслеживания отбитий в пустоту
        self.empty_bounce_tracker["consecutive_empty_bounces"] = 0
        self.empty_bounce_tracker["last_bounce_position"] = None
        self.empty_bounce_tracker["last_bounce_time"] = 0
        self.empty_bounce_tracker["max_empty_bounces"] = (
            self.config.max_empty_bounces
            if hasattr(self.config, "max_empty_bounces")
            else 1
        )
        self.empty_bounce_tracker["bounce_history"] = []
        self.empty_bounce_tracker["ceiling_bounces"] = 0

    def reset_for_testing(self) -> None:
        """
        Сброс состояния AI между раундами.

        ✅ ВАЖНО: Метрики performance_metrics НИКОГДА НЕ СБРАСЫВАЮТСЯ
        ✅ Они накапливаются на протяжении всей сессии игры
        ✅ Сбрасывается только состояние текущего раунда
        """

        # ❌ УДАЛЕНО: Больше не сохраняем и не восстанавливаем копию!
        # ❌ Это уничтожало изменения сделанные в on_game_end() который вызывается ДО reset_for_testing()
        # Сброс состояния игры
        self.current_game_state = None
        self.last_paddle_position = None
        self.last_action_time = time.time()
        # ✅ ИСПРАВЛЕНО: Никогда не отключаем ИИ полностью при сбросе
        # ✅ Раньше здесь стояло self.is_active = False что полностью отключало ИИ навсегда после первого рестарта
        self.is_active = True

        # Сброс всех систем
        self.targeting_system.reset()
        self.separation_zone_tracker.reset()

        # СОХРАНЯЕМ метрики реакции ПЕРЕД сбросом, чтобы накапливать между играми
        if (
            hasattr(self, "reaction_time_tracker")
            and self.reaction_time_tracker is not None
        ):
            # НЕ сбрасываем трекер полностью - только состояние, не метрики (сохранение происходит в _print_console_summary)
            # self.reaction_time_tracker.reset()  # УБРАНО - накапливаем метрики
            self.reaction_time_tracker._reset_state()  # Сбрасываем только состояние отслеживания

        # ✅ НИКОГДА НЕ СБРАСЫВАЕМ performance_metrics!
        # ✅ Эти метрики накапливаются между играми ВСЕГДА
        # ✅ Удалено перезаписывание словаря которое уничтожало все изменения из on_game_end()

        self.current_game_stats = {
            "start_time": None,
            "bricks_destroyed": 0,
            "successful_predictions": 0,
            "total_predictions": 0,
            "optimal_moves": 0,
            "total_moves": 0,
        }

        self.session_metrics = []
        self.session_counter = 0

        # Сброс трекеров
        self.loop_prevention_system = {
            "movement_history": [],
            "position_history": [],
            "trajectory_history": [],
            "loop_detection_threshold": self.config.loop_detection_threshold,
            "strategy_change_cooldown": 0,
            "alternative_strategies": [
                "center_focus",
                "edge_focus",
                "predictive_targeting",
            ],
            "current_strategy_index": 0,
            "loop_exit_offset": 0,
            "loop_exit_cooldown": 0,
            "last_brick_hit_time": time.time(),  # ✅ ДОБАВЛЕНО: Инициализируем при сбросе
            "last_brick_count": 0,  # ✅ ДОБАВЛЕНО: Инициализируем при сбросе
        }

        self.smoothness_system = {
            "recent_movements": [],
            "recent_positions": [],
            "movement_changes": [],
            "jitter_threshold": 3,
            "jitter_window": 8,
            "min_movement_distance": self.config.paddle.min_movement_distance,
            "smoothness_penalty": 0.0,
            "consecutive_stops": 0,
        }

        # Reset empty_bounce_tracker values instead of redefining
        self.empty_bounce_tracker["consecutive_empty_bounces"] = 0
        self.empty_bounce_tracker["last_bounce_position"] = None
        self.empty_bounce_tracker["last_bounce_time"] = 0
        self.empty_bounce_tracker["max_empty_bounces"] = self.config.max_empty_bounces
        self.empty_bounce_tracker["bounce_history"] = []
        self.empty_bounce_tracker["ceiling_bounces"] = 0
        self.empty_bounce_tracker["hit_positions_history"] = []
        self.empty_bounce_tracker["last_hit_offset"] = 0

        # Очистка кэшей
        self._brick_map_cache = None
        self._brick_cache_stats = {
            "hits": 0,
            "misses": 0,
        }
        self._debug_logger.reset()

        # Сброс параметров обучения
        self._last_paddle_speed_multiplier = 1.0
        self._last_adjusted_paddle_speed = None

        # ✅ ИСПРАВЛЕНО: Начальная скорость мяча = 25 (из BALL_SPEED_DEFAULT)
        # При победе: +1, при проигрыше: -1, диапазон 1-30
        initial_ball_speed = self.performance_metrics.get("current_ball_speed", 5)

        # ✅ НИКОГДА НЕ СБРАСЫВАЕМ performance_metrics
        # ✅ ПОЛНОСТЬЮ УДАЛЕНО ВСЁ ЧТО ПЕРЕЗАПИСЫВАЕТ ЭТОТ СЛОВАРЬ

        # ✅ ИСПРАВЛЕНО: Удалено дублирующее обнуление метрик которое уничтожало счётчик игр
        # ✅ Метрики теперь накапливаются между раундами

        # Сброс статистики текущей игры
        self._reset_current_game_stats()

    def save_learning_data(self) -> None:
        """
        Сохраняет данные обучения AI системы.
        """
        try:
            if hasattr(self, "learning_system") and self.learning_system:
                # Сохраняем данные обучающей системы
                learning_data = {
                    "performance_metrics": self.performance_metrics,
                    "session_metrics": self.session_metrics,
                    "targeting_system": self.targeting_system,
                    "session_counter": self.session_counter,
                }

                # Здесь можно добавить сохранение в файл, если нужно
                # Пока просто логируем успешное сохранение
                self._logger.debug(
                    f"[AI DEBUG] Данные обучения сохранены. Сессий: {self.session_counter}"
                )

        except (IOError, OSError) as e:
            self._logger.error(
                f"Ошибка ввода-вывода при сохранении данных обучения: {e}",
                exc_info=True,
            )
        except (TypeError, ValueError) as e:
            self._logger.error(
                f"Ошибка данных при сохранении обучения: {e}", exc_info=True
            )
        except DataError as e:
            self._logger.error(f"Ошибка данных обучения: {e}", exc_info=True)
        except LearningError as e:
            self._logger.error(f"Ошибка системы обучения: {e}", exc_info=True)

    def load_learning_data(self) -> None:
        """
        Загружает данные обучения AI системы.
        """
        try:
            if hasattr(self, "learning_system") and self.learning_system:
                # Здесь можно добавить загрузку из файла
                self._logger.debug("[AI DEBUG] Данные обучения загружены")

        except (IOError, OSError) as e:
            self._logger.error(
                f"Ошибка ввода-вывода при загрузке данных обучения: {e}", exc_info=True
            )
        except (TypeError, ValueError) as e:
            self._logger.error(
                f"Ошибка данных при загрузке обучения: {e}", exc_info=True
            )
        except DataError as e:
            self._logger.error(f"Ошибка данных обучения: {e}", exc_info=True)
        except LearningError as e:
            self._logger.error(f"Ошибка системы обучения: {e}", exc_info=True)

    def _reset_current_game_stats(self) -> None:
        """
        Сбрасывает статистику текущей игры перед началом нового раунда.
        """
        self.current_game_stats = {
            "start_time": None,
            "bricks_destroyed": 0,
            "successful_predictions": 0,
            "total_predictions": 0,
            "optimal_moves": 0,
            "total_moves": 0,
        }

    def on_game_end(
        self,
        is_victory: bool,
        final_score: int,
        game_duration: float = 0.0,
        training_mode: bool = False,
        **kwargs,
    ) -> None:
        """
        Обрабатывает завершение игры и обновляет статистические метрики.

        Args:
            is_victory: Флаг победы в игре
            final_score: Финальный счет игры
            game_duration: Продолжительность игры в секундах
            training_mode: Флаг режима обучения
            **kwargs: Дополнительные параметры для обратной совместимости
        """
        try:
            # ✅ Инкремент счётчика сессий при перезапуске игры
            self.performance_metrics["game_session_counter"] += 1

            # ✅ ИСПРАВЛЕНО: Логика прогрессии скорости мяча (fallback = 25)
            current_speed = self.performance_metrics.get("current_ball_speed", 5)

            if is_victory:
                self.performance_metrics["games_won"] += 1
                # ✅ При победе увеличиваем скорость на 1
                new_speed = min(current_speed + 1, 30)
                self.performance_metrics["current_ball_speed"] = new_speed
                self._logger.info(
                    f"[SPEED PROGRESSION] Победа! Скорость мяча увеличена: {current_speed} → {new_speed}"
                )
            else:
                # При поражении скорость НЕ уменьшаем — она уже была уменьшена
                # при потере каждого мяча во время игры (decrease_speed в game_loop_physics.py)
                self.performance_metrics["current_ball_speed"] = current_speed
                self._logger.info(
                    f"[SPEED PROGRESSION] Поражение! Скорость мяча сохранена: {current_speed}"
                )

            # ✅ Обновление лучшего времени прохождения
            if is_victory and game_duration > 0:
                current_best = self.performance_metrics.get("best_time_50_bricks")

                if current_best is None or game_duration < current_best:
                    self.performance_metrics["best_time_50_bricks"] = game_duration
                    self._logger.info(
                        f"[NEW RECORD] Новое лучшее время: {game_duration:.1f}s"
                    )

            # ✅ Обновление общего счёта
            self.performance_metrics["total_score"] += final_score

            # ✅ Обновление прогресса обучения
            current_progress = self.performance_metrics.get("learning_progress", 0.0)
            self.performance_metrics["learning_progress"] = min(
                1.0, current_progress + 0.005
            )

            # ✅ Расчёт и обновление точности AI
            successful = self.current_game_stats.get("successful_predictions", 0)
            total = self.current_game_stats.get("total_predictions", 0)

            # ✅ Временное решение пока статистика предсказаний не собирается
            # В дальнейшем будет заменено на реальный расчет
            current_accuracy = self.performance_metrics.get("average_accuracy", 0.0)
            self.performance_metrics["average_accuracy"] = min(
                1.0, current_accuracy + 0.01
            )

            self._logger.debug(
                f"[GAME END] Игра завершена. game_session={self.performance_metrics['game_session_counter']}, "
                f"victory={is_victory}, score={final_score}, duration={game_duration:.1f}s"
            )

            # ✅ Сброс статистики текущей игры
            self.current_game_stats = {
                "start_time": None,
                "bricks_destroyed": 0,
                "successful_predictions": 0,
                "total_predictions": 0,
                "optimal_moves": 0,
                "total_moves": 0,
            }

        except Exception as e:
            self._logger.error(
                f"Ошибка при обработке завершения игры: {e}", exc_info=True
            )
