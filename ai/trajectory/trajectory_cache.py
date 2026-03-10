"""
Module: trajectory_cache
"""

from typing import Tuple, Optional, List, Dict, Any

    def clear_cache(self) -> None:

        """Очищает все кэши"""

        self._trajectory_cache.clear()

        self._intersection_cache.clear()

        self._after_bounce_cache.clear()

        # Очищаем порядок доступа

        self._cache_access_order = {

            "trajectory": [],

            "intersection": [],

            "after_bounce": [],

        }




    def get_optimized_trajectory(

        self, game_state: GameState, max_relevant_points: int = 40

    ) -> List[Point]:

        """

        Получает оптимизированную траекторию, используя только нужные точки.

        Это позволяет использовать полную траекторию из кэша, но возвращать только

        релевантные точки для текущей ситуации.



        Args:

            game_state: Текущее состояние игры

            max_relevant_points: Максимальное количество релевантных точек для возврата



        Returns:

            Список точек траектории (оптимизированный)

        """

        # Получаем полную траекторию (использует кэш)

        full_trajectory = self.predict_trajectory(game_state)



        # Если траектория короче запрошенного количества, возвращаем всю

        if len(full_trajectory) <= max_relevant_points:

            return full_trajectory



        # Возвращаем первые N точек (наиболее релевантные для ближайшего будущего)

        return full_trajectory[:max_relevant_points]



