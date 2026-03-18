"""
Универсальный скрипт для разбиения крупных файлов на модули.
Применяется к классам-mixin с множеством методов.
"""

import re
import os
import sys


def read_file(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        return f.readlines()


def analyze_file(filepath):
    lines = read_file(filepath)

    # Find classes
    classes = []
    for i, line in enumerate(lines):
        if line.strip().startswith("class "):
            match = re.match(r"class (\w+)", line.strip())
            if match:
                classes.append({"name": match.group(1), "start": i, "methods": []})

    # Find methods for each class
    for cls in classes:
        for i, line in enumerate(lines):
            if line.strip().startswith("def ") and not line.strip().startswith("def _"):
                match = re.match(r"def (\w+)", line.strip())
                if match and i > cls["start"]:
                    cls["methods"].append({"name": match.group(1), "start": i})
                    break

    # Set method ends
    for cls in classes:
        for j, method in enumerate(cls["methods"]):
            if j + 1 < len(cls["methods"]):
                method["end"] = cls["methods"][j + 1]["start"]
            else:
                method["end"] = len(lines)

    return lines, classes


def split_to_modules(source_file, output_dir, group_config):
    """Разбивает файл на модули согласно конфигурации."""
    os.makedirs(output_dir, exist_ok=True)

    lines, classes = analyze_file(source_file)

    if not classes:
        print(f"No classes found in {source_file}")
        return

    cls = classes[0]  # Main class
    methods = cls["methods"]

    # Group methods
    grouped = {name: [] for name in group_config}
    ungrouped = []

    for m in methods:
        assigned = False
        for group_name, method_names in group_config.items():
            if m["name"] in method_names:
                grouped[group_name].append(m)
                assigned = True
                break
        if not assigned:
            ungrouped.append(m)

    # Create files for each group
    total_methods = 0
    for group_name, group_methods in grouped.items():
        if not group_methods:
            continue

        content = []
        content.append(f'"""')
        content.append(f"Module: {group_name}")
        content.append(f"Part of: {os.path.basename(source_file)}")
        content.append(f'"""')
        content.append("")

        for method in group_methods:
            code = lines[method["start"] : method["end"]]
            content.extend(code)
            content.append("")

        if ungrouped:
            content.append("")
            content.append("# Other methods")
            for method in ungrouped:
                code = lines[method["start"] : method["end"]]
                content.extend(code)
                content.append("")
            ungrouped = []  # Only add once

        output_path = os.path.join(output_dir, f"{group_name}.py")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(content))

        count = len(group_methods)
        total_methods += count
        print(f"Created: {output_path} ({count} methods)")

    print(f"\nTotal methods extracted: {total_methods}/{len(methods)}")


# Configuration for each file
CONFIGS = {
    "ai/performance_logger.py": {
        "output_dir": "ai/performance",
        "groups": {
            "performance_logging_core": [
                "__init__",
                "log_action",
                "log_game_start",
                "log_game_end",
                "log_paddle_movement",
                "log_ball_paddle_positions",
            ],
            "performance_logging_game": [
                "log_trajectory_prediction",
                "log_brick_interaction",
                "log_decision_making",
                "log_performance_metrics",
            ],
            "performance_analysis": [
                "save_session_log",
                "finalize_and_analyze",
                "save_game_result",
                "generate_performance_report",
                "get_recent_actions",
                "analyze_trends",
            ],
        },
    },
    "ai/ai_player_targeting.py": {
        "output_dir": "ai/targeting",
        "groups": {
            "targeting_main": [],  # Will be filled with methods
        },
    },
}


def main():
    if len(sys.argv) >= 3:
        source = sys.argv[1]
        output = sys.argv[2]
        split_to_modules(source, output, {"module": []})
        return

    # Default: process known files
    for source_file, config in CONFIGS.items():
        if os.path.exists(source_file):
            print(f"\n=== Processing {source_file} ===")
            split_to_modules(source_file, config["output_dir"], config["groups"])


if __name__ == "__main__":
    main()
