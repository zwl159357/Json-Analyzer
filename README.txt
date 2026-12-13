JSON Analyzer V2.0
Windows: python -m pip install -r requirements.txt
运行: python Json_GUI.py
打包: 双击 build.bat，生成 dist/JsonAnalyzer.exe
导入文件夹会递归扫描。点击左侧文件查看树及编辑器，全部统计合并路径。
导出当前分析模式的完整结果（不受搜索过滤影响），差异页导出差异。
格式化编辑器可粘贴 JSON，另存为不会自动更新已加载数据。
深度以根节点为 0，数组差异按索引比较。大文件同步处理可能卡顿。
