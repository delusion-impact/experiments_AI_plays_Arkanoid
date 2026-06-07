"""
Модуль базового трекинга для системы предотвращения зацикливания.
"""

from typing import Any

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import LOOP_POSITION_HISTORY_SIZE
from .loop_prevention_constants import LOOP_TRAJECTORY_HISTORY_SIZE


class AIPlayerLoopTrackingMixin(AIPlayerProtocol):
    """Миксин для базового трекинга и настроек системы зацикливания."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.settings_manager = None

    def set_settings_manager(self, settings_manager) -> None:
        self.settings_manager = settings_manager

    def _get_setting(self, setting_name: str) -> bool:
        if (
            not hasattr(self, "settings_manager")
            or self.settings_manager is None
        ):
            raise RuntimeError(
                f"[FATAL] settings_manager не передан AI-игроку! "
                f"Невозможно прочитать настройку '{setting_name}'. "
                f"Убедитесь, что set_settings_manager() вызван до старта игры."
            )
        try:
            return bool(self.settings_manager.settings[setting_name])
        except KeyError:
            raise KeyError(
                f"[FATAL] Ключ '{setting_name}' отсутствует в settings.json! "
                f"Все loop-детекторы должны быть явно указаны в файле настроек."
            )

    def _update_loop_tracking(
        self,
        movement: int,
        current_x: int,
        optimal_x: int,
    ) -> None:
        import time

        self.loop_prevention_system["movement_history"].append(movement)
        if len(self.loop_prevention_system["movement_history"]) > 20:
            self.loop_prevention_system["movement_history"] = (
                self.loop_prevention_system["movement_history"][-20:]
            )

        self.loop_prevention_system["position_history"].append(current_x)
        if (
            len(self.loop_prevention_system["position_history"])
            > LOOP_POSITION_HISTORY_SIZE
        ):
            self.loop_prevention_system["position_history"] = (
                self.loop_prevention_system["position_history"][
                    -LOOP_POSITION_HISTORY_SIZE:
                ]
            )

        if self.current_game_state:
            trajectory_info = {
                "ball_x": self.current_game_state.ball_position.x,
                "ball_y": self.current_game_state.ball_position.y,
                "optimal_x": optimal_x,
                "timestamp": time.time(),
            }
            self.loop_prevention_system["trajectory_history"].append(
                trajectory_info
            )
            if (
                len(self.loop_prevention_system["trajectory_history"])
                > LOOP_TRAJECTORY_HISTORY_SIZE
            ):
                self.loop_prevention_system["trajectory_history"] = (
                    self.loop_prevention_system["trajectory_history"][
                        -LOOP_TRAJECTORY_HISTORY_SIZE:
                    ]
                )
