"""
Скрипт для разбиения game/physics/game_state.py на меньшие модули.
"""
import re
import os

def read_file_lines(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        return f.readlines()

def get_functions(lines):
    funcs = []
    for i, line in enumerate(lines):
        if line.strip().startswith('def ') and not line.strip().startswith('def _'):
            match = re.match(r'def (\w+)', line.strip())
            if match:
                funcs.append({'name': match.group(1), 'start': i})
    
    for j, func in enumerate(funcs):
        if j + 1 < len(funcs):
            func['end'] = funcs[j + 1]['start']
        else:
            func['end'] = len(lines)
    
    return funcs

def split_game_state():
    source_file = 'game/physics/game_state.py'
    output_dir = 'game/physics'
    
    lines = read_file_lines(source_file)
    funcs = get_functions(lines)
    
    func_names = [f['name'] for f in funcs]
    print(f"Functions: {func_names}")
    
    # Группировка
    loss_methods = ['handle_ball_loss', 'handle_all_lives_lost_after_ball_loss']
    restart_methods = ['handle_game_restart_training', 'apply_restart_result', 
                     'position_ball_on_paddle', 'set_random_ball_angle']
    collision_methods = ['handle_paddle_side_collision']
    victory_methods = ['handle_victory_check']
    
    groups = {
        'game_state_loss': [f for f in funcs if f['name'] in loss_methods],
        'game_state_restart': [f for f in funcs if f['name'] in restart_methods],
        'game_state_collision': [f for f in funcs if f['name'] in collision_methods],
        'game_state_victory': [f for f in funcs if f['name'] in victory_methods],
    }
    
    for group_name, group_funcs in groups.items():
        if not group_funcs:
            continue
        
        content = []
        content.append('"""')
        content.append(f'Module: {group_name}')
        content.append('"""')
        content.append('')
        
        for func in group_funcs:
            code = lines[func['start']:func['end']]
            content.extend(code)
            content.append('')
        
        output_path = os.path.join(output_dir, f'{group_name}.py')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        
        print(f'Created: {output_path} ({len(group_funcs)} functions)')

if __name__ == '__main__':
    split_game_state()
