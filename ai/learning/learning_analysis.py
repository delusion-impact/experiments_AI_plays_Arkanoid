"""
Модуль анализа траекторий и кластеризации.
Содержит автономные функции для анализа паттернов траекторий.
"""

import math
from typing import Dict, List, Any, Optional

# Условный импорт sklearn
try:
    from sklearn.cluster import KMeans
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    KMeans = None


def analyze_trajectory_pattern(
    trajectory_data: Optional[Dict[str, Any]],
    success: bool,
    trajectory_patterns: Dict[str, Any]
) -> None:
    """
    Анализирует паттерны траекторий и обновляет хранилище паттернов.
    
    Args:
        trajectory_data: Данные о предсказанной и фактической траектории
        success: Успешность действия
        trajectory_patterns: Словарь для хранения паттернов траекторий
    """
    if trajectory_data is None:
        return

    predicted_points = trajectory_data.get("predicted_points", [])
    actual_points = trajectory_data.get("actual_points", [])

    if not predicted_points:
        return

    pattern_key = create_trajectory_pattern_key(predicted_points[:3])

    if pattern_key not in trajectory_patterns:
        trajectory_patterns[pattern_key] = {
            "accuracy_scores": [],
            "success_rates": [],
            "pattern_frequency": 0,
        }

    pattern = trajectory_patterns[pattern_key]
    pattern["pattern_frequency"] += 1

    if actual_points:
        accuracy = calculate_trajectory_accuracy(predicted_points, actual_points)
        pattern["accuracy_scores"].append(accuracy)
        pattern["success_rates"].append(1.0 if success else 0.0)

        if len(pattern["accuracy_scores"]) > 100:
            pattern["accuracy_scores"] = pattern["accuracy_scores"][-50:]
            pattern["success_rates"] = pattern["success_rates"][-50:]


def calculate_trajectory_accuracy(
    predicted: List[Dict], actual: List[Dict]
) -> float:
    """
    Рассчитывает точность предсказания траектории.
    
    Args:
        predicted: Список предсказанных точек
        actual: Список фактических точек
        
    Returns:
        Точность предсказания от 0.0 до 1.0
    """
    if len(predicted) != len(actual):
        min_len = min(len(predicted), len(actual))
        predicted = predicted[:min_len]
        actual = actual[:min_len]

    if not predicted:
        return 0.0

    total_distance_error = 0.0
    for pred_point, actual_point in zip(predicted, actual):
        pred_x, pred_y = pred_point.get("x", 0), pred_point.get("y", 0)
        actual_x, actual_y = actual_point.get("x", 0), actual_point.get("y", 0)
        distance_error = math.sqrt(
            (pred_x - actual_x) ** 2 + (pred_y - actual_y) ** 2
        )
        total_distance_error += distance_error

    average_error = total_distance_error / len(predicted)
    max_possible_error = 200
    accuracy = max(0.0, 1.0 - (average_error / max_possible_error))
    return accuracy


def create_trajectory_pattern_key(initial_points: List[Dict]) -> str:
    """
    Создает ключ для паттерна траектории на основе начальных точек.
    
    Args:
        initial_points: Список начальных точек траектории
        
    Returns:
        Строковый ключ паттерна
    """
    if not initial_points:
        return "unknown"

    pattern_data = []
    for point in initial_points[:3]:
        x = round(point.get("x", 0) / 20)
        y = round(point.get("y", 0) / 20)
        pattern_data.append(f"{x}_{y}")

    return "_".join(pattern_data)


def cluster_trajectories(
    trajectory_patterns: Dict[str, Any],
    n_clusters: int = 5,
    logger: Optional[Any] = None
) -> List[Dict[str, Any]]:
    """
    Кластеризует траектории на основе начальных точек.
    
    Args:
        trajectory_patterns: Словарь паттернов траекторий
        n_clusters: Количество кластеров
        logger: Логгер для вывода сообщений
        
    Returns:
        Список кластеризованных паттернов
    """
    if not trajectory_patterns:
        return []

    pattern_keys = list(trajectory_patterns.keys())
    vectors = []
    for key in pattern_keys:
        try:
            coords = [int(x) for x in key.split("_")]
            while len(coords) < 6:
                coords.append(0)
            vectors.append(coords[:6])
        except ValueError:
            continue

    if len(vectors) < 2:
        return []

    if len(vectors) < n_clusters:
        n_clusters = len(vectors)

    if not SKLEARN_AVAILABLE:
        if logger:
            logger.warning(
                "sklearn недоступен, пропускаем кластеризацию траекторий"
            )
        return []

    try:
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
        clusters = kmeans.fit_predict(vectors)
    except Exception as e:
        if logger:
            logger.warning(f"Ошибка кластеризации: {e}")
        return []

    return [
        {"pattern": pattern_keys[i], "cluster": clusters[i]}
        for i in range(len(clusters))
    ]


def calculate_cluster_diversity(trajectory_clusters: List[Dict]) -> float:
    """
    Рассчитывает разнообразие кластеров траекторий.
    
    Использует нормализованную энтропию для оценки разнообразия.
    
    Args:
        trajectory_clusters: Список кластеров траекторий
        
    Returns:
        Значение разнообразия от 0.0 до 1.0
    """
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

    max_entropy = math.log2(len(cluster_counts)) if cluster_counts else 1.0
    diversity = entropy / max_entropy if max_entropy > 0 else 0.0

    return diversity


def analyze_trajectory_trends(
    trajectory_patterns: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Анализирует тренды в паттернах траекторий.
    
    Args:
        trajectory_patterns: Словарь паттернов траекторий
        
    Returns:
        Словарь с анализом трендов
    """
    if not trajectory_patterns:
        return {
            "total_patterns": 0,
            "most_common_pattern": None,
            "average_accuracy": 0.0,
            "best_performing_pattern": None,
            "worst_performing_pattern": None,
        }

    patterns = list(trajectory_patterns.items())
    
    # Наиболее частый паттерн
    most_common = max(patterns, key=lambda x: x[1].get("pattern_frequency", 0))
    
    # Средняя точность
    accuracies = []
    for _, data in patterns:
        if data.get("accuracy_scores"):
            accuracies.extend(data["accuracy_scores"])
    average_accuracy = sum(accuracies) / len(accuracies) if accuracies else 0.0
    
    # Лучший и худший паттерны по success_rates
    best_pattern = None
    worst_pattern = None
    best_rate = -1.0
    worst_rate = 2.0
    
    for name, data in patterns:
        if data.get("success_rates"):
            rate = sum(data["success_rates"]) / len(data["success_rates"])
            if rate > best_rate:
                best_rate = rate
                best_pattern = name
            if rate < worst_rate:
                worst_rate = rate
                worst_pattern = name

    return {
        "total_patterns": len(trajectory_patterns),
        "most_common_pattern": most_common[0],
        "most_common_frequency": most_common[1].get("pattern_frequency", 0),
        "average_accuracy": average_accuracy,
        "best_performing_pattern": best_pattern,
        "best_success_rate": best_rate if best_rate >= 0 else None,
        "worst_performing_pattern": worst_pattern,
        "worst_success_rate": worst_rate if worst_rate < 2.0 else None,
    }


def get_trajectory_statistics(
    trajectory_patterns: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Возвращает статистику по паттернам траекторий.
    
    Args:
        trajectory_patterns: Словарь паттернов траекторий
        
    Returns:
        Словарь со статистикой
    """
    if not trajectory_patterns:
        return {
            "total_patterns": 0,
            "total_observations": 0,
            "patterns": []
        }

    total_observations = sum(
        p.get("pattern_frequency", 0) for p in trajectory_patterns.values()
    )
    
    patterns_info = []
    for name, data in trajectory_patterns.items():
        pattern_info = {
            "key": name,
            "frequency": data.get("pattern_frequency", 0),
            "avg_accuracy": None,
            "success_rate": None,
        }
        
        if data.get("accuracy_scores"):
            pattern_info["avg_accuracy"] = sum(data["accuracy_scores"]) / len(data["accuracy_scores"])
        
        if data.get("success_rates"):
            pattern_info["success_rate"] = sum(data["success_rates"]) / len(data["success_rates"])
        
        patterns_info.append(pattern_info)
    
    # Сортируем по частоте
    patterns_info.sort(key=lambda x: x["frequency"], reverse=True)

    return {
        "total_patterns": len(trajectory_patterns),
        "total_observations": total_observations,
        "patterns": patterns_info,
    }
