"""
Initialization mixin for AIPlayer — __init__ and all _init_* methods.
"""

import time
from typing import Any, Dict, List, Optional

from .ai_player_models import SeparationZoneTracker, TargetingSystem
from .ai_player_protocol import AIPlayerProtocol
from .config import AIConfig
from .debug_logger import DebugLogger
from .game_state import GameState, Point
from .lazy_learning_system import LazyLearningSystem
from .positioning.position_optimizer import PositionOptimizer
from .reaction_time_metrics import (
    create_reaction_time_tracker,
    set_tracker_reference,
)
from .strategy import PaddleMovementStrategy, TargetTracker, ZoneHandler
from .targeting import PositionCalculator, TargetSelector
from .trajectory.trajectory_prediction import TrajectoryPredictor
from .utils.loggers import PerformanceLogger


class AIPlayerMainInitMixin(AIPlayerProtocol):
    """Mixin with AIPlayer __init__ and all _init_* methods."""

    def __init__(
        self,
        screen_width: int = 800,
        screen_height: int = 600,
        debug_mode: bool = False,
        trajectory_predictor: Optional[TrajectoryPredictor] = None,
        position_optimizer: Optional[PositionOptimizer] = None,
        learning_system: Any = None,
        performance_logger: Optional[PerformanceLogger] = None,
        use_async_trajectory: bool = False,
        async_max_workers: int = 2,
        use_lazy_learning: bool = True,
        enable_performance_monitoring: bool = True,
    ):
        self._init_basic_state(screen_width, screen_height, debug_mode)
        self._init_components(
            trajectory_predictor, position_optimizer,
            use_async_trajectory, async_max_workers,
        )
        self._init_learning(
            learning_system, performance_logger,
            enable_performance_monitoring,
        )
        self._init_state_and_metrics()
        self._init_loop_prevention_system()
        self._init_smoothness_system()
        self._init_cache_and_metrics()
        self._init_training_parameters()
        self._init_trackers()
        self._init_sub_components()
        self._load_and_reset_metrics()

    def _init_basic_state(
        self,
        screen_width: int,
        screen_height: int,
        debug_mode: bool,
    ) -> None:
        self._validate_dimensions(screen_width, screen_height)
        self.config = AIConfig()
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.debug_mode = bool(debug_mode)
        self._logger = self._setup_logging()

    def _init_components(
        self,
        trajectory_predictor: Optional[TrajectoryPredictor],
        position_optimizer: Optional[PositionOptimizer],
        use_async_trajectory: bool,
        async_max_workers: int,
    ) -> None:
        if trajectory_predictor is None:
            if use_async_trajectory:
                from .async_trajectory_predictor import (
                    AsyncTrajectoryPredictor,
                )

                self.trajectory_predictor = AsyncTrajectoryPredictor(
                    self.screen_width, self.screen_height,
                    max_workers=async_max_workers,
                )
            else:
                self.trajectory_predictor = TrajectoryPredictor(
                    self.screen_width, self.screen_height,
                )
        else:
            self.trajectory_predictor = trajectory_predictor
        self.position_optimizer = (
            position_optimizer
            or PositionOptimizer(
                self.screen_width, self.screen_height,
            )
        )

    def _init_learning(
        self,
        learning_system: Any,
        performance_logger: Optional[PerformanceLogger],
        enable_performance_monitoring: bool,
    ) -> None:
        self.learning_system = LazyLearningSystem()
        if enable_performance_monitoring:
            from .performance_monitor import get_performance_monitor

            self.performance_monitor = get_performance_monitor()
        else:
            self.performance_monitor = None

        enable_session_logging = self._get_env_bool(
            "AI_ENABLE_SESSION_LOGGING", default=True,
        )
        self.performance_logger = (
            performance_logger
            or PerformanceLogger(
                enable_session_logging=enable_session_logging,
            )
        )

    def _init_state_and_metrics(self) -> None:
        self.current_game_state: Optional[GameState] = None
        self.last_paddle_position: Optional[float] = None
        self.last_action_time = time.time()

        self._last_calculation_time = 0.0
        self._calculation_skip_counter = 0
        self._adaptive_calculation_enabled = True
        self._trajectory_stability_counter = 0

        self.performance_metrics: Dict[str, Any] = {
            "game_session_counter": 1,
            "games_played": 0,
            "games_won": 0,
            "total_score": 0,
            "average_accuracy": 0.0,
            "learning_progress": 0.0,
            "best_time_50_bricks": None,
            "best_efficiency": 0.0,
            "current_efficiency": 0.0,
        }

        self.current_game_stats: Dict[str, Any] = {
            "start_time": None,
            "bricks_destroyed": 0,
            "successful_predictions": 0,
            "total_predictions": 0,
            "optimal_moves": 0,
            "total_moves": 0,
        }

        self.is_active = False

    def _init_loop_prevention_system(self) -> None:
        self.targeting_system = TargetingSystem()

        self.loop_prevention_system: Dict[str, Any] = {
            "movement_history": [],
            "position_history": [],
            "trajectory_history": [],
            "loop_detection_threshold":
                self.config.loop_detection_threshold,
            "strategy_change_cooldown": 0,
            "loop_exit_cooldown": 0,
            "loop_exit_offset": 0,
            "emergency_loop_exit": False,
            "emergency_target_position": None,
            "emergency_hold_frames": 120,
            "alternative_strategies": [
                "center_focus",
                "edge_focus",
                "predictive_targeting",
            ],
            "current_strategy_index": 0,
            "last_brick_hit_time": time.time(),
            "last_brick_count": 0,
            "emergency_exit_count": 0,
        }

    def _init_smoothness_system(self) -> None:
        self.smoothness_system: Dict[str, Any] = {
            "recent_movements": [],
            "recent_positions": [],
            "movement_changes": [],
            "jitter_threshold": 3,
            "jitter_window": 8,
            "min_movement_distance":
                self.config.paddle.min_movement_distance,
            "smoothness_penalty": 0.0,
            "consecutive_stops": 0,
        }

        self.paddle_width = self.config.paddle.width
        self._debug_logger = DebugLogger(
            log_interval=self.config.debug_log_interval,
        )

    def _init_cache_and_metrics(self) -> None:
        self._brick_map_cache: Optional[tuple] = None
        self._brick_cache_stats: Dict[str, int] = {
            "hits": 0,
            "misses": 0,
        }
        self._last_paddle_speed_multiplier = 1.0
        self._last_adjusted_paddle_speed: Optional[int] = None
        self.session_metrics: List[Dict[str, Any]] = []
        self.session_counter = 0

    def _init_training_parameters(self) -> None:
        initial_ball_speed = 28
        try:
            from game.game_config import BALL_SPEED_DEFAULT

            initial_ball_speed = BALL_SPEED_DEFAULT
        except ImportError:
            pass

        self.training_parameters: Dict[str, Any] = {
            "ball_speed": initial_ball_speed,
            "paddle_speed_multiplier": 2.0,
            "total_bricks_destroyed": 0,
            "total_time": 0,
            "lives_lost": 0,
            "match_history": [],
        }

    def _init_trackers(self) -> None:
        self.empty_bounce_tracker: Dict[str, Any] = {
            "consecutive_empty_bounces": 0,
            "last_bounce_position": None,
            "last_bounce_time": 0,
            "max_empty_bounces": 3,
            "bounce_history": [],
            "ceiling_bounces": 0,
        }

        self.separation_zone_tracker = SeparationZoneTracker()
        self.reaction_time_tracker = create_reaction_time_tracker()
        set_tracker_reference(self.reaction_time_tracker)

        self._last_ball_position: Optional[Point] = None
        self._last_ball_velocity: Optional[Point] = None
        self._last_target_ball_x: Optional[float] = None

    def _init_sub_components(self) -> None:
        self.target_selector = TargetSelector(
            screen_width=self.screen_width,
            screen_height=self.screen_height,
            config=self.config,
            trajectory_predictor=self.trajectory_predictor,
            targeting_system=self.targeting_system,
        )

        self.position_calculator = PositionCalculator(
            screen_width=self.screen_width,
            screen_height=self.screen_height,
            paddle_width=self.paddle_width,
            config=self.config,
            trajectory_predictor=self.trajectory_predictor,
            targeting_system=self.targeting_system,
        )

        self.zone_handler = ZoneHandler(
            screen_width=self.screen_width,
            screen_height=self.screen_height,
            config=self.config,
            separation_zone_tracker=self.separation_zone_tracker,
            reaction_time_tracker=self.reaction_time_tracker,
            loop_prevention_system=self.loop_prevention_system,
        )

        self.target_tracker = TargetTracker(
            config=self.config,
            separation_zone_tracker=self.separation_zone_tracker,
        )

        self.paddle_movement_strategy: Optional[
            PaddleMovementStrategy
        ] = None

    def _load_and_reset_metrics(self) -> None:
        self._load_performance_metrics()
        self.performance_metrics["game_session_counter"] = 1
        self.performance_metrics["games_played"] = 0
        self.performance_metrics["games_won"] = 0
        self.performance_metrics["total_score"] = 0
        self.performance_metrics["best_efficiency"] = 0.0
        self.performance_metrics["best_time_50_bricks"] = None
