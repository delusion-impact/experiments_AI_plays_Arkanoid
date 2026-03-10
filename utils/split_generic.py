"""
Универсальный скрипт для разбиения крупных файлов на модули.
"""
import re
import os
import sys

def read_file_lines(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        return f.readlines()

def get_functions_or_methods(lines):
    """Находит функции и методы в файле."""
    items = []
    
    # Check if it's a class-based file
    has_class = any(line.strip().startswith('class ') for line in lines[:30])
    
    if has_class:
        current_class = None
        for i, line in enumerate(lines):
            if line.strip().startswith('class '):
                match = re.match(r'class (\w+)', line.strip())
                if match:
                    current_class = {
                        'type': 'class',
                        'name': match.group(1),
                        'start': i,
                        'methods': []
                    }
                    items.append(current_class)
            elif current_class and line.strip().startswith('def '):
                match = re.match(r'def (\w+)', line.strip())
                if match:
                    current_class['methods'].append({
                        'name': match.group(1),
                        'start': i
                    })
        
        # Set method ends
        for item in items:
            if item['type'] == 'class':
                for j, method in enumerate(item['methods']):
                    if j + 1 < len(item['methods']):
                        method['end'] = item['methods'][j + 1]['start']
                    else:
                        method['end'] = len(lines)
    else:
        # Standalone functions
        for i, line in enumerate(lines):
            if line.strip().startswith('def ') and not line.strip().startswith('def _'):
                match = re.match(r'def (\w+)', line.strip())
                if match:
                    items.append({
                        'type': 'function',
                        'name': match.group(1),
                        'start': i
                    })
        
        # Set function ends
        for j, item in enumerate(items):
            if j + 1 < len(items):
                item['end'] = items[j + 1]['start']
            else:
                item['end'] = len(lines)
    
    return items

def create_module_file(output_path, module_name, items, lines, is_class=False):
    """Создаёт файл модуля."""
    content = []
    content.append('"""')
    content.append(f'Module: {module_name}')
    content.append('"""')
    content.append('')
    content.append('# Auto-generated module')
    content.append('')
    
    for item in items:
        if is_class:
            # For class-based files, extract just the method
            method_code = lines[item['start']:item['end']]
            content.extend(method_code)
        else:
            # For function-based files
            method_code = lines[item['start']:item['end']]
            content.extend(method_code)
        content.append('')
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(content))
    
    return len(items)

def split_file(source_file, output_dir, groups):
    """Разбивает файл на группы."""
    os.makedirs(output_dir, exist_ok=True)
    
    lines = read_file_lines(source_file)
    items = get_functions_or_methods(lines)
    
    if not items:
        print(f"No functions/methods found in {source_file}")
        return
    
    # Check if we have classes
    classes = [i for i in items if i.get('type') == 'class']
    funcs = [i for i in items if i.get('type') == 'function']
    
    if classes:
        # Class-based file
        cls = classes[0]
        methods = cls['methods']
        
        method_names = [m['name'] for m in methods]
        print(f"Found class {cls['name']} with {len(methods)} methods")
        print(f"Methods: {method_names}")
        
        # Group methods
        for group_name, group_methods in groups.items():
            matched = [m for m in methods if m['name'] in group_methods]
            if matched:
                output_path = os.path.join(output_dir, f'{group_name}.py')
                count = create_module_file(output_path, group_name, matched, lines, True)
                print(f'Created: {output_path} ({count} methods)')
    else:
        # Function-based file
        func_names = [f['name'] for f in funcs]
        print(f"Found {len(funcs)} functions: {func_names}")
        
        for group_name, group_funcs in groups.items():
            matched = [f for f in funcs if f['name'] in group_funcs]
            if matched:
                output_path = os.path.join(output_dir, f'{group_name}.py')
                count = create_module_file(output_path, group_name, matched, lines, False)
                print(f'Created: {output_path} ({count} functions)')

def main():
    if len(sys.argv) < 3:
        print("Usage: python split_generic.py <source_file> <output_dir>")
        return
    
    source_file = sys.argv[1]
    output_dir = sys.argv[2]
    
    # Default groups - can be overridden
    groups = {
        'module_part1': [],
        'module_part2': []
    }
    
    split_file(source_file, output_dir, groups)

if __name__ == '__main__':
    main()
