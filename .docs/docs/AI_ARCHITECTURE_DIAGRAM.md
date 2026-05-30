# Диаграмма архитектуры AI-системы

```mermaid
classDiagram
    class AIPlayer {
        -trajectory_predictor: TrajectoryPredictor | AsyncTrajectoryPredictor
        -position_optimizer: PositionOptimizer
        -learning_system: LazyLearningSystem
        -performance_logger: PerformanceLogger
        -performance_monitor: PerformanceMonitor
        -current_game_state: GameState
        -targeting_system: TargetingSystem
        -loop_prevention_system: Dict
        -smoothness_system: Dict
        -separation_zone_tracker: SeparationZoneTracker
        -reaction_time_tracker: ReactionTimeTracker
        -target_selector: TargetSelector
        -position_calculator: PositionCalculator
        -zone_handler: ZoneHandler
        -target_tracker: TargetTracker
        -is_active: bool
        -empty_bounce_tracker: Dict
        +get_optimal_paddle_position(): float
        +get_adjusted_paddle_speed(base_speed): int
        +on_ball_lost()
        +_apply_movement_strategy(current_x, optimal_x, paddle_speed): int
        +_log_paddle_movement(from_x, to_x, reason, confidence)
        +learn_from_result(action_result)
        +update_game_state(ball, paddle, bricks, score, start_time)
    }

    class AIPlayerInitMixin {
        +_setup_logging()
        +_validate_dimensions(w, h)
        +_get_env_bool(name, default)
        +_cleanup_old_logs()
    }

    class AIPlayerStateMixin {
        +update_game_state(ball, paddle, bricks, score, start_time)
        +_invalidate_trajectory_cache()
        +_should_skip_heavy_calculations(): bool
        +_should_skip_calculation(): bool
        +_get_current_trajectory_prediction()
    }

    class AIPlayerTargetingMixin {
        +_update_brick_map()
        +_update_visible_targets()
        +_find_best_target_brick(): Dict
        +_find_best_target_for_few_bricks(): Dict
        +_calculate_optimal_offset(): float
        +_adjust_offset_from_history(): float
        +record_hit_result()
    }

    class AIPlayerTargetCalculationMixin {
        +_calculate_target_position(landing_x, ball_y, zones): float
        +_calculate_precision_position(): float
        +_calculate_position_with_target_brick(brick): float
        +_ensure_safe_paddle_position(pos): float
        +_calculate_fallback_position(): float
    }

    class AIPlayerLoopPreventionMixin {
        +_detect_loop_pattern(): bool
        +_change_strategy_if_looping(): bool
        +_apply_alternative_strategy(optimal_position): int
        +_update_loop_tracking(movement, current_x, optimal_x)
        +_update_smoothness_tracking(movement, current_x, optimal_x)
        +_detect_jitter(): bool
        +_calculate_smooth_movement(current_x, target_x): int
    }

    class AIPlayerMovementMixin {
        +move_paddle_towards(current_x, paddle_speed): int
        +calculate_adaptive_paddle_speed(current_x, optimal_x, ball_speed): int
    }

    class AIPlayerMovementCorePart1Mixin {
        +_apply_movement_strategy_part1(current_x, optimal_x, paddle_speed)
        +_apply_movement_strategy_part2(current_x, optimal_x, paddle_speed, ...)
        +_apply_movement_strategy_part3(current_x, optimal_x, paddle_speed, ...)
    }

    class AIPlayerFallbackMixin {
        +_fallback_movement(current_x): int
        +_is_time_pressure(): bool
        +_calculate_decision_confidence(): float
    }

    class AIPlayerLearningMixin {
        +learn_from_result(action_result)
        +_update_performance_metrics()
        +on_game_end(result)
    }

    class AIPlayerMetricsMixin {
        +_print_ml_system_metrics()
        +_save_session_metrics()
        +_print_learning_progress_comparison()
    }

    class AIPlayerResetMixin {
        +reset_learning()
        +reset_for_testing()
        +save_learning_data()
        +load_learning_data()
    }

    class TrajectoryPredictor {
        -screen_width: int
        -screen_height: int
        -gravity: float
        -cache: TrajectoryCache
        +predict_trajectory(game_state, max_points): List[Point]
        +predict_paddle_intersection(game_state, paddle_y): Optional[Point]
        +predict_after_bounce_trajectory(game_state, bounce_point, bounce_x): List[Point]
        +get_optimized_trajectory(game_state, max_relevant_points): List[Point]
        +get_adaptive_trajectory(game_state, ball_y, paddle_y): List[Point]
        +clear_cache()
        +visualize_trajectory(screen, trajectory, color)
        +_adapt_max_points(game_state, max_points): int
        +_full_trajectory_simulation(game_state, paddle_y): Optional[Point]
        +_calculate_bounce_velocity_x(game_state, bounce_x): float
    }

    class AsyncTrajectoryPredictor {
        -predictor: TrajectoryPredictor
        -executor: ThreadPoolExecutor
        +predict_trajectory_async(game_state, max_points): Future
        +predict_paddle_intersection_async(game_state, paddle_y): Future
        +predict_after_bounce_trajectory_async(game_state, bounce_point, bounce_x): Future
        +predict_trajectory_sync(game_state, max_points): List[Point]
        +shutdown()
        +clear_cache()
    }

    class PositionOptimizer {
        -screen_width: int
        -screen_height: int
        +calculate_optimal_position(landing_x, game_state): float
        +optimize_position(landing_x, game_state): float
        +calculate_paddle_movement(current_x, target_x, paddle_speed): int
        +get_target_position(): float
        +adjust_position_for_boundaries(position, paddle_width, boundary_offset): float
    }

    class PositioningMainMixin {
        +_predict_exact_landing_position(): float
        +_calculate_precise_position_for_few_bricks(): float
        +_handle_ceiling_bounce_positioning(): int
    }

    class PositioningOptimizationMixin {
        +_force_target_brick_from_coordinates(): float
        +_calculate_position_for_max_destruction(): float
    }

    class LearningSystem {
        -model_data: dict
        -model_path: str
        -learning_data: dict
        -model_lock: threading.RLock
        +update_strategy(action_result)
        +save_model()
        +load_model()
        +cluster_trajectories(n_clusters): List[Dict]
        +generate_behavior_prompt(current_situation): str
        +get_strategy_recommendation(current_situation): Dict
        +predict_success_probability(action_plan): float
        +get_adaptive_paddle_speed(ball_speed, distance): float
        +get_learning_progress(): Dict
        +_reinforce_successful_strategy(action_result)
        +_penalize_failed_strategy(action_result)
        +_determine_strategy_type(action_result): str
        +_update_position_preferences(state_before, state_after, success)
        +_analyze_trajectory_pattern(trajectory_data, success)
        +_update_success_factors(action_result)
        +_update_learning_stats(success)
        +_train_success_prediction_model()
        +_calculate_cluster_diversity(clusters): float
    }

    class LazyLearningSystem {
        -_instance: LearningSystem
        -_initialized: bool
        +get_instance(model_path): LearningSystem
        +reset_instance()
        +is_initialized(): bool
        +__getattr__(name): Any
    }

    class PerformanceLogger {
        -session_id: str
        -session_data: dict
        -enable_session_logging: bool
        -actions_log: List[Dict]
        -game_results: List[Dict]
        -logs_dir: str
        +log_action(action_data)
        +log_game_start(game_state)
        +log_game_end(game_state, success, final_score)
        +log_paddle_movement(from_x, to_x, reason, confidence)
        +log_ball_paddle_positions(ball_x, ball_y, vel_x, vel_y, paddle_x, paddle_y, pw, ph, event_type)
        +log_trajectory_prediction(predicted_trajectory, actual_result)
        +log_decision_making(reason, options, chosen, confidence)
        +log_performance_metrics(metrics)
        +save_session_log()
        +save_game_result(game_result)
        +_generate_session_id(): str
        +_cleanup_old_session_logs()
    }

    class PerformanceMonitor {
        +record_metric(name, value, category)
        +measure_time(name)
        +record_cache_hit()
        +record_cache_miss()
        +update_cache_size(size)
        +get_statistics(): Dict
        +get_cache_hit_rate(): float
        +reset()
        +get_summary(): Dict
    }

    class TargetingSystem {
        +target_brick: Optional[Any]
        +optimal_offset: float
        +successful_hits: List[Dict]
        +brick_map: Dict
        +brick_coordinates: List[Dict]
        +visible_targets: List[Dict]
        +hit_patterns: Dict
        +trajectory_targets: List
        +recent_target_positions: List
        +reset()
    }

    class SeparationZoneTracker {
        +ball_entered_separation_zone: bool
        +target_position_set: bool
        +target_position: Optional[float]
        +separation_zone_start: int
        +paddle_zone_start: int
        +paddle_moved_after_set: bool
        +paddle_reached_target: bool
        +reset()
    }

    class ReactionTimeTracker {
        +on_ball_lost()
        +on_bounce()
        +get_reaction_metrics(): Dict
    }

    class TargetSelector {
        +select_target(game_state, targeting_system): Optional[Dict]
        +_evaluate_brick_priority(brick): float
        +_filter_reachable_bricks(bricks, landing_x): List
    }

    class PositionCalculator {
        +calculate_paddle_position(target_brick, landing_x): float
        +_calculate_bounce_angle(target_brick, landing_x): float
    }

    class ZoneHandler {
        +handle_separation_zone(ball_y, ball_vel_y): Optional[float]
        +handle_bricks_zone(ball_y): bool
        +handle_upward_movement(ball_vel_y): bool
    }

    class GameState {
        +ball_position: Point
        +ball_velocity: Point
        +ball_speed: int
        +paddle_position: Point
        +paddle_width: int
        +remaining_bricks: List
        +game_score: int
        +game_time: int
    }

    AIPlayer --> TrajectoryPredictor
    AIPlayer --> AsyncTrajectoryPredictor
    AIPlayer --> PositionOptimizer
    AIPlayer --> LazyLearningSystem
    AIPlayer --> PerformanceLogger
    AIPlayer --> PerformanceMonitor
    AIPlayer --> GameState
    AIPlayer --> TargetingSystem
    AIPlayer --> SeparationZoneTracker
    AIPlayer --> ReactionTimeTracker
    AIPlayer --> TargetSelector
    AIPlayer --> PositionCalculator
    AIPlayer --> ZoneHandler
    LazyLearningSystem --> LearningSystem
    PositionOptimizer --> GameState
    TrajectoryPredictor --> GameState
    AsyncTrajectoryPredictor --> TrajectoryPredictor
    TargetSelector --> TargetingSystem
    TargetSelector --> TrajectoryPredictor
    PositionCalculator --> TargetingSystem
    PositionCalculator --> TrajectoryPredictor
    ZoneHandler --> SeparationZoneTracker
    ZoneHandler --> ReactionTimeTracker
    PerformanceLogger --> GameState
```

## Поток данных в системе

```mermaid
flowchart TD
    A[Обновление состояния игры] --> B[AIPlayer.update_game_state]
    B --> C[_update_brick_map]
    B --> D[_update_visible_targets]
    C --> E[TrajectoryPredictor.predict_trajectory]
    D --> E

    E --> F[Расчёт траектории падения]
    F --> G[TrajectoryPredictor.predict_paddle_intersection]
    
    G --> G1{Выбор стратегии расчёта}
    G1 -->|≤1 кубик| G2[Полная симуляция с кирпичами]
    G1 -->|Быстрый мяч + много кубиков| G3[Ultra-fast расчёт]
    G1 -->|Средняя скорость| G4[Simple расчёт]
    G1 -->|Остальные случаи| G2
    G2 --> H
    G3 --> H
    G4 --> H

    H --> I[PositionOptimizer.calculate_optimal_position]
    I --> J{Мяч у потолка ball_y < 30?}
    J -->|Да| K[ceiling_bounce_handler.handle_ceiling_bounce]
    J -->|Нет| L[_predict_exact_landing_position]

    L --> M[get_optimal_paddle_position]
    M --> N[TargetSelector.select_target]
    N --> O[PositionCalculator.calculate_paddle_position]
    O --> P[PositioningMainMixin or PositioningOptimizationMixin]

    P --> Q[Проверка зацикливания _detect_loop_pattern]
    Q --> R{Зацикливание?}
    R -->|Да| S[Смена стратегии с кулдауном]
    R -->|Нет| T[Применение текущей стратегии]
    S --> U[_apply_alternative_strategy или emergency exit]
    T --> U

    K --> U
    U --> V[ZoneHandler — обработка зон]

    V --> W[_apply_movement_strategy]
    W --> X[move_paddle_towards]

    X --> Y[Движение платформы]
    Y --> Z[Отскок мяча от платформы]
    Z --> AA[_update_loop_tracking]

    AA --> BB[Оценка результата]
    BB --> CC[on_ball_lost при промахе]
    BB --> DD[learn_from_result]
    DD --> EE[LearningSystem.update_strategy]
    EE --> FF[PerformanceLogger.log_action]
    FF --> GG[ReactionTimeTracker.on_bounce]

    GG --> HH{Игра завершена?}
    HH -->|Нет| A
    HH -->|Да| II[PerformanceLogger.log_game_end]
    II --> JJ[PerformanceLogger.save_game_result]
    JJ --> KK[Сброс статистики игры]
```

## Алгоритм принятия решений

```mermaid
flowchart TD
    A[update_game_state] --> B[TrajectoryPredictor.predict_paddle_intersection]
    B --> C{Выбор стратегии расчёта}
    C -->|Ультрабыстрый| D[calculate_ultra_fast_intersection]
    C -->|Простой| E[calculate_simple_intersection]
    C -->|Полный| F[_full_trajectory_simulation с кирпичами]

    D --> G[PositionOptimizer.calculate_optimal_position]
    E --> G
    F --> G

    G --> H{Мяч у потолка?}
    H -->|Да| I[handle_ceiling_bounce — спецлогика]
    H -->|Нет| J[_predict_exact_landing_position]

    J --> K[get_optimal_paddle_position]
    K --> L[TargetSelector.select_target]
    L --> M[_calculate_target_position]

    M --> N{Мало кубиков ≤10?}
    N -->|Да| O[Точное прицеливание few_bricks_optimizer]
    N -->|Нет| P{≤15 кубиков?}
    P -->|Да| Q[Тест 9 углов для макс. разрушений]
    P -->|Нет| R[Стандартный выбор цели]

    O --> S[PositionCalculator.calculate_paddle_position]
    Q --> S
    R --> S

    S --> T[ZoneHandler.handle_separation_zone]
    T --> U[_apply_movement_strategy (3-этапный)]
    U --> V[move_paddle_towards]

    H --> V
    V --> W[Отскок мяча]
    W --> X[ReactionTimeTracker]
    X --> Y[Обновление обучения и статистики]
    Y --> Z[Следующий кадр]
```

## Физическая модель траектории

Система предсказания траектории использует **velocity-based симуляцию** (без гравитации и угловых расчётов):

```
x(t+1) = x(t) + vx
y(t+1) = y(t) + vy

Отскок от стен:
  при x <= 0 или x >= screen_width: vx = -vx
  при y <= 0: vy = -vy

Отскок от платформы:
  offset = (bounce_x - paddle_center) / (paddle_width / 2)
  offset = clamp(-0.88, 0.88)
  new_vx = int(offset * ball_speed)
  min_vx = max(2, ball_speed // 2)
  if abs(new_vx) < min_vx: new_vx = sign * min_vx
  new_vx = clamp(-ball_speed, ball_speed)
  new_vy = -ball_speed   # всегда полная скорость вверх
```

### Три стратегии расчёта точки пересечения:
- **Полная симуляция** (500 шагов) — с учётом отскоков от кирпичей, используется когда ≤1 кубик или в сложных случаях
- **Simple** — линейная проекция со стенами, без кирпичей (ball_speed ≥ 40, кубиков ≥ 10, ball_y < 300)
- **Ultra-fast** — максимально быстрый расчёт (ball_speed ≥ 50, кубиков ≥ 15, ball_y < 250)

## Актуальное состояние системы

Диаграмма соответствует текущей реализации кода (v5.x):

### Основные компоненты:
- ✅ **AIPlayer** — координатор, построен на 18+ миксинах
- ✅ **TrajectoryPredictor** — предсказание траекторий с тремя стратегиями расчёта + кэширование
- ✅ **AsyncTrajectoryPredictor** — асинхронное предсказание в ThreadPoolExecutor
- ✅ **PositionOptimizer** — passthrough-оптимизатор (возвращает landing_x как есть)
- ✅ **PositioningMainMixin / PositioningOptimizationMixin** — реальная логика прицеливания
- ✅ **LearningSystem** — система машинного обучения (KMeans, RandomForest) с ленивой загрузкой
- ✅ **LazyLearningSystem** — обёртка для отложенной инициализации LearningSystem
- ✅ **PerformanceLogger** — асинхронное логирование всех действий и метрик
- ✅ **PerformanceMonitor** — мониторинг производительности (время кадров, кэш, метрики)
- ✅ **TargetingSystem** — dataclass-система прицельного отбивания с картой кубиков
- ✅ **TargetSelector / PositionCalculator** — выбор целей и расчёт позиций
- ✅ **ZoneHandler / SeparationZoneTracker** — обработка зон разделения
- ✅ **ReactionTimeTracker** — отслеживание времени реакции платформы

### Ключевые принципы:
- **Модульность через миксины** — каждый аспект поведения в отдельном классе-миксине
- **Ленивая загрузка** — LearningSystem грузится только при первом обращении
- **Три стратегии расчёта траектории** — ultra-fast, simple, полная симуляция
- **Отсутствие гравитации** — симуляция velocity-based (классический Арканоид)
- **Асинхронное логирование** — QueueHandler + QueueListener в отдельном потоке
- **Кэширование** — TrajectoryCache с ключами по состоянию мяча
- **Предотвращение зацикливания** — детекция паттернов + emergency exit с удержанием
- **Жёсткие штрафы** — при пропуске мяча вес стратегии обнуляется (hard penalty)
- **Адаптивная скорость платформы** — мультипликатор 0.5-10.0 на основе обучения
