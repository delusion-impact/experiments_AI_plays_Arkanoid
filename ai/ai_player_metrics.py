"""
Модуль для вывода и сохранения метрик AI системы.

Содержит методы для вывода метрик ML системы, сохранения сессий и сравнения прогресса обучения.
"""

from typing import Dict

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerMetricsMixin(AIPlayerProtocol):
    """
    Миксин для методов вывода и сохранения метрик.
    Добавляет методы для анализа и логирования метрик производительности AI.
    """

    def _print_ml_system_metrics(
        self, success: bool, final_score: int
    ) -> None:
        """
        Выводит метрики оценки работы системы scikit-learn в лог.

        Args:
            success: True, если игра выиграна.
            final_score: Итоговый счёт игры.
        """
        try:
            table_lines = []
            table_lines.append("\n" + "=" * 70)
            table_lines.append(
                "МЕТРИКИ ОЦЕНКИ РАБОТЫ СИСТЕМЫ AI (scikit-learn)"
            )
            table_lines.append("=" * 70)

            # Базовые метрики игры
            table_lines.append(f"\n[РЕЗУЛЬТАТЫ] Результаты игры:")
            result_text = "[+] ПОБЕДА" if success else "[-] ПОРАЖЕНИЕ"
            table_lines.append(f"   Результат: {result_text}")
            table_lines.append(f"   Финальный счёт: {final_score}")
            table_lines.append(
                f"   Всего игр: {self.performance_metrics['games_played']}"
            )
            table_lines.append(
                f"   Побед: {self.performance_metrics['games_won']}"
            )
            if self.performance_metrics["games_played"] > 0:
                win_rate = (
                    self.performance_metrics["games_won"]
                    / self.performance_metrics["games_played"]
                ) * 100
                table_lines.append(f"   Процент побед: {win_rate:.1f}%")

            # Метрики текущей игры
            table_lines.append(f"\n[МЕТРИКИ] Метрики текущей игры:")
            table_lines.append(
                f"   Уничтожено кубиков: {self.current_game_stats['bricks_destroyed']}"
            )
            table_lines.append(
                f"   Всего предсказаний: {self.current_game_stats['total_predictions']}"
            )
            if self.current_game_stats["total_predictions"] > 0:
                prediction_accuracy = (
                    self.current_game_stats["successful_predictions"]
                    / self.current_game_stats["total_predictions"]
                ) * 100
                table_lines.append(
                    f"   Точность предсказаний: {prediction_accuracy:.1f}%"
                )
            table_lines.append(
                f"   Всего ходов: {self.current_game_stats['total_moves']}"
            )
            if self.current_game_stats["total_moves"] > 0:
                optimal_move_rate = (
                    self.current_game_stats["optimal_moves"]
                    / self.current_game_stats["total_moves"]
                ) * 100
                table_lines.append(
                    f"   Оптимальных ходов: {optimal_move_rate:.1f}%"
                )

            # Метрики обучения и scikit-learn
            learning_progress = self.learning_system.get_learning_progress()

            if (
                isinstance(learning_progress, dict)
                and learning_progress.get("total_iterations", 0) > 0
            ):
                table_lines.append(
                    f"\n[ОБУЧЕНИЕ] Система обучения (scikit-learn):"
                )
                table_lines.append(
                    f"   Всего итераций обучения: {learning_progress.get('total_iterations', 0)}"
                )
                table_lines.append(
                    f"   Успешность адаптаций: {learning_progress.get('success_rate', 0.0):.2%}"
                )
                table_lines.append(
                    f"   Средний прогресс: {learning_progress.get('average_improvement', 0.0):.2%}"
                )

                # Кластеризация траекторий (KMeans)
                table_lines.append(
                    f"\n[КЛАСТЕРИЗАЦИЯ] Кластеризация траекторий (KMeans):"
                )
                trajectory_clusters = (
                    self.learning_system.cluster_trajectories()
                )
                unique_clusters = learning_progress.get(
                    "trajectory_clusters_count", 0
                )
                cluster_diversity = learning_progress.get(
                    "cluster_diversity", 0.0
                )
                trajectory_patterns = learning_progress.get(
                    "trajectory_patterns", 0
                )

                table_lines.append(
                    f"   Найдено паттернов траекторий: {trajectory_patterns}"
                )
                table_lines.append(
                    f"   Количество кластеров: {unique_clusters}"
                )
                table_lines.append(
                    f"   Разнообразие кластеров: {cluster_diversity:.3f}"
                )

                if trajectory_clusters:
                    cluster_counts: Dict[int, int] = {}
                    for item in trajectory_clusters:
                        cluster_id = item.get("cluster", -1)
                        cluster_counts[cluster_id] = (
                            cluster_counts.get(cluster_id, 0) + 1
                        )

                    table_lines.append(f"   Распределение по кластерам:")
                    for cluster_id, count in sorted(cluster_counts.items()):
                        percentage = (count / len(trajectory_clusters)) * 100
                        table_lines.append(
                            f"      Кластер {cluster_id}: {count} паттернов ({percentage:.1f}%)"
                        )
                else:
                    table_lines.append(
                        f"   [ВНИМАНИЕ]  Недостаточно данных для кластеризации"
                    )

                # Модель предсказания успеха (RandomForestClassifier)
                table_lines.append(
                    f"\n[МОДЕЛЬ] Модель предсказания успеха (RandomForestClassifier):"
                )
                model = self.learning_system.learning_data.get(
                    "success_prediction_model"
                )
                model_metrics = self.learning_system.learning_data.get(
                    "model_metrics", {}
                )

                if model is not None:
                    table_lines.append(
                        f"   [+] Модель обучена и готова к использованию"
                    )

                    model_accuracy = model_metrics.get("last_accuracy")
                    if model_accuracy is not None:
                        table_lines.append(
                            f"   Точность модели (accuracy): {model_accuracy:.2%}"
                        )

                    training_samples = model_metrics.get(
                        "training_samples", 0
                    )
                    test_samples = model_metrics.get("test_samples", 0)
                    features_count = model_metrics.get("features_count", 0)

                    if training_samples > 0:
                        table_lines.append(
                            f"   Образцов для обучения: {training_samples}"
                        )
                        table_lines.append(
                            f"   Образцов для тестирования: {test_samples}"
                        )
                        table_lines.append(
                            f"   Количество признаков: {features_count}"
                        )

                    success_factors = (
                        self.learning_system.learning_data.get(
                            "success_factors", {}
                        )
                    )
                    if success_factors:
                        table_lines.append(f"   Факторы успеха:")
                        for factor_name, factor_data in (
                            success_factors.items()
                        ):
                            total = factor_data.get("total_cases", 0)
                            successful = factor_data.get(
                                "successful_cases", 0
                            )
                            if total > 0:
                                success_rate = (successful / total) * 100
                                table_lines.append(
                                    f"      {factor_name}: {successful}/{total} успешных ({success_rate:.1f}%)"
                                )
                else:
                    table_lines.append(
                        f"   [ВНИМАНИЕ]  Модель ещё не обучена (требуется минимум 100 итераций)"
                    )
                    success_factors = (
                        self.learning_system.learning_data.get(
                            "success_factors", {}
                        )
                    )
                    if success_factors:
                        total_cases = sum(
                            f.get("total_cases", 0)
                            for f in success_factors.values()
                        )
                        table_lines.append(
                            f"   Накоплено данных: {total_cases} случаев"
                        )
                        iterations_needed = max(
                            0,
                            100
                            - (
                                learning_progress.get(
                                    "total_iterations", 0
                                )
                                % 100
                            ),
                        )
                        table_lines.append(
                            f"   До следующего обучения: {iterations_needed} итераций"
                        )

                # Веса стратегий
                strategy_weights = learning_progress.get(
                    "strategy_weights", {}
                )
                if strategy_weights:
                    table_lines.append(f"\n[ВЕСА]  Веса стратегий:")
                    for strategy, weight in strategy_weights.items():
                        bar_length = int(weight * 20)
                        bar = "█" * bar_length + "░" * (20 - bar_length)
                        table_lines.append(
                            f"   {strategy:12s}: {bar} {weight:.3f}"
                        )

            else:
                table_lines.append(
                    f"\n[ВНИМАНИЕ]  Система обучения ещё не накопила достаточно данных"
                )
                table_lines.append(
                    f"   Продолжайте играть для активации кластеризации и предсказания"
                )

            # Общая оценка системы
            table_lines.append(f"\n[ОЦЕНКА] Общая оценка системы:")
            if isinstance(learning_progress, dict):
                avg_accuracy = self.performance_metrics.get(
                    "average_accuracy", 0.0
                )
                learning_prog = self.performance_metrics.get(
                    "learning_progress", 0.0
                )

                if learning_progress.get("total_iterations", 0) > 0:
                    prediction_accuracy_weight = 0.3
                    learning_progress_weight = 0.25
                    success_rate_weight = 0.25
                    model_accuracy_weight = 0.2

                    system_score = (
                        avg_accuracy * prediction_accuracy_weight
                        + learning_prog * learning_progress_weight
                        + (learning_progress.get("success_rate", 0.0))
                        * success_rate_weight
                    ) * 100

                    model_accuracy = learning_progress.get(
                        "prediction_model_accuracy"
                    )
                    if model_accuracy is not None:
                        system_score += (
                            model_accuracy * model_accuracy_weight * 100
                        )
                        table_lines.append(
                            f"   Точность ML модели: {model_accuracy:.2%}"
                        )
                    else:
                        adjusted_weight = (
                            prediction_accuracy_weight
                            + learning_progress_weight
                            + success_rate_weight
                        )
                        system_score = (
                            system_score
                            / (1 - model_accuracy_weight)
                            * adjusted_weight
                        )

                    table_lines.append(
                        f"   Средняя точность предсказаний: {avg_accuracy:.2%}"
                    )
                    table_lines.append(
                        f"   Прогресс обучения: {learning_prog:.2%}"
                    )
                    table_lines.append(
                        f"   Успешность адаптаций: {learning_progress.get('success_rate', 0.0):.2%}"
                    )
                    table_lines.append(
                        f"   Комплексная оценка системы: {system_score:.0f}/100"
                    )

                    if system_score >= 80:
                        table_lines.append(
                            f"   [ОТЛИЧНО] Система работает эффективно"
                        )
                    elif system_score >= 60:
                        table_lines.append(
                            f"   [ХОРОШО] Система работает стабильно"
                        )
                    elif system_score >= 40:
                        table_lines.append(
                            f"   [УДОВЛЕТВОРИТЕЛЬНО] Система обучается"
                        )
                    else:
                        table_lines.append(
                            f"   [ТРЕБУЕТ УЛУЧШЕНИЯ] Недостаточно данных"
                        )
                else:
                    table_lines.append(
                        f"   [ВНИМАНИЕ]  Недостаточно данных для комплексной оценки"
                    )

            table_lines.append("=" * 70 + "\n")

            # Записываем в лог
            for line in table_lines:
                self._logger.info(line)

            # Выводим в консоль если включено
            self._console_print_metrics_table(table_lines)

        except (AttributeError, TypeError, KeyError) as e:
            try:
                self._logger.error(
                    f"\n[ОШИБКА] Ошибка типов при выводе метрик: {e}\n",
                    exc_info=True,
                )
            except (UnicodeError, ValueError) as e2:
                self._logger.error(
                    f"\n[ОШИБКА] Ошибка при выводе метрик: {e}\n",
                    exc_info=True,
                )
                self._logger.error(
                    f"[ОШИБКА] Дополнительная ошибка: {e2}\n", exc_info=True
                )
        except (UnicodeError, ValueError) as e:
            self._logger.error(
                f"\n[ОШИБКА] Ошибка форматирования при выводе метрик: {e}\n",
                exc_info=True,
            )

    def _console_print_metrics_table(self, lines: list) -> None:
        """
        Выводит метрики в консоль в отформатированном виде,
        если в настройках включён ai_console_log_enabled.
        """
        try:
            from game.settings import SettingsManager
            settings_mgr = SettingsManager(lazy_load=True)
            if not settings_mgr.get_ai_console_log_enabled():
                return
        except Exception:
            return

        result_line = ""
        score_line = ""
        current_section = None
        sections = {}
        strategy_weights = []
        in_strategy = False
        diversity_value = None

        for line in lines:
            clean = line.rstrip()
            if not clean:
                in_strategy = False
                continue
            if "=" * 10 in clean and "МЕТРИКИ ОЦЕНКИ" not in clean:
                continue
            if "МЕТРИКИ ОЦЕНКИ" in clean:
                continue

            s = clean.strip()

            # Section headers
            if s.startswith("[РЕЗУЛЬТАТЫ]"):
                current_section = None
                continue
            if s.startswith("[МЕТРИКИ]"):
                current_section = "game"
                continue
            if s.startswith("[ОБУЧЕНИЕ]"):
                current_section = "learning"
                sections[current_section] = []
                continue
            if s.startswith("[КЛАСТЕРИЗАЦИЯ]"):
                current_section = "clustering"
                sections[current_section] = []
                continue
            if s.startswith("[МОДЕЛЬ]"):
                current_section = None
                continue
            if s.startswith("[ВЕСА]"):
                in_strategy = True
                continue
            if s.startswith("[ОЦЕНКА]"):
                in_strategy = False
                current_section = None
                continue

            if "[ВНИМАНИЕ]" in s or "До следующего обучения" in s:
                continue

            # Skip unwanted lines
            skip_prefixes = [
                "Всего игр:", "Побед:", "Процент побед:",
                "Уничтожено кубиков:", "Средняя точность предсказаний:",
                "Прогресс обучения:", "Оптимальных ходов:",
            ]
            if any(s.startswith(p) for p in skip_prefixes):
                continue

            if "Результат:" in s:
                result_line = s.replace("Результат:", "").strip()
                continue
            if "Финальный счёт:" in s:
                score_line = s.replace("Финальный счёт:", "").strip()
                continue
            if "Комплексная оценка системы:" in s:
                continue
            if "Разнообразие кластеров:" in s:
                try:
                    val_str = s.split(":")[-1].strip().replace(",", ".")
                    diversity_value = float(val_str)
                except (ValueError, IndexError):
                    diversity_value = None

            if in_strategy:
                strategy_weights.append(s)
                continue

            if current_section is not None:
                sections.setdefault(current_section, []).append(s)

        # --- OUTPUT ---
        banner = ""
        try:
            from .ai_player_match_processing import AIPlayerMatchProcessingMixin
            banner = AIPlayerMatchProcessingMixin._next_game_banner
        except Exception:
            pass

        print()
        print("=" * 60)
        if banner:
            print(f"{banner}")
            print()
        status = "[OK] ПОБЕДА" if "ПОБЕДА" in result_line else "[-] ПОРАЖЕНИЕ"
        wp = self.performance_metrics.get('games_played', 0)
        wr = (self.performance_metrics['games_won'] / max(wp, 1) * 100) if wp else 0

        score_display = score_line
        if score_line and score_line.isdigit():
            try:
                from game.game_config import BRICK_COLS, BRICK_ROWS
                total = BRICK_ROWS * BRICK_COLS
                score_display = f"{score_line}/{total}"
            except Exception:
                pass

        ball_speed = self.performance_metrics.get(
            '_round_speed',
            self.performance_metrics.get('current_ball_speed', 0)
        )

        game_time_str = ""
        try:
            import time
            st = self.current_game_stats.get('start_time')
            if st is not None:
                elapsed = int(time.time() - st)
                game_time_str = f"{elapsed}c"
        except Exception:
            pass

        print(f" {status} | Счет: {score_display}")
        print(f" Игр: {self.performance_metrics['games_played']}"
              f" | Побед: {self.performance_metrics['games_won']}"
              f" | Винрейт: {wr:.1f}%")
        if game_time_str:
            print(f" Время матча: {game_time_str}")
        if ball_speed:
            print(f" Скорость мяча: {ball_speed}")
        print()

        # Learning section
        learning_items = sections.get("learning", [])
        if learning_items:
            print("[ОБУЧЕНИЕ] Система обучения (scikit-learn):")
            for item in learning_items:
                print(f" {item}")
            print()

        # Clustering section
        cluster_items = sections.get("clustering", [])
        if cluster_items:
            print("[КЛАСТЕРИЗАЦИЯ] Кластеризация траекторий (KMeans):")
            wrap_next = False
            for item in cluster_items:
                if wrap_next:
                    print(f"  {item}")
                    wrap_next = False
                    continue
                if "Разнообразие" in item and diversity_value is not None:
                    if diversity_value >= 0.7:
                        assessment = "ВЫСОКОЕ"
                    elif diversity_value >= 0.3:
                        assessment = "СРЕДНЕЕ"
                    else:
                        assessment = "НИЗКОЕ"
                    print(f" {item}  ({assessment})")
                elif item.startswith("Распределение"):
                    print(f" {item}")
                    wrap_next = True
                elif item.startswith("Кластер"):
                    print(f"  {item}")
                else:
                    print(f" {item}")
            print()

        # Strategy weights
        if strategy_weights:
            print("Веса стратегий:")
            for w in strategy_weights:
                print(f" {w}")

        print("=" * 60)
        print()
        print()

    def _save_session_metrics(self, success: bool, final_score: int) -> None:
        """
        Сохраняет агрегированные метрики по завершённой игре в список сессий.
        """
        session_data = {
            "session_id": self.session_counter,
            "success": success,
            "final_score": final_score,
            "average_accuracy": self.performance_metrics["average_accuracy"],
            "learning_progress": self.performance_metrics["learning_progress"],
            "bricks_destroyed": self.current_game_stats["bricks_destroyed"],
            "total_moves": self.current_game_stats["total_moves"],
            "optimal_moves": self.current_game_stats["optimal_moves"],
        }

        self.session_metrics.append(session_data)
        self.session_counter += 1

        # Опционально: можно печатать прогресс каждые N игр
        if self.session_counter % 10 == 0:
            self._print_learning_progress_comparison()

    def _print_learning_progress_comparison(self) -> None:
        """
        Печатает краткий обзор прогресса обучения по последним сессиям.
        Никакой логики игры не меняет, только вывод/анализ.
        """
        if not self.session_metrics:
            return

        last_sessions = self.session_metrics[-10:]
        avg_score = sum(s["final_score"] for s in last_sessions) / len(
            last_sessions
        )
        avg_accuracy = sum(s["average_accuracy"] for s in last_sessions) / len(
            last_sessions
        )
        avg_learning = sum(
            s["learning_progress"] for s in last_sessions
        ) / len(last_sessions)

        # Логируем статистику последних игр
        self._logger.info(
            f"[AI] Последние {len(last_sessions)} игр: "
            f"средний счёт={avg_score:.1f}, "
            f"точность={avg_accuracy:.2f}, "
            f"прогресс обучения={avg_learning:.2f}"
        )
