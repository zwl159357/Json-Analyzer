import json
from pathlib import Path
from collections import Counter, defaultdict


def kind(value):
    return {dict:'object', list:'array', str:'string', int:'integer', float:'number', bool:'boolean', type(None):'null'}[type(value)]


class JsonAnalyzer:
    def __init__(self, file_path):
        self.file_path = Path(file_path)

    def load(self):
        with self.file_path.open(encoding='utf-8-sig') as f:
            return json.load(f)

    def analyze(self, data):
        # 集合去重，Counter 统计频率；列表索引统一为 [*]
        names, paths, types = Counter(), Counter(), Counter()
        field_types = defaultdict(set)
        nodes = depth = 0
        stack = [(data, 'data', 0)]
        while stack:
            value, path, level = stack.pop()
            nodes += 1
            depth = max(depth, level)
            types[kind(value)] += 1
            if isinstance(value, dict):
                for key, child in value.items():
                    p = f'{path}[{key!r}]'
                    names[key] += 1
                    paths[p] += 1
                    field_types[p].add(kind(child))
                    stack.append((child, p, level+1))
            elif isinstance(value, list):
                stack.extend((child, path+'[*]', level+1) for child in value)
        return dict(names=names, paths=paths, types=types, field_types=field_types, nodes=nodes, depth=depth)

    def get_keys(self):
        return sorted(self.analyze(self.load())['paths'])

    def count_keys(self):
        return len(self.get_keys())

    def print_keys(self):
        keys = self.get_keys()
        print('\n'.join(keys))
        print(f'共有 {len(keys)} 个不同的键路径')


def compare(a, b):
    # 字典按键比较，数组按索引比较；类型变化视为修改
    rows = []
    def walk(x, y, p):
        if type(x) is not type(y):
            rows.append(('修改', p, x, y))
        elif isinstance(x, dict):
            for k in sorted(x.keys() | y.keys()):
                q = f'{p}[{k!r}]'
                if k not in x: rows.append(('新增', q, '', y[k]))
                elif k not in y: rows.append(('删除', q, x[k], ''))
                else: walk(x[k], y[k], q)
        elif isinstance(x, list):
            for i in range(max(len(x), len(y))):
                q = f'{p}[{i}]'
                if i >= len(x): rows.append(('新增', q, '', y[i]))
                elif i >= len(y): rows.append(('删除', q, x[i], ''))
                else: walk(x[i], y[i], q)
        elif x != y: rows.append(('修改', p, x, y))
    walk(a,b,'data')
    return rows
