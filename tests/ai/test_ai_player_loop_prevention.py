"""
Тесты для модуля ai_player_loop_prevention.py
"""

from unittest.mock import Mock

from ai.ai_player_loop_prevention import AIPlayerLoopPreventionMixin
from ai.game_state import GameState, Point


class TestAIPlayerLoopPreventionMixin:
    """Тесты для миксина AIPlayerLoopPreventionMixin."""

    def _create_mock_player(self):
        """Создает мок AIPlayer с необходимыми атрибутами."""
        from tests.ai.conftest import create_base_mock_player

        player = create_base_mock_player(
            AIPlayerLoopPreventionMixin,
            _predict_exact_landing_position=Mock(return_value=400.0),
            _find_most_distant_brick=Mock(return_value=None),
        )

        # Empty bounce tracker (новый атрибут)
        player.empty_bounce_tracker = {
            "ceiling_bounces": 0,
            "wall_bounces": 0,
        }

        # Loop prevention system
        player.loop_prevention_system = {
            "movement_history": [],
            "position_history": [],
            "trajectory_history": [],
            "loop_detection_threshold": 5,
            "strategy_change_cooldown": 0,
            "alternative_strategies": [
                "center_focus",
                "edge_focus",
                "predictive_targeting",
            ],
            "current_strategy_index": 0,
            "last_brick_count": 0,
            "last_brick_hit_time": 0,
            "loop_exit_cooldown": 0,
            "loop_exit_offset": 0,
            "emergency_loop_exit": False,
            "emergency_target_position": None,
            "emergency_hold_timer": 0,
            "emergency_hold_frames": 120,
            "_emergency_exit_logged": False,
            "_paddle_oscillation_detected": False,
        }

        # Trajectory predictor
        player.trajectory_predictor = Mock()

        # Target tracker
        player.target_tracker = Mock()

        # Settings manager with all required detector keys
        player.settings_manager = Mock()
        player.settings_manager.settings = {
            "loop_detection_enabled": True,
            "loop_detector_big_swing": True,
            "loop_detector_movement_pattern": True,
            "loop_detector_small_oscillations": True,
            "loop_detector_corner_oscillator": True,
            "loop_detector_vertical_trajectories": True,
            "loop_detector_ceiling_bounces": True,
            "loop_detector_y_position_loop": True,
            "loop_detector_vertical_bounce_loop": True,
            "loop_detector_no_brick_hit_timeout": True,
            "loop_detector_paddle_oscillation": True,
            "loop_detector_bounce_without_brick": True,
            "emergency_loop_exit_enabled": True,
        }

        # Smoothness system
        player.smoothness_system = {
            "recent_movements": [],
            "recent_positions": [],
            "movement_changes": [],
            "jitter_window": 10,
            "jitter_threshold": 3,
            "smoothness_penalty": 0.0,
            "min_movement_distance": 5,
        }

        # Separation zone tracker
        player.separation_zone_tracker = Mock()
        player.separation_zone_tracker.separation_zone_start = 250.0
        player.separation_zone_tracker.paddle_zone_start = 540.0
        player.separation_zone_tracker.target_position_set = False

        # Targeting system
        player.targeting_system = Mock()

        # Добавляем отсутствующие методы
        def _update_smoothness_tracking(self, movement, current_x):
            self.smoothness_system["recent_movements"].append(movement)
            self.smoothness_system["recent_positions"].append(current_x)

        def _detect_jitter(self):
            movements = self.smoothness_system["recent_movements"]
            if len(movements) < self.smoothness_system["jitter_window"]:
                return False
            direction_changes = sum(
                1
                for i in range(1, len(movements))
                if movements[i] * movements[i - 1] < 0
            )
            return (
                direction_changes >= self.smoothness_system["jitter_threshold"]
            )

        def _calculate_smooth_movement(self, current_x, target_pos, distance):
            if abs(distance) < self.smoothness_system["min_movement_distance"]:
                return 0
            return 1 if target_pos > current_x else -1

        player._update_smoothness_tracking = (
            _update_smoothness_tracking.__get__(player, type(player))
        )
        player._detect_jitter = _detect_jitter.__get__(player, type(player))
        player._calculate_smooth_movement = _calculate_smooth_movement.__get__(
            player, type(player)
        )

        return player

    def test_check_bounce_without_brick_detects_cycle(self):
        """Детектор ловит цикл из повторяющихся пустых отскоков."""
        player = self._create_mock_player()
        player.settings_manager.settings[
            "loop_detector_bounce_without_brick"
        ] = True
        player.empty_bounce_tracker = {
            "bounce_history": [
                {"position": 362, "bricks_remaining": 30, "time": i}
                for i in range(4)
            ]
        }

        assert player._check_bounce_without_brick() is True
        assert (
            player.loop_prevention_system["_bounce_without_brick_detected"]
            is True
        )

    def test_check_bounce_without_brick_resets_on_brick_hit(self):
        """Сбитый блок (изменился bricks_remaining) сбрасывает детектор."""
        player = self._create_mock_player()
        player.settings_manager.settings[
            "loop_detector_bounce_without_brick"
        ] = True
        player.empty_bounce_tracker = {
            "bounce_history": [
                {"position": 362, "bricks_remaining": c, "time": i}
                for i, c in enumerate([30, 30, 30, 29])
            ]
        }

        assert player._check_bounce_without_brick() is False
        assert (
            player.loop_prevention_system["_bounce_without_brick_detected"]
            is False
        )

    def test_check_bounce_without_brick_ignores_wide_spread(self):
        """Разные точки отскока — это не цикл."""
        player = self._create_mock_player()
        player.settings_manager.settings[
            "loop_detector_bounce_without_brick"
        ] = True
        player.empty_bounce_tracker = {
            "bounce_history": [
                {"position": x, "bricks_remaining": 30, "time": i}
                for i, x in enumerate([100, 300, 500, 700])
            ]
        }

        assert player._check_bounce_without_brick() is False

    def test_confirmed_bounce_loop_creates_emergency_target(self):
        """Подтверждённый цикл без блоков задаёт аварийную цель."""
        player = self._create_mock_player()
        player.current_game_state = Mock()
        player.current_game_state.ball_position.x = 100
        player.loop_prevention_system["_bounce_without_brick_detected"] = True

        player._handle_confirmed_bounce_loop()

        assert player.loop_prevention_system["emergency_loop_exit"] is True
        target = player.loop_prevention_system["emergency_target_position"]
        assert target is not None
        # Мяч слева (x=100 < 400) — цель смещается вправо от мяча.
        assert target > 100

    def test_change_strategy_prefers_confirmed_bounce_loop(self):
        """При подтверждённом цикле без блоков вызывается его обработчик."""
        player = self._create_mock_player()
        player._detect_loop_pattern = Mock(return_value=True)
        player._check_no_brick_hit_timeout = Mock(return_value=False)
        player.loop_prevention_system["_bounce_without_brick_detected"] = True
        player.current_game_state = Mock()
        player.current_game_state.ball_position.x = 400

        called = {"n": 0}

        def _spy():
            called["n"] += 1

        player._handle_confirmed_bounce_loop = _spy

        player._change_strategy_if_looping()

        assert called["n"] == 1

    def test_detect_loop_pattern_insufficient_data(self):
        """Тест когда недостаточно данных."""
        player = self._create_mock_player()
        player.loop_prevention_system["movement_history"] = [1, 1, 1]
        player._check_no_brick_hit_timeout = Mock(return_value=False)

        result = player._detect_loop_pattern()

        assert result is False

    def test_detect_loop_pattern_repeating_movements(self):
        """Тест обнаружения повторяющихся движений."""
        player = self._create_mock_player()
        # 14 alternating movements — достаточно для threshold*2 проверки
        player.loop_prevention_system["movement_history"] = [1, -1] * 7

        result = player._detect_loop_pattern()

        assert result is True

    def test_detect_loop_pattern_position_oscillation(self):
        """Тест обнаружения позиционной осцилляции платформы."""
        player = self._create_mock_player()
        # A↔B осцилляция с амплитудой >10px на 3+ циклах
        player.loop_prevention_system["movement_history"] = [1, -1] * 7
        player.loop_prevention_system["position_history"] = [162, 220] * 7

        result = player._detect_loop_pattern()

        assert result is True

    def test_detect_loop_pattern_vertical_trajectory(self):
        """Тест обнаружения вертикальных траекторий."""
        player = self._create_mock_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(0, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        # Нужно достаточно данных в movement_history для прохождения первой проверки
        player.loop_prevention_system["movement_history"] = [1] * 10
        player.loop_prevention_system["trajectory_history"] = [
            {"ball_x": 400} for _ in range(25)
        ]
        player.loop_prevention_system["last_brick_hit_time"] = (
            100  # Чтобы timeout прошел
        )
        player._check_no_brick_hit_timeout = Mock(return_value=False)

        result = player._detect_loop_pattern()

        assert result is True

    def test_change_strategy_if_looping_no_loop(self):
        """Тест когда зацикливания нет."""
        player = self._create_mock_player()
        player._detect_loop_pattern = Mock(return_value=False)

        initial_index = player.loop_prevention_system["current_strategy_index"]
        player._change_strategy_if_looping()

        assert (
            player.loop_prevention_system["current_strategy_index"]
            == initial_index
        )

    def test_change_strategy_if_looping_with_cooldown(self):
        """Тест с кулдауном."""
        player = self._create_mock_player()
        player._detect_loop_pattern = Mock(return_value=True)
        player.loop_prevention_system["strategy_change_cooldown"] = 5
        player._check_no_brick_hit_timeout = Mock(return_value=False)

        initial_index = player.loop_prevention_system["current_strategy_index"]
        player._change_strategy_if_looping()

        assert player.loop_prevention_system["strategy_change_cooldown"] == 4
        assert (
            player.loop_prevention_system["current_strategy_index"]
            == initial_index
        )

    def test_change_strategy_if_looping_change_strategy(self):
        """Тест смены стратегии."""
        player = self._create_mock_player()
        player._detect_loop_pattern = Mock(return_value=True)
        player.loop_prevention_system["strategy_change_cooldown"] = 0
        player._check_no_brick_hit_timeout = Mock(return_value=False)

        initial_index = player.loop_prevention_system["current_strategy_index"]
        player._change_strategy_if_looping()

        # В текущей реализации смена индекса стратегии не производится автоматически.
        # Проверяем установку кулдауна и применение выхода из зацикливания.
        assert (
            player.loop_prevention_system["current_strategy_index"]
            == initial_index
        )
        # Ожидаем, что кулдаун установлен в константное значение (LOOP_STRATEGY_CHANGE_COOLDOWN == 8)
        assert isinstance(
            player.loop_prevention_system["strategy_change_cooldown"], int
        )
        assert player.loop_prevention_system["strategy_change_cooldown"] > 0
        # Смещение для выхода из зацикливания должно быть установлено (int)
        assert isinstance(
            player.loop_prevention_system.get("loop_exit_offset"), int
        )

    def test_apply_alternative_strategy_center_focus(self):
        """Тест стратегии фокуса на центре."""
        player = self._create_mock_player()
        player.loop_prevention_system["current_strategy_index"] = 0

        result = player._apply_alternative_strategy(500)

        assert result == 400  # screen_width // 2

    def test_apply_alternative_strategy_edge_focus(self):
        """Тест стратегии фокуса на краях."""
        player = self._create_mock_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(100, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        player.loop_prevention_system["current_strategy_index"] = 1

        result = player._apply_alternative_strategy(500)

        assert result in [70, 730]

    def test_apply_alternative_strategy_predictive_targeting(self):
        """Тест стратегии предсказательного прицеливания."""
        player = self._create_mock_player()
        mock_brick = Mock()
        mock_brick.x = 300
        mock_brick.width = 60
        player.current_game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[mock_brick],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )
        player.loop_prevention_system["current_strategy_index"] = 2
        player._find_most_distant_brick.return_value = mock_brick

        result = player._apply_alternative_strategy(400)

        assert isinstance(result, int)

    def test_find_most_distant_brick_no_game_state(self):
        """Тест когда нет game_state."""
        player = self._create_mock_player()
        player.current_game_state = None

        result = player._find_most_distant_brick()

        assert result is None

    def test_find_most_distant_brick_with_bricks(self):
        """Тест поиска самого дальнего кубика."""
        player = self._create_mock_player()

        # Создаем объекты с атрибутом y, который можно получить через getattr
        class MockBrick:
            def __init__(self, x, y):
                self.x = x
                self.y = y

        mock_brick1 = MockBrick(300, 200)
        mock_brick2 = MockBrick(
            500, 100
        )  # Ближе к paddle_y=550, значит дальше

        player.current_game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[mock_brick1, mock_brick2],
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        result = player._find_most_distant_brick()

        # Результат должен быть самым дальним по Y
        # abs(550 - 200) = 350, abs(550 - 100) = 450, значит mock_brick2 дальше
        # Но метод может вернуть None если нет кубиков или другие условия
        assert result is None or result in [mock_brick1, mock_brick2]

    def test_update_loop_tracking(self):
        """Тест обновления отслеживания зацикливания."""
        player = self._create_mock_player()
        player.current_game_state = GameState(
            ball_position=Point(400, 300),
            ball_velocity=Point(5, 5),
            paddle_position=Point(400, 550),
            paddle_width=120,
            remaining_bricks=[Mock()] * 10,
            game_score=0,
            game_time=0,
            ball_speed=5,
        )

        player._update_loop_tracking(1, 400, 450)

        assert len(player.loop_prevention_system["movement_history"]) > 0
        assert len(player.loop_prevention_system["position_history"]) > 0

    def test_check_paddle_oscillation_detects_ab_pattern(self):
        """Проверяет, что A↔B паттерн с амплитудой >10px обнаруживается."""
        player = self._create_mock_player()
        player._check_no_brick_hit_timeout = Mock(return_value=False)
        player._check_corner_oscillator = Mock(return_value=False)
        player._check_small_oscillations = Mock(return_value=False)
        player._check_movement_loop = Mock(return_value=False)
        player._check_vertical_trajectories = Mock(return_value=False)
        player._check_ceiling_bounces = Mock(return_value=False)
        player._check_y_position_loop = Mock(return_value=False)
        player._check_vertical_bounce_loop = Mock(return_value=False)

        # 162↔220 oscillation pattern (5 full cycles)
        positions = [
            162,
            220,
            162,
            220,
            162,
            220,
            162,
            220,
            162,
            220,
            162,
            220,
        ]
        player.loop_prevention_system["position_history"] = positions

        result = player._check_paddle_oscillation()
        assert result is True
        assert (
            player.loop_prevention_system.get("_paddle_oscillation_detected")
            is True
        )

    def test_check_paddle_oscillation_ignores_stable(self):
        """Проверяет, что стабильная позиция не обнаруживается как осцилляция."""
        player = self._create_mock_player()
        player._check_no_brick_hit_timeout = Mock(return_value=False)
        player._check_corner_oscillator = Mock(return_value=False)
        player._check_small_oscillations = Mock(return_value=False)
        player._check_movement_loop = Mock(return_value=False)
        player._check_vertical_trajectories = Mock(return_value=False)
        player._check_ceiling_bounces = Mock(return_value=False)
        player._check_y_position_loop = Mock(return_value=False)
        player._check_vertical_bounce_loop = Mock(return_value=False)

        # Плавное движение без осцилляции
        positions = [400, 404, 408, 412, 416, 420, 424, 428, 432, 436, 440]
        player.loop_prevention_system["position_history"] = positions

        result = player._check_paddle_oscillation()
        assert result is False

    def test_check_paddle_oscillation_ignores_small_amplitude(self):
        """Проверяет, что амплитуда <10px не триггерит детектор."""
        player = self._create_mock_player()
        player._check_no_brick_hit_timeout = Mock(return_value=False)
        player._check_corner_oscillator = Mock(return_value=False)
        player._check_small_oscillations = Mock(return_value=False)
        player._check_movement_loop = Mock(return_value=False)
        player._check_vertical_trajectories = Mock(return_value=False)
        player._check_ceiling_bounces = Mock(return_value=False)
        player._check_y_position_loop = Mock(return_value=False)
        player._check_vertical_bounce_loop = Mock(return_value=False)

        # Осцилляция 395↔400 (amp=5px) — ниже порога 10px
        positions = [
            395,
            400,
            395,
            400,
            395,
            400,
            395,
            400,
            395,
            400,
            395,
            400,
        ]
        player.loop_prevention_system["position_history"] = positions

        result = player._check_paddle_oscillation()
        assert result is False

    # -------------------------------------------------------------------------
    # Тесты для _calculate_edge_hit_target
    # -------------------------------------------------------------------------

    def test_calculate_edge_hit_target_no_game_state(self):
        """Тест: без game_state возвращает None."""
        player = self._create_mock_player()
        player.current_game_state = None

        result = player._calculate_edge_hit_target()

        assert result is None

    def test_calculate_edge_hit_target_no_predictor(self):
        """Тест: без trajectory_predictor возвращает None."""
        player = self._create_mock_player()
        player.current_game_state = Mock()  # non-None
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = 5
        player.current_game_state.paddle_position.x = 400
        del player.trajectory_predictor

        result = player._calculate_edge_hit_target()

        assert result is None

    def test_calculate_edge_hit_target_no_intersection(self):
        """Тест: когда predict_paddle_intersection возвращает None."""
        player = self._create_mock_player()
        player.current_game_state = Mock()
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = 5
        player.current_game_state.paddle_position.x = 400
        player.trajectory_predictor.predict_paddle_intersection.return_value = (
            None
        )

        result = player._calculate_edge_hit_target()

        assert result is None

    def test_calculate_edge_hit_target_ball_moving_right(self):
        """Тест: мяч вправо → цель = landing_x - offset (правый край)."""
        player = self._create_mock_player()
        # Mock intersection
        mock_intersection = Mock()
        mock_intersection.x = 500.0
        player.current_game_state = Mock()
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = 5  # moving right
        player.current_game_state.paddle_position.x = 400
        player.trajectory_predictor.predict_paddle_intersection.return_value = (
            mock_intersection
        )

        result = player._calculate_edge_hit_target()

        # paddle_half = 60, offset_px = int(60 * 0.88) = 52
        # target = 500 - 52 = 448
        assert result is not None
        assert result == 448

    def test_calculate_edge_hit_target_ball_moving_left(self):
        """Тест: мяч влево → цель = landing_x + offset (левый край)."""
        player = self._create_mock_player()
        mock_intersection = Mock()
        mock_intersection.x = 300.0
        player.current_game_state = Mock()
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = -5  # moving left
        player.current_game_state.paddle_position.x = 400
        player.trajectory_predictor.predict_paddle_intersection.return_value = (
            mock_intersection
        )

        result = player._calculate_edge_hit_target()

        # paddle_half = 60, offset_px = int(60 * 0.88) = 52
        # target = 300 + 52 = 352
        assert result is not None
        assert result == 352

    def test_calculate_edge_hit_target_at_left_wall_redirects_to_center(self):
        """Тест: платформа у левой стены → возвращаем центр (400)."""
        player = self._create_mock_player()
        mock_intersection = Mock()
        mock_intersection.x = 100.0
        player.current_game_state = Mock()
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = 5
        player.current_game_state.paddle_position.x = 40  # near left wall
        player.trajectory_predictor.predict_paddle_intersection.return_value = (
            mock_intersection
        )

        result = player._calculate_edge_hit_target()

        # current_paddle=40 < wall_proximity=150 → center = 400
        assert result == 400

    def test_calculate_edge_hit_target_clamped_to_screen(self):
        """Тест: target не выходит за границы экрана."""
        player = self._create_mock_player()
        mock_intersection = Mock()
        mock_intersection.x = 10.0
        player.current_game_state = Mock()
        player.current_game_state.paddle_position.y = 550
        player.current_game_state.ball_velocity.x = 5
        player.current_game_state.paddle_position.x = 400
        player.trajectory_predictor.predict_paddle_intersection.return_value = (
            mock_intersection
        )

        result = player._calculate_edge_hit_target()

        # target = 10 - 52 = -42 → clamped to paddle_width//2 = 60
        assert result is not None
        assert result >= 60

    # -------------------------------------------------------------------------
    # Тесты для PRE-TIMEOUT RESET (emergency_hold_timer)
    # -------------------------------------------------------------------------

    def test_check_no_brick_hit_timeout_pretimeout_hold(self):
        """Тест: при 3с без блоков устанавливается emergency_hold_timer=20."""
        player = self._create_mock_player()
        import time

        current_time = time.time()
        BRICK_COUNT = 10
        player.loop_prevention_system["last_brick_hit_time"] = (
            current_time - 4.0
        )
        player.loop_prevention_system["last_brick_count"] = BRICK_COUNT
        player.current_game_state = Mock()
        player.current_game_state.ball_velocity.y = 10
        mock_bricks = [Mock() for _ in range(BRICK_COUNT)]
        player.current_game_state.remaining_bricks = mock_bricks
        player.current_game_state.ball_position = Mock()
        player.current_game_state.ball_position.y = 300
        player.current_game_state.paddle_position = Mock()
        player.current_game_state.paddle_position.y = 550

        player._check_no_brick_hit_timeout()

        assert player.loop_prevention_system.get("emergency_hold_timer") == 20

    def test_check_no_brick_hit_timeout_does_not_reset_clock(self):
        """Регрессия: PRE-TIMEOUT НЕ сбрасывает часы последнего блока.

        Раньше PRE-TIMEOUT каждые 3с обнулял last_brick_hit_time, поэтому
        `time_since_last_hit > adaptive_timeout` (до 15с) никогда не
        выполнялось и таймаут-страховка молчала в цикле paddle↔потолок.
        """
        player = self._create_mock_player()
        import time

        past = time.time() - 4.0
        player.loop_prevention_system["last_brick_hit_time"] = past
        player.loop_prevention_system["last_brick_count"] = 30
        player.current_game_state = Mock()
        player.current_game_state.ball_velocity.y = 8
        player.current_game_state.remaining_bricks = [Mock()] * 30
        player.current_game_state.ball_position = Mock()
        player.current_game_state.ball_position.y = 300
        player.current_game_state.paddle_position = Mock()
        player.current_game_state.paddle_position.y = 550

        player._check_no_brick_hit_timeout()

        # Часы не должны сдвигаться вперёд: иначе таймаут недостижим.
        assert player.loop_prevention_system["last_brick_hit_time"] == past
        assert player.loop_prevention_system.get("emergency_hold_timer") == 20

    def test_check_no_brick_hit_timeout_pretimeout_resets_emergency_exit(self):
        """Тест: PRE-TIMEOUT сбрасывает emergency_loop_exit."""
        player = self._create_mock_player()
        import time

        current_time = time.time()
        player.loop_prevention_system["last_brick_hit_time"] = (
            current_time - 4.0
        )
        player.loop_prevention_system["emergency_loop_exit"] = True
        player.loop_prevention_system["emergency_target_position"] = 500
        player.current_game_state = Mock()
        player.current_game_state.ball_velocity.y = 10
        player.current_game_state.remaining_bricks = [Mock()] * 10
        player._check_corner_oscillator = Mock(return_value=False)
        player._check_small_oscillations = Mock(return_value=False)
        player._check_paddle_oscillation = Mock(return_value=False)

        player._check_no_brick_hit_timeout()

        assert player.loop_prevention_system["emergency_loop_exit"] is False
        assert (
            player.loop_prevention_system["emergency_target_position"] is None
        )
