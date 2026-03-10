"""
Скрипт для автоматического извлечения функций из файла game_loop_physics.py
и создания отдельных модулей в директории game/physics/.
"""
import re
import os
from pathlib import Path

def read_file_lines(filepath):
    """Читает файл и возвращает список строк."""
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        return f.readlines()

def get_function_boundaries(lines):
    """Находит границы всех функций в файле."""
    functions = []
    
    for i, line in enumerate(lines):
        if line.strip().startswith('def ') and not line.strip().startswith('def _'):
            match = re.match(r'def (\w+)', line.strip())
            if match:
                functions.append({
                    'name': match.group(1),
                    'start': i,
                    'end': None
                })
    
    # Определяем конец каждой функции
    for i, func in enumerate(functions):
        if func['end'] is None:
            if i + 1 < len(functions):
                func['end'] = functions[i + 1]['start']
            else:
                func['end'] = len(lines)
    
    return functions

def get_imports(lines):
    """Извлекает блок импортов из файла."""
    imports = []
    for i, line in enumerate(lines):
        if i < 50 and (line.strip().startswith('import ') or 
                      line.strip().startswith('from ') or
                      line.strip().startswith('try:') or
                      line.strip().startswith('except')):
            imports.append(i)
        if line.strip() and not line.strip().startswith('#') and i > 10:
            if not (line.strip().startswith('import ') or 
                   line.strip().startswith('from ') or
                   line.strip().startswith('try:') or
                   line.strip().startswith('except')):
                break
    
    # Find the actual import section
    import_start = 0
    import_end = 0
    for i, line in enumerate(lines[:50]):
        if 'import ' in line or 'from ' in line:
            if import_start == 0:
                import_start = i
            import_end = i + 1
    
    return lines[import_start:import_end] if import_start < import_end else []

def extract_functions_to_modules(source_file, output_dir):
    """Извлекает функции в отдельные модули."""
    lines = read_file_lines(source_file)
    functions = get_function_boundaries(lines)
    imports = get_imports(lines)
    
    # Группировка функций по модулям
    modules = {
        'ball_physics': ['update_ball_physics', 'check_paddle_collisions', 
                        'handle_paddle_top_bounce', 'handle_ball_stuck'],
        'brick_collisions': ['check_brick_collisions'],
        'game_state': ['handle_ball_loss', 'set_random_ball_angle', 
                      'handle_game_restart_training', 'handle_paddle_side_collision',
                      'handle_all_lives_lost_after_ball_loss', 'apply_restart_result',
                      'position_ball_on_paddle', 'handle_victory_check'],
        'main_physics': ['process_ball_physics_and_collisions']
    }
    
    # Создаём файлы для каждого модуля
    for module_name, func_names in modules.items():
        module_funcs = [f for f in functions if f['name'] in func_names]
        
        if not module_funcs:
            continue
            
        # Создаём содержимое файла
        content = []
        
        # Docstring
        content.append('"""')
        content.append(f'Module: {module_name}')
        content.append(f'Contains: {", ".join(func_names)}')
        content.append('"""')
        content.append('')
        
        # Imports
        content.append('# Imports from original file')
        content.append('import random')
        content.append('import math')
        content.append('import sys')
        content.append('import time')
        content.append('from typing import Tuple, Optional, Any')
        content.append('')
        
        # Add necessary imports from game_config and game_models
        content.append('try:')
        content.append('    from .game_config import (')
        content.append('        BALL_SIZE, BRICK_COLS, BRICK_ROWS, MAX_LIVES,')
        content.append('        PADDLE_SPEED, PADDLE_WIDTH, SCREEN_WIDTH,')
        content.append('        SEPARATION_ZONE_TOP, BALL_SPEED_MAX,')
        content.append('        RANDOM_BALL_START_DIRECTION,')
        content.append('    )')
        content.append('    from .game_models import Ball, Paddle')
        content.append('    from .game_utils import build_bricks')
        content.append('    from ai.ai_player import AIPlayer')
        content.append('except ImportError:')
        content.append('    from game.game_config import (')
        content.append('        BALL_SIZE, BRICK_COLS, BRICK_ROWS, MAX_LIVES,')
        content.append('        PADDLE_SPEED, PADDLE_WIDTH, SCREEN_WIDTH,')
        content.append('        SEPARATION_ZONE_TOP, BALL_SPEED_MAX,')
        content.append('        RANDOM_BALL_START_DIRECTION,')
        content.append('    )')
        content.append('    from game.game_models import Ball, Paddle')
        content.append('    from game.game_utils import build_bricks')
        content.append('    from ai.ai_player import AIPlayer')
        content.append('')
        
        # Functions
        for func in module_funcs:
            func_code = lines[func['start']:func['end']]
            content.extend(func_code)
            content.append('')
        
        # Write file
        output_path = os.path.join(output_dir, f'{module_name}.py')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        
        print(f'Created: {output_path} ({len(module_funcs)} functions)')

def main():
    source_file = 'game/game_loop_physics.py'
    output_dir = 'game/physics'
    
    # Create output directory if needed
    os.makedirs(output_dir, exist_ok=True)
    
    extract_functions_to_modules(source_file, output_dir)
    print('\nDone! Check game/physics/ directory for new files.')

if __name__ == '__main__':
    main()
