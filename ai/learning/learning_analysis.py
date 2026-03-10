"""
Module: learning_analysis
"""

import os
import json
import random
from typing import Dict, List, Optional, Any, Tuple

from pathlib import Path

    def cluster_trajectories(self, n_clusters: int = 5) -> List[Dict[str, Any]]:

        """Кластеризует траектории на основе начальных точек"""

        if not self.learning_data["trajectory_patterns"]:

            return []



        pattern_keys = list(self.learning_data["trajectory_patterns"].keys())

        vectors = []

        for key in pattern_keys:

            try:

                coords = [int(x) for x in key.split("_")]

                # Дополняем до 6 элементов нулями или усекаем

                while len(coords) < 6:

                    coords.append(0)

                vectors.append(coords[:6])

            except ValueError:

                # Пропускаем некорректные ключи

                continue



        if len(vectors) < 2:  # Нужно минимум 2 точки для кластеризации

            return []



        if len(vectors) < n_clusters:

            n_clusters = len(vectors)



        if not SKLEARN_AVAILABLE:

            self.logger.warning(

                "sklearn недоступен, пропускаем кластеризацию траекторий"

            )

            return []



        try:

            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")

            clusters = kmeans.fit_predict(vectors)

        except Exception as e:

            self.logger.warning(f"Ошибка кластеризации: {e}")

            return []



        return [

            {"pattern": pattern_keys[i], "cluster": clusters[i]}

            for i in range(len(clusters))

        ]



    def _calculate_cluster_diversity(self, trajectory_clusters: List[Dict]) -> float:

        """Рассчитывает разнообразие кластеров траекторий"""

        if not trajectory_clusters:

            return 0.0



        cluster_counts: Dict[int, int] = {}

        for item in trajectory_clusters:

            cluster = item["cluster"]

            cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1



        total_patterns = len(trajectory_clusters)

        entropy = 0.0



        for count in cluster_counts.values():

            probability = count / total_patterns

            if probability > 0:

                entropy -= probability * math.log2(probability)



        # Нормализуем энтропию (максимальная энтропия = log2(число кластеров))

        max_entropy = math.log2(len(cluster_counts)) if cluster_counts else 1.0

        diversity = entropy / max_entropy if max_entropy > 0 else 0.0



        return diversity



