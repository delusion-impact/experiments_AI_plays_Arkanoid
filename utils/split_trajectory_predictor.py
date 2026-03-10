"""
Скрипт для разбиения ai/trajectory_predictor.py на модули.
"""
import re
import os

def read_file_lines(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        return f.readlines()

def get_class_and_functions(lines):
    classes = []
    current_class = None
    
    for i, line in enumerate(lines):
        if line.strip().startswith('class '):
            match = re.match(r'class (\w+)', line.strip())
            if match:
                current_class = {
                    'name': match.group(1),
                    'start': i,
                    'methods': []
                }
                classes.append(current_class)
        elif current_class and line.strip().startswith('def '):
            match = re.match(r'def (\w+)', line.strip())
            if match and not line.strip().startswith('def _'):
                current_class['methods'].append({
                    'name': match.group(1),
                    'start': i
                })
    
    for cls in classes:
        for j, method in enumerate(cls['methods']):
            if j + 1 < len(cls['methods']):
                method['end'] = cls['methods'][j + 1]['start']
            else:
                method['end'] = len(lines)
    
    return classes

def split_trajectory_predictor():
    source_file = 'ai/trajectory_predictor.py'
    output_dir = 'ai/trajectory'
    os.makedirs(output_dir, exist_ok=True)
    
    lines = read_file_lines(source_file)
    classes = get_class_and_functions(lines)
    
    if not classes:
        print("No class found!")
        return
    
    cls = classes[0]
    methods = cls['methods']
    
    # Группировка методов
    prediction_methods = []
    bounce_methods = []
    cache_methods = []
    
    prediction_names = ['predict_trajectory', 'predict_paddle_intersection', 
                       '_simple_intersection_calculation', '_full_trajectory_simulation']
    bounce_names = ['predict_after_bounce_trajectory', '_calculate_bounce_velocity_x',
                   'find_optimal_bounce_position', '_evaluate_trajectory_effectiveness',
                   'visualize_trajectory']
    cache_names = ['_create_cache_key', '_create_intersection_cache_key', 
                 '_create_after_bounce_cache_key', '_cache_result', 
                 'clear_cache', 'get_optimized_trajectory']
    
    for m in methods:
        if m['name'] in prediction_names:
            prediction_methods.append(m)
        elif m['name'] in bounce_names:
            bounce_methods.append(m)
        elif m['name'] in cache_names:
            cache_methods.append(m)
    
    for module_name, module_methods in [
        ('trajectory_prediction', prediction_methods),
        ('trajectory_bounce', bounce_methods),
        ('trajectory_cache', cache_methods)
    ]:
        if not module_methods:
            continue
        
        content = []
        content.append('"""')
        content.append(f'Module: {module_name}')
        content.append('"""')
        content.append('')
        content.append('from typing import Tuple, Optional, List, Dict, Any')
        content.append('')
        
        for method in module_methods:
            method_code = lines[method['start']:method['end']]
            content.extend(method_code)
            content.append('')
        
        output_path = os.path.join(output_dir, f'{module_name}.py')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        
        print(f'Created: {output_path} ({len(module_methods)} methods)')

if __name__ == '__main__':
    split_trajectory_predictor()
