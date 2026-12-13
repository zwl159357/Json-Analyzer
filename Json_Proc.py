# 标准库 json 负责解析 JSON；Path 管理路径；Counter 计数，defaultdict 自动创建默认值。
import json
from pathlib import Path
from collections import Counter, defaultdict


# 将 Python 实际类型映射到 JSON 类型名称；精确类型判断可区分 bool 和 int。
def kind(value):
    return {dict:'object', list:'array', str:'string', int:'integer', float:'number', bool:'boolean', type(None):'null'}[type(value)]


class JsonAnalyzer:
    # 构造函数只保存路径，不立即读取文件。
    def __init__(self, file_path):
        self.file_path = Path(file_path)

    # 读取文件并返回 Python 对象；utf-8-sig 同时兼容带 BOM 的 UTF-8。
    def load(self):
        with self.file_path.open(encoding='utf-8-sig') as f:
            return json.load(f)

    # 分析已经解析的数据，返回统计字典；不修改输入数据。
    def analyze(self, data):
        # 集合去重，Counter 统计频率；列表索引统一为 [*]
        # 三个 Counter 分别统计键名、键路径和所有节点的类型；键本身唯一。
        names, paths, types = Counter(), Counter(), Counter()
        # 每条字段路径对应一个集合，记录出现过的不同类型。
        field_types = defaultdict(set)
        # 节点总数和最大深度从零开始，根节点深度为零。
        nodes = depth = 0
        # 栈元素为 (当前值, 路径, 深度)，使用后进先出遍历代替递归。
        stack = [(data, 'data', 0)]
        # 只要栈不为空，就继续处理尚未访问的节点。
        while stack:
            # pop 取出最后加入的元素，并将元组拆包到三个变量。
            value, path, level = stack.pop()
            # 每访问一个节点就计数一次，包含根节点和容器。
            nodes += 1
            # 保留目前遇到的最大深度。
            depth = max(depth, level)
            # Counter 中不存在的键默认计数为零，因此可直接加一。
            types[kind(value)] += 1
            # 字典具有键和值；列表只有元素，需要分开处理。
            if isinstance(value, dict):
                for key, child in value.items():
                    # !r 使用 repr 表示键名，使路径包含引号及必要的转义。
                    p = f'{path}[{key!r}]'
                    # 分别累加键名与完整路径的频率。
                    names[key] += 1
                    paths[p] += 1
                    # 集合 add 自动去重，记录同一路径可能出现的多种类型。
                    field_types[p].add(kind(child))
                    # 子节点入栈，深度增加一，稍后再处理。
                    stack.append((child, p, level+1))
            elif isinstance(value, list):
                # 列表索引统一为 [*]，使不同数组元素的同名字段合并统计。
                stack.extend((child, path+'[*]', level+1) for child in value)
        # 返回全部统计信息；Counter 和集合仍是 Python 对象。
        return dict(names=names, paths=paths, types=types, field_types=field_types, nodes=nodes, depth=depth)

    # 读取并分析文件，排序 Counter 的键得到唯一键路径列表。
    def get_keys(self):
        return sorted(self.analyze(self.load())['paths'])

    # 返回唯一键路径的数量；此方法会再次读取文件。
    def count_keys(self):
        return len(self.get_keys())

    # 逐行输出路径以及总数量。
    def print_keys(self):
        keys = self.get_keys()
        print('\n'.join(keys))
        print(f'共有 {len(keys)} 个不同的键路径')


# 差异比较返回 (操作, 路径, 原值, 新值) 四元组列表。
def compare(a, b):
    # 字典按键比较，数组按索引比较；类型变化视为修改
    rows = []
    def walk(x, y, p):
        # 先比较实际类型，类型不同直接记为修改，不再深入该节点。
        if type(x) is not type(y):
            rows.append(('修改', p, x, y))
        elif isinstance(x, dict):
            # 取两个字典键的并集，保证新增和删除字段都能被检查。
            for k in sorted(x.keys() | y.keys()):
                q = f'{p}[{k!r}]'
                # 仅在新字典中存在表示新增；仅在旧字典中存在表示删除。
                if k not in x: rows.append(('新增', q, '', y[k]))
                elif k not in y: rows.append(('删除', q, x[k], ''))
                # 两边都有该键则递归比较子节点。
                else: walk(x[k], y[k], q)
        elif isinstance(x, list):
            # 遍历较长数组的全部索引；数组插入可能导致后续索引出现多处差异。
            for i in range(max(len(x), len(y))):
                q = f'{p}[{i}]'
                if i >= len(x): rows.append(('新增', q, '', y[i]))
                elif i >= len(y): rows.append(('删除', q, x[i], ''))
                else: walk(x[i], y[i], q)
        # 普通值不相等时记录修改。
        elif x != y: rows.append(('修改', p, x, y))
    # 从根路径开始递归，最终返回累计的差异。
    walk(a,b,'data')
    return rows


def search_json(data, query, target='全局', mode='模糊', case_sensitive=False):
    """遍历原始 JSON，逐个返回 (路径, 键名, 值, 类型, 匹配字段)。

    模糊表示子串匹配；精确表示整个文本相等；正则使用 search。
    字符串按原文搜索，其他标量按 JSON 文本搜索，容器不参与值搜索。
    """
    import re
    if not query:
        raise ValueError('请输入搜索关键词')
    if target not in ('全局', '键名', '键值', '键路径') or mode not in ('模糊', '精确', '正则'):
        raise ValueError('无效搜索选项')
    # 正则只编译一次；普通匹配使用 casefold 统一大小写。
    pattern = re.compile(query, 0 if case_sensitive else re.IGNORECASE) if mode == '正则' else None
    needle = query if case_sensitive else query.casefold()
    def matches(text):
        if pattern is not None:
            return pattern.search(text) is not None
        text = text if case_sensitive else text.casefold()
        return text == needle if mode == '精确' else needle in text
    # 数组使用真实索引而不是 [*]，方便定位每一个匹配项。
    stack = [('data', None, data)]
    while stack:
        path, key, value = stack.pop()
        fields = {'键路径': path}
        if key is not None:
            fields['键名'] = key
        if not isinstance(value, (dict, list)):
            fields['键值'] = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        hits = [name for name, text in fields.items() if target in ('全局', name) and matches(text)]
        if hits:
            yield path, key, value, kind(value), ', '.join(hits)
        # 反向入栈，保持原始文件顺序；数组元素本身没有键名。
        if isinstance(value, dict):
            stack.extend((f'{path}[{k!r}]', k, v) for k, v in reversed(list(value.items())))
        elif isinstance(value, list):
            stack.extend((f'{path}[{i}]', None, value[i]) for i in range(len(value)-1, -1, -1))
