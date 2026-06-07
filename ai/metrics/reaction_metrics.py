"""
Модуль для оценки времени реакции платформы.

Содержит метрики для оценки скорости реакции платформы (AI или человека)
с привязкой к скорости мяча. Позволяет сравнить производительность платформы
со скоростью реакции человека.

Основные метрики:
1. Reaction Time (время реакции) - время от момента входа мяча в зону
   разделения до начала движения платформы к целевой позиции.
2. Time to Intercept (время до перехвата) - время, которое есть у платформы
   для достижения точки перехвата мяча.
3. Reaction Score (оценка реакции) - комплексная оценка, учитывающая скорость
   мяча и время реакции.
4. Relative Performance (относительная производительность) - сравнение времени
   реакции платформы с эталонным временем реакции человека.
"""

import statistics
from dataclasses import dataclass, field
from typing import List, Optional

import pygame  # pyright: ignore[reportMissingImports]

# Константы для сравнения с человеком
# Среднее время реакции человека: ~250ms (диапазон 150-400ms)
# Время реакции спортсмена: ~150-200ms
HUMAN_REACTION_TIME_MIN_MS = 150  # Минимальное время реакции (спортсмен)
HUMAN_REACTION_TIME_AVG_MS = 250  # Среднее время реакции (обычный человек)
HUMAN_REACTION_TIME_MAX_MS = 400  # Максимальное время реакции

# FPS игры (типичное значение для pygame)
DEFAULT_FPS = 60


@dataclass
class ReactionEvent:
    """Событие реакции платформы на мяч."""

    # Время входа мяча в зону разделения (timestamp)
    ball_entered_zone_time: float = 0.0

    # Время начала движения платформы (timestamp)
    paddle_movement_start_time: float = 0.0

    # Время реакции в секундах
    reaction_time_ms: float = 0.0

    # Скорость мяча в момент входа в зону
    ball_speed: int = 0

    # Позиция мяча при входе в зону (x, y)
    ball_position: tuple = (0, 0)

    # Расстояние до целевой позиции (пиксели)
    distance_to_target: float = 0.0

    # Время до перехвата (секунды)
    time_to_intercept: float = 0.0

    # Флаг: успела ли платформа перехватить мяч
    successful_intercept: bool | None = None

    # Номер кадра
    frame_number: int = 0


@dataclass
class ReactionMetrics:
    """Агрегированные метрики реакции за игру."""

    # Количество событий реакции
    total_events: int = 0

    # Список всех событий
    events: List[ReactionEvent] = field(default_factory=list)

    # Среднее время реакции (ms)
    avg_reaction_time_ms: float = 0.0

    # Минимальное время реакции (ms)
    min_reaction_time_ms: float = float("inf")

    # Максимальное время реакции (ms)
    max_reaction_time_ms: float = 0.0

    # Стандартное отклонение времени реакции (ms)
    std_reaction_time_ms: float = 0.0

    # Средняя скорость мяча
    avg_ball_speed: float = 0.0

    # Успешность перехватов (0.0 - 1.0)
    intercept_success_rate: float = 0.0

    # Среднее время до перехвата
    avg_time_to_intercept: float = 0.0

    # Комплексная оценка реакции (0-100)
    reaction_score: float = 0.0

    # Относительная производительность к человеку (1.0 = как человек)
    relative_performance: float = 0.0

    # Оценка по шкале: отлично/хорошо/удовлетворительно/плохо
    performance_grade: str = "N/A"


class ReactionTimeTracker:
    """
    Трекер времени реакции платформы.

    Отслеживает время реакции платформы от момента входа мяча в зону
    разделения до начала движения. Позволяет оценить производительность
    как AI, так и человека.
    """

    def __init__(self, fps: int = DEFAULT_FPS):
        """
        Инициализирует трекер времени реакции.

        Args:
            fps: Частота кадров в секунду (по умолчанию 60)
        """
        self._fps = fps
        self._frame_time = 1.0 / fps

        # Текущее состояние отслеживания
        self._ball_in_separation_zone: bool = False
        self._ball_entered_zone_time: Optional[float] = (
            None  # Время входа в зону в мс
        )
        self._ball_entered_zone_frame: int = 0  # Номер кадра при входе в зону
        self._target_position_set: bool = False
        self._paddle_movement_started: bool = False
        self._last_ball_speed: int = 0
        self._last_ball_position: tuple = (0, 0)
        self._last_target_position: Optional[float] = None

        # Метрики за игру
        self._metrics = ReactionMetrics()

        # Текущее событие
        self._current_event: Optional[ReactionEvent] = None

    def on_ball_enter_separation_zone(
        self,
        ball_speed: int,
        ball_position: tuple,
        frame_number: int = 0,
        separation_zone_top: int = 0,
        separation_zone_bottom: int = 0,
    ) -> None:
        """
        Обработка входа мяча в зону разделения.

        Вызывается когда мяч входит в зону разделения (separation zone),
        т.е. когда платформа должна начать реагировать на мяч.

        Args:
            ball_speed: Текущая скорость мяча (пикселей за кадр)
            ball_position: Позиция мяча (x, y)
            frame_number: Номер текущего кадра
        """
        if not self._ball_in_separation_zone:
            self._ball_in_separation_zone = True
            # Используем pygame time для более точного измерения времени в игре
            self._ball_entered_zone_time = pygame.time.get_ticks()
            self._ball_entered_zone_frame = frame_number
            self._last_ball_speed = ball_speed
            self._last_ball_position = ball_position
            self._paddle_movement_started = False

            # Создаем новое событие
            self._current_event = ReactionEvent(
                ball_entered_zone_time=self._ball_entered_zone_time
                / 1000.0,  # Конвертируем в секунды для совместимости
                ball_speed=ball_speed,
                ball_position=ball_position,
                frame_number=frame_number,
            )
            # print(f"[REACTION] Ball entered separation zone: ball_speed={ball_speed}")

    def on_target_position_set(
        self,
        target_x: float,
        paddle_x: float,
        ball_speed: int,
    ) -> None:
        """
        Обработка установки целевой позиции платформы.

        Вызывается когда AI или игрок определяет точку, куда нужно
        переместить платформу для перехвата мяча.

        Args:
            target_x: Целевая позиция по оси X
            paddle_x: Текущая позиция платформы по оси X
            ball_speed: Скорость мяча
        """
        if self._ball_in_separation_zone and not self._target_position_set:
            self._target_position_set = True
            self._last_target_position = target_x

            # Вычисляем расстояние до цели
            distance = abs(target_x - paddle_x)

            # Вычисляем время до перехвата
            # time_to_intercept = distance / paddle_speed
            # Но у нас нет точной скорости платформы, используем оценку
            time_to_intercept = distance / max(ball_speed * 2, 1)

            if self._current_event:
                self._current_event.distance_to_target = distance
                self._current_event.time_to_intercept = time_to_intercept

    def on_paddle_movement_start(
        self,
        paddle_x: float,
        ball_speed: int,
        current_frame: int = 0,
    ) -> None:
        """
        Обработка начала движения платформы.

        Вызывается когда платформа начинает движение к целевой позиции.
        Это момент, когда заканчивается "время реакции".

        Args:
            paddle_x: Текущая позиция платформы по оси X
            ball_speed: Скорость мяча
            current_frame: Текущий номер кадра
        """
        if self._ball_in_separation_zone and not self._paddle_movement_started:
            # Используем pygame time для более точного измерения времени в игре
            movement_start_time = pygame.time.get_ticks()

            if self._ball_entered_zone_time is not None:
                # Вычисляем время реакции в миллисекундах
                reaction_time_ms = (
                    movement_start_time - self._ball_entered_zone_time
                )
            else:
                reaction_time_ms = 0.0

            self._paddle_movement_started = True

            if self._current_event:
                self._current_event.paddle_movement_start_time = (
                    movement_start_time / 1000.0
                )  # Конвертируем в секунды
                self._current_event.reaction_time_ms = reaction_time_ms

    def on_ball_intercepted(self, success: bool = True) -> None:
        """
        Обработка результата перехвата мяча.

        Вызывается после столкновения мяча с платформой.

        Args:
            success: True если перехват был успешным (мяч отбит)
        """
        import logging

        logger = logging.getLogger("reaction_debug")

        logger.debug(f"CALL on_ball_intercepted(success={success}) called")
        logger.debug(
            f"_current_event exists: {self._current_event is not None}"
        )

        if self._current_event:
            logger.debug(
                f"Before set: successful_intercept = {self._current_event.successful_intercept}"
            )
            self._current_event.successful_intercept = success
            logger.debug(
                f"After set: successful_intercept = {self._current_event.successful_intercept}"
            )

            self._metrics.events.append(self._current_event)
            logger.debug(
                f"✅ Event ADDED! Total events now: {len(self._metrics.events)}, success={success}"
            )

            # Проверяем добавилось ли значение правильно
            last_event = self._metrics.events[-1]
            logger.debug(
                f"Last event in array: successful_intercept = {last_event.successful_intercept}"
            )

            # Принудительно пересчитываем метрики сразу после добавления события
            self.calculate_metrics()
            logger.debug(
                f"✅ Metrics recalculated. intercept_success_rate = {self._metrics.intercept_success_rate:.1%}"
            )

            self._current_event = None
        else:
            logger.debug(f"❌ FAILED: _current_event is None!")

        # Сбрасываем состояние
        self._reset_state()

    def on_ball_lost(self) -> None:
        """
        Обработка потери мяча (мяч упал ниже платформы).

        Вызывается когда мяч не был перехвачен и упал.
        """
        import logging

        logger = logging.getLogger("reaction_debug")

        logger.debug(f"CALL on_ball_lost() called")
        logger.debug(
            f"_current_event exists: {self._current_event is not None}"
        )

        if self._current_event:
            logger.debug(f"Setting successful_intercept = False")
            self._current_event.successful_intercept = False
            self._metrics.events.append(self._current_event)
            logger.debug(
                f"✅ Event added! Total events: {len(self._metrics.events)}"
            )

            self.calculate_metrics()
            logger.debug(
                f"✅ Metrics recalculated. intercept_success_rate = {self._metrics.intercept_success_rate:.1%}"
            )

            self._current_event = None
        else:
            logger.debug(f"❌ _current_event is None!")

        # Сбрасываем состояние
        self._reset_state()

    def on_ball_bounce(self) -> None:
        """
        Обработка отскока мяча от платформы.

        Вызывается когда мяч отскакивает от платформы.
        """
        # ✅ ИСПРАВЛЕНИЕ: НЕ сбрасываем состояние здесь!
        # Сброс состояния происходит ТОЛЬКО в on_ball_intercepted и on_ball_lost
        # Этот метод оставлен для обратной совместимости
        pass

    def _reset_state(self) -> None:
        """Сбрасывает состояние отслеживания для нового цикла."""
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None

    def calculate_metrics(self) -> ReactionMetrics:
        """
        Вычисляет агрегированные метрики за игру.

        Returns:
            ReactionMetrics: Агрегированные метрики реакции
        """
        events = self._metrics.events

        if not events:
            return self._metrics

        # Базовые статистики (фильтруем события с временем реакции > 0)
        # События с reaction_time_ms = 0 означают, что платформа была уже на целевой позиции
        reaction_times = [
            e.reaction_time_ms for e in events if e.reaction_time_ms > 0
        ]

        if reaction_times:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = statistics.mean(
                reaction_times
            )
            self._metrics.min_reaction_time_ms = min(reaction_times)
            self._metrics.max_reaction_time_ms = max(reaction_times)

            if len(reaction_times) > 1:
                self._metrics.std_reaction_time_ms = statistics.stdev(
                    reaction_times
                )
            else:
                self._metrics.std_reaction_time_ms = 0.0
        else:
            # Даже если реакции нет (0 мс), показываем количество событий
            self._metrics.total_events = len(events)
            # Используем значения по умолчанию для реакции
            self._metrics.avg_reaction_time_ms = 0.0
            self._metrics.min_reaction_time_ms = 0.0
            self._metrics.max_reaction_time_ms = 0.0
            self._metrics.std_reaction_time_ms = 0.0

        # Средняя скорость мяча (с защитой от значений > 30)
        ball_speeds = [min(e.ball_speed, 30) for e in events]
        if ball_speeds:
            self._metrics.avg_ball_speed = statistics.mean(ball_speeds)

        # Успешность перехватов
        successful = sum(1 for e in events if e.successful_intercept is True)
        total = sum(1 for e in events if e.successful_intercept is not None)

        import logging

        logger = logging.getLogger("reaction_debug")

        logger.debug(f"[CALC] events count = {len(events)}")
        logger.debug(f"[CALC] total processed events = {total}")
        logger.debug(f"[CALC] successful count = {successful}")

        if total > 0:
            self._metrics.intercept_success_rate = successful / total
            logger.debug(
                f"[CALC] intercept_success_rate = {self._metrics.intercept_success_rate:.1%}"
            )
        else:
            self._metrics.intercept_success_rate = 0.0
            logger.debug(f"[CALC] NO processed events!")

        # Среднее время до перехвата
        time_to_intercept_list = [
            e.time_to_intercept for e in events if e.time_to_intercept > 0
        ]
        if time_to_intercept_list:
            self._metrics.avg_time_to_intercept = statistics.mean(
                time_to_intercept_list
            )

        # Вычисляем комплексную оценку реакции
        self._metrics.reaction_score = self._calculate_reaction_score()

        # Вычисляем относительную производительность
        self._metrics.relative_performance = (
            self._calculate_relative_performance()
        )

        # Определяем оценку
        self._metrics.performance_grade = self._get_performance_grade()

        return self._metrics

    def _calculate_reaction_score(self) -> float:
        """
        Вычисляет комплексную оценку реакции (0-100).

        Оценка учитывает:
        - Среднее время реакции относительно скорости мяча
        - Успешность перехватов
        - Стабильность времени реакции

        Returns:
            Оценка реакции от 0 до 100
        """
        if not self._metrics.events:
            return 0.0

        score = 100.0

        # Штраф за медленную реакцию
        avg_reaction = self._metrics.avg_reaction_time_ms
        if avg_reaction > 0:
            # Чем больше скорость мяча, тем меньше должно быть время реакции
            speed_factor = max(1.0, self._metrics.avg_ball_speed / 10.0)

            # Эталонное время реакции для данной скорости
            ideal_reaction = HUMAN_REACTION_TIME_AVG_MS / speed_factor

            # Штраф за превышение эталонного времени
            if avg_reaction > ideal_reaction:
                penalty = (
                    (avg_reaction - ideal_reaction) / ideal_reaction
                ) * 30
                score -= min(penalty, 30.0)

        # Штраф за неуспешные перехваты
        failure_rate = 1.0 - self._metrics.intercept_success_rate
        score -= failure_rate * 40

        # Штраф за высокую вариативность времени реакции
        if self._metrics.std_reaction_time_ms > 50:
            variance_penalty = (
                (self._metrics.std_reaction_time_ms - 50) / 50 * 10
            )
            score -= min(variance_penalty, 10.0)

        return max(0.0, min(100.0, score))

    def _calculate_relative_performance(self) -> float:
        """
        Вычисляет относительную производительность по сравнению с человеком.

        1.0 = средний человек
        >1.0 = быстрее человека
        <1.0 = медленнее человека

        Returns:
            Относительная производительность
        """
        if self._metrics.avg_reaction_time_ms <= 0:
            return 0.0

        # Сравниваем со средним временем реакции человека
        relative = (
            HUMAN_REACTION_TIME_AVG_MS / self._metrics.avg_reaction_time_ms
        )

        return relative

    def _get_performance_grade(self) -> str:
        """
        Определяет оценку производительности.

        Returns:
            Строка с оценкой: "Отлично", "Хорошо", "Удовлетворительно", "Плохо"
        """
        score = self._metrics.reaction_score

        if score >= 90:
            return "Отлично"
        elif score >= 70:
            return "Хорошо"
        elif score >= 50:
            return "Удовлетворительно"
        else:
            return "Плохо"

    def get_metrics(self) -> ReactionMetrics:
        """Возвращает текущие метрики."""
        return self._metrics

    def reset(self) -> None:
        """Сбрасывает все метрики и начинает новую сессию."""
        self._metrics = ReactionMetrics()
        self._current_event = None
        self._reset_state()

    def print_summary(self) -> None:
        """
        Выводит сводку метрик в консоль.

        Форматированный вывод агрегированных метрик реакции платформы
        с сравнением со скоростью реакции человека.
        """
        # Вычисляем метрики если еще не вычислены
        if self._metrics.total_events == 0 and self._metrics.events:
            self.calculate_metrics()

        print("\n" + "=" * 60)
        print("           ОЦЕНКА ВРЕМЕНИ РЕАКЦИИ ПЛАТФОРМЫ")
        print("=" * 60)

        if not self._metrics.events and self._metrics.total_events == 0:
            print("\n  Нет данных о реакции платформы.")
            print("=" * 60 + "\n")
            return

        print(f"\n  [СТАТИСТИКА]")
        print(f"  Всего событий реакции:    {self._metrics.total_events}")
        print(
            f"  Успешных перехватов:    {self._metrics.intercept_success_rate:.1%}"
        )

        print(f"\n  [ВРЕМЯ РЕАКЦИИ]")
        print(
            f"  Среднее время реакции:    {self._metrics.avg_reaction_time_ms:.4f} мс"
        )
        print(
            f"  Минимальное время:       {self._metrics.min_reaction_time_ms:.4f} мс"
        )
        print(
            f"  Максимальное время:      {self._metrics.max_reaction_time_ms:.4f} мс"
        )
        print(
            f"  Стандартное отклонение: {self._metrics.std_reaction_time_ms:.4f} мс"
        )

        print(f"\n  [СКОРОСТЬ МЯЧА]")
        print(f"  Средняя скорость:        {self._metrics.avg_ball_speed:.1f}")

        print(f"\n  [СРАВНЕНИЕ С ЧЕЛОВЕКОМ]")
        print(f"  Эталон мин. (спортсмен): {HUMAN_REACTION_TIME_MIN_MS} мс")
        print(f"  Эталон средний:          {HUMAN_REACTION_TIME_AVG_MS} мс")
        print(f"  Эталон макс.:            {HUMAN_REACTION_TIME_MAX_MS} мс")
        print(
            f"  Относительная произв.:   {self._metrics.relative_performance:.2f}x"
        )

        relative = self._metrics.relative_performance
        if relative >= 1.0:
            comparison = "быстрее человека"
        elif relative >= 0.7:
            comparison = "как человек"
        else:
            comparison = "медленнее человека"
        print(f"  Сравнение:               {comparison}")

        print(f"\n  [ИТОГОВАЯ ОЦЕНКА]")
        print(
            f"  Комплексная оценка:      {self._metrics.reaction_score:.0f}/100"
        )
        print(f"  Оценка:                  {self._metrics.performance_grade}")

        print("\n" + "=" * 60 + "\n")


def create_reaction_time_tracker(
    fps: int = DEFAULT_FPS,
) -> ReactionTimeTracker:
    """
    Фабричная функция для создания трекера времени реакции.

    Args:
        fps: Частота кадров в секунду

    Returns:
        ReactionTimeTracker: Настроенный трекер
    """
    return ReactionTimeTracker(fps=fps)
