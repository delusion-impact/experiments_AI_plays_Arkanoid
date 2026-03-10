"""
Скрипт для разбиения крупных файлов на части.
"""
import os
import re
from pathlib import Path

def get_line_ranges(filepath):
    """Определяет диапазоны строк для разбиения."""
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
    
    funcs = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('def ') and not stripped.startswith('def _'):
            # Extract function name
            match = re.match(r'def (\w+)', stripped)
            if match:
                funcs.append((match.group(1), i+1))
    
    return lines, funcs

def split_game_loop_physics():
    """Разбивает game_loop_physics.py на логические части."""
    filepath = 'game/game_loop_physics.py'
    lines, funcs = get_line_ranges(filepath)
    
    print(f"Functions in {filepath}:")
    for name, line in funcs:
        print(f"  {name} at line {line}")
    
    # Part 1: Ball physics and paddle collisions (lines 1-567)
    # update_ball_physics (49), check_paddle_collisions (191), handle_paddle_top_bounce (369), handle_ball_stuck (567)
    
    # Part 2: Brick collisions and ball loss (lines 568-1011)
    # check_brick_collisions (638), handle_ball_loss (733), set_random_ball_angle (958)
    
    # Part 3: Game restart and paddle collisions (lines 1012-1716)
    # handle_game_restart_training (1012), handle_paddle_side_collision (1224), 
    # handle_all_lives_lost_after_ball_loss (1369), apply_restart_result (1516),
    # position_ball_on_paddle (1610), handle_victory_check (1628)
    
    # Part 4: Main processing function (line 1717+)
    # process_ball_physics_and_collisions
    
    print("\nManual split required - too complex for automatic")

def split_paddle_movement():
    """Разбивает paddle_movement.py."""
    filepath = 'ai/strategy/paddle_movement.py'
    lines, funcs = get_line_ranges(filepath)
    
    print(f"\nFunctions in {filepath}:")
    for name, line in funcs:
        print(f"  {name} at line {line}")

if __name__ == '__main__':
    split_game_loop_physics()
    split_paddle_movement()
