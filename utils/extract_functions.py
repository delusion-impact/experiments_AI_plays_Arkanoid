"""
Скрипт для автоматического извлечения функций из файла game_loop_physics.py
и создания отдельных модулей.
"""
import re
import os

def extract_function(lines, start_line, function_name):
    """Извлекает функцию из файла по номеру строки."""
    # Find function start (going backwards from start_line)
    func_start = start_line - 1
    while func_start > 0 and not lines[func_start - 1].strip().startswith('def '):
        func_start -= 1
    
    # Find function end (next function or end of file)
    func_end = start_line - 1
    indent_level = len(lines[func_start]) - len(lines[func_start].lstrip())
    
    for i in range(start_line, len(lines)):
        line = lines[i]
        if line.strip().startswith('def ') and i > func_start:
            # Found next function
            func_end = i
            break
        # Check for class or end of file
        if line.strip().startswith('class ') or (i == len(lines) - 1):
            func_end = i + 1
            break
    else:
        func_end = len(lines)
    
    return lines[func_start:func_end]

def get_function_info(filepath):
    """Получает информацию о всех функциях в файле."""
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
    
    functions = []
    for i, line in enumerate(lines):
        if line.strip().startswith('def ') and not line.strip().startswith('def _'):
            match = re.match(r'def (\w+)', line.strip())
            if match:
                functions.append({
                    'name': match.group(1),
                    'line': i + 1,
                    'code': None
                })
    
    return lines, functions

def split_game_loop_physics():
    """Разбивает game_loop_physics.py на части."""
    filepath = 'game/game_loop_physics.py'
    lines, functions = get_function_info(filepath)
    
    print(f"Found {len(functions)} functions in {filepath}")
    
    # Group functions by logical modules
    modules = {
        'ball_physics': [],      # Basic ball movement
        'brick_collisions': [],  # Brick collision
        'game_state': [],        # Lives, loss, restart
        'main_physics': []      # Main processing
    }
    
    for func in functions:
        name = func['name']
        if name in ['update_ball_physics', 'check_paddle_collisions', 
                    'handle_paddle_top_bounce', 'handle_ball_stuck']:
            modules['ball_physics'].append(func)
        elif name in ['check_brick_collisions']:
            modules['brick_collisions'].append(func)
        elif name in ['handle_ball_loss', 'handle_game_restart_training',
                      'handle_all_lives_lost_after_ball_loss', 'apply_restart_result',
                      'position_ball_on_paddle', 'handle_victory_check',
                      'set_random_ball_angle', 'handle_paddle_side_collision']:
            modules['game_state'].append(func)
        else:
            modules['main_physics'].append(func)
    
    # Print module summary
    for module_name, funcs in modules.items():
        print(f"\n{module_name}:")
        for f in funcs:
            print(f"  - {f['name']} (line {f['line']})")
    
    return lines, modules

if __name__ == '__main__':
    split_game_loop_physics()
