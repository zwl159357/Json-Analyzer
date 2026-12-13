# JSON Analyzer

![Version](https://img.shields.io/badge/version-2.0-blue)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-Tkinter-green)
![Platform](https://img.shields.io/badge/platform-Windows-0078D4)

**一款基于 Python 和 Tkinter 的 JSON 可视化数据分析与处理工具。**

A desktop toolkit for JSON structure analysis, key deduplication, batch processing, formatting, comparison and report export.

## 项目简介 · Overview

JSON Analyzer 面向开发者、测试人员及数据处理人员，帮助用户快速理解陌生 JSON 文件的结构、定位字段、统计数据类型，并比较不同文件之间的差异。项目采用 GUI 与核心分析逻辑分离的设计，核心模块也可以在其他 Python 项目中独立调用。

## 功能特性 · Features

| 模块 | 功能 |
| --- | --- |
| 文件管理 | 多文件导入、递归扫描目录、单文件及全局统计 |
| 结构分析 | 键名与键路径去重、频率统计、重复路径数量、节点数、最大深度 |
| 类型分析 | 数据类型分布及各键路径对应的类型 |
| 树状视图 | 查看层级、节点类型和值，展开或折叠全部节点 |
| 搜索 | 按关键词筛选当前统计结果 |
| JSON 编辑 | 格式化、美化、压缩、编辑及另存为 |
| 差异对比 | 比较两个 JSON 文件的新增、删除、修改及类型变化 |
| 报表导出 | Excel（.xlsx）、CSV、JSON、TXT |
| 界面主题 | 浅色与深色模式切换 |
| 软件打包 | 提供 Windows EXE 打包脚本 |

## 界面展示 · Screenshots

<!-- 将实际运行截图保存至 screenshots/light_mode.png 和 screenshots/dark_mode.png 后，取消下方两行的注释。 -->
<!-- ![浅色模式](screenshots/light_mode.png) -->
<!-- ![深色模式](screenshots/dark_mode.png) -->

界面由左侧文件列表、顶部工具栏以及右侧的结构分析、树状结构、格式化 / 压缩、文件差异对比四个选项卡组成。实际运行截图待补充。

## 快速开始 · Quick Start

### 环境要求

- Python 3（建议使用 Python 3.11 或 3.12；具体版本兼容性尚未全面测试）
- Tkinter 图形界面组件（Windows 官方 Python 安装程序通常包含）
- openpyxl（Excel 导出）
- PyInstaller（可选，用于 EXE 打包）
- Git（用于克隆仓库）

### 获取项目

```bash
git clone https://github.com/zwl159357/Json-Analyzer.git
cd Json-Analyzer
```

也可以通过 GitHub 的 **Code → Download ZIP** 下载源码并解压。

### 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 启动程序

```bash
python Json_GUI.py
```

## 使用说明 · Usage

1. 点击 **导入文件**，选择一个或多个 JSON 文件；也可点击 **扫描文件夹**，递归导入目录中的 `.json` 文件。
2. 点击左侧文件查看单文件分析，或点击 **查看全部统计** 合并已导入文件的统计结果。
3. 在 **结构分析** 中切换键路径、键名或数据类型模式，使用搜索框筛选结果。
4. 在 **树状结构** 中查看原始层级与节点值。
5. 在 **格式化 / 压缩** 中编辑 JSON，点击美化、压缩或另存为。
6. 在 **文件差异对比** 中选择两个文件并开始对比。
7. 点击 **导出报表**，选择所需文件格式；差异对比页导出差异，其余页面导出当前统计模式的完整结果。

### 键路径去重示例

输入：

```json
{
  "users": [
    {"name": "Alice", "age": 25},
    {"name": "Bob", "age": 30}
  ]
}
```

分析结果：

| 键路径 | 出现次数 | 类型 |
| --- | ---: | --- |
| `data['users']` | 1 | array |
| `data['users'][*]['age']` | 2 | integer |
| `data['users'][*]['name']` | 2 | string |

键总数为 5，唯一路径为 3，重复路径为 2。`[*]` 表示数组中的任意元素，是结构分析标记，并非可直接执行的 Python 索引。

## 核心模块调用 · Python API

无需启动 GUI，即可在其他 Python 脚本中使用核心模块：

```python
from Json_Proc import JsonAnalyzer, compare

analyzer = JsonAnalyzer('json_files/sample.json')
data = analyzer.load()
report = analyzer.analyze(data)

print(analyzer.get_keys())       # 去重后的键路径
print(analyzer.count_keys())     # 唯一路径数量
print(report['names'])           # 键名频率
print(report['paths'])           # 键路径频率
print(report['types'])           # 节点类型频率
print(report['field_types'])     # 键路径对应的数据类型集合
print(report['nodes'])           # 节点总数
print(report['depth'])           # 最大深度（根节点为 0）

print(compare({'age': 25}, {'age': 30}))
```

## 项目结构 · Project Structure

```text
Json-Analyzer/
├── Json_GUI.py         # GUI 界面与交互逻辑
├── Json_Proc.py        # 核心分析及差异对比逻辑
├── requirements.txt   # 第三方依赖
├── build.bat          # Windows 打包脚本
├── README.md          # 项目说明
├── .gitignore         # Git 忽略规则
└── json_files/
    └── sample.json    # 示例数据
```

核心分析模块使用显式栈遍历 JSON 数据，并通过 `Counter` 统计键名、键路径和节点类型；差异对比模块使用递归比较字典及数组。GUI 负责文件选择、结果展示、编辑及导出。

## Windows 软件打包 · Build

在 Windows 中双击 `build.bat`，或在已安装依赖的项目目录执行：

```bash
python -m PyInstaller --noconfirm --onefile --windowed --name JsonAnalyzer --hidden-import openpyxl Json_GUI.py
```

构建成功后，可执行文件位于 `dist/JsonAnalyzer.exe`。EXE 尚需在目标 Windows 环境中构建及验证。

## 已知限制 · Limitations

- 大型 JSON 文件采用同步加载和分析，可能导致界面暂时卡顿，并占用较多内存。
- 数组差异按索引比较，不进行元素身份匹配或移动检测。
- 最大深度从根节点 0 开始计算。
- 导出统计结果不受搜索过滤影响。
- 编辑器另存为不会自动更新已加载的分析数据，需要重新导入（已导入的同路径文件可先清空再导入）。
- 标准 JSON 解析会覆盖同一对象中重复出现的同名属性，本工具的去重统计针对解析后的数据结构。
- 尚未完成全面的跨平台及 GUI 自动化测试。

## 开发计划 · Roadmap

- [ ] 后台线程处理大型文件与进度显示
- [ ] 完善单元测试与异常场景测试
- [ ] GitHub Actions 自动测试与 Windows 构建
- [ ] 更灵活的数组差异比较
- [ ] JSON Schema 校验与字段类型约束检查
- [ ] 发布 Windows EXE 至 GitHub Releases

## 贡献与反馈 · Contributing

欢迎通过 [Issues](https://github.com/zwl159357/Json-Analyzer/issues) 提交问题或功能建议。反馈 Bug 时，请尽量提供运行环境、复现步骤、预期结果及脱敏后的 JSON 示例。请勿上传包含个人信息、密码或 API 密钥的真实数据。

## 许可证 · License

当前项目尚未声明开源许可证。公开可见不代表已授权他人复制、修改或分发；后续以仓库正式添加的 LICENSE 文件为准。

## 作者 · Author

GitHub: [zwl159357](https://github.com/zwl159357)

如果这个项目对你有帮助，欢迎在 GitHub 上点亮 Star。

## V2.1 高级搜索

新增独立搜索页，支持全部或选中文件、键名/键值/键路径/全局、精确/子串/正则匹配及大小写选项。路径采用 `data['users'][0]['name']` 格式。值搜索仅匹配标量文本；搜索已导入的数据，不包含编辑器未保存的修改。双击查看详情，工具栏导出全部匹配结果（界面最多展示 5000 条）。
