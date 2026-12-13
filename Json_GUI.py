# tkinter 是 GUI 标准库；ttk 提供主题控件，filedialog 和 messagebox 提供系统对话框。
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
# json 用于格式化，csv 用于表格导出；核心分析逻辑从 Json_Proc 导入。
import json, csv
from pathlib import Path
from collections import Counter, defaultdict
from Json_Proc import JsonAnalyzer, compare, kind, search_json


# 将 Python 值序列化为 JSON 文本，保留中文字符。
def dump(v):
    return json.dumps(v, ensure_ascii=False)


class App:
    # 初始化窗口、应用状态以及全部控件。
    def __init__(self, root):
        self.root = root
        root.title('JSON Analyzer V2.1')
        root.geometry('1100x720')
        root.minsize(780, 500)
        # 以绝对路径为键缓存原始数据和分析报告，避免重复导入。
        self.files = {}
        self.reports = {}
        # rows 保存当前统计模式下完整报表，而非搜索后的可见行。
        self.rows = []
        self.dark = False
        # 使用 ttk 的 clam 主题，便于自定义颜色。
        self.style = ttk.Style(root)
        self.style.theme_use('clam')
        # 工具栏按钮绑定方法对象；command 不加括号，点击时才调用。
        bar = ttk.Frame(root, padding=10); bar.pack(fill='x')
        for label, cmd in [('导入文件', self.open_files), ('扫描文件夹', self.open_folder), ('清空', self.clear), ('导出报表', self.export), ('切换主题', self.theme)]:
            ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=3)
        # StringVar 将 Python 状态与界面文本关联。
        self.status = tk.StringVar(value='请选择 JSON 文件')
        ttk.Label(root,textvariable=self.status,padding=8).pack(side='bottom',fill='x')
        # 可拖动分隔栏将窗口划分为文件列表和功能区。
        pane = ttk.Panedwindow(root,orient='horizontal'); pane.pack(fill='both',expand=True,padx=10,pady=5)
        left = ttk.Frame(pane,padding=5); pane.add(left,weight=1)
        ttk.Label(left,text='文件列表（点击查看单文件）').pack(anchor='w')
        self.listbox = tk.Listbox(left,exportselection=False,width=30); self.listbox.pack(fill='both',expand=True)
        # 绑定列表选择事件，选择文件时更新右侧内容。
        self.listbox.bind('<<ListboxSelect>>',self.select_file)
        ttk.Button(left,text='查看全部统计',command=self.aggregate).pack(fill='x',pady=5)
        # Notebook 管理多个选项卡。
        self.tabs = ttk.Notebook(pane); pane.add(self.tabs,weight=4)
        # 结构分析页显示统计摘要、模式下拉框、搜索框和表格。
        report = ttk.Frame(self.tabs,padding=10); self.tabs.add(report,text='结构分析')
        self.summary = tk.StringVar(value='暂无数据'); ttk.Label(report,textvariable=self.summary,wraplength=700).pack(anchor='w',pady=5)
        controls = ttk.Frame(report); controls.pack(fill='x')
        self.mode = tk.StringVar(value='键路径'); self.search = tk.StringVar()
        # 下拉框只允许选择预设模式；lambda 接收事件并刷新表格。
        cb = ttk.Combobox(controls,textvariable=self.mode,values=['键路径','键名','数据类型'],state='readonly',width=12); cb.pack(side='left'); cb.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        ttk.Label(controls,text=' 搜索：').pack(side='left'); ttk.Entry(controls,textvariable=self.search).pack(side='left',fill='x',expand=True)
        self.table = self.make_table(report,('项目','次数','类型'),(420,90,180))
        # 监听搜索变量写入，输入任何字符都会触发刷新。
        self.search.trace_add('write',lambda *a:self.refresh())
        # 树状结构页显示实际层级，而不是归一化后的键路径。
        treepage = ttk.Frame(self.tabs,padding=8); self.tabs.add(treepage,text='树状结构')
        tb = ttk.Frame(treepage); tb.pack(fill='x')
        # 两个按钮分别传入 True 和 False 控制节点展开状态。
        ttk.Button(tb,text='展开全部',command=lambda:self.expand(True)).pack(side='left'); ttk.Button(tb,text='折叠全部',command=lambda:self.expand(False)).pack(side='left')
        self.tree = self.make_table(treepage,('类型','值'),(100,300),tree=True)
        # 格式化页提供可编辑文本框及美化、压缩、另存为按钮。
        fmt = ttk.Frame(self.tabs,padding=8); self.tabs.add(fmt,text='格式化 / 压缩')
        fb = ttk.Frame(fmt); fb.pack(fill='x')
        for label,cmd in [('美化',lambda:self.format_json(True)),('压缩',lambda:self.format_json(False)),('另存为',self.save_json)]: ttk.Button(fb,text=label,command=cmd).pack(side='left',padx=3)
        self.editor = tk.Text(fmt,wrap='none',undo=True); self.editor.pack(fill='both',expand=True,pady=5)
        diff = ttk.Frame(self.tabs,padding=8); self.tabs.add(diff,text='文件差异对比')
        # 差异页保存两个独立的文件路径变量。
        self.diff_paths = [tk.StringVar(),tk.StringVar()]
        for i,var in enumerate(self.diff_paths):
            # lambda v=var 捕获本轮变量，避免两个浏览按钮引用同一个变量。
            r=ttk.Frame(diff); r.pack(fill='x',pady=3); ttk.Label(r,text=f'文件 {i+1}').pack(side='left'); ttk.Entry(r,textvariable=var).pack(side='left',fill='x',expand=True); ttk.Button(r,text='浏览',command=lambda v=var:self.pick(v)).pack(side='left')
        ttk.Button(diff,text='开始对比',command=self.diff).pack(anchor='w')
        self.diff_table=self.make_table(diff,('变化','路径','原值','新值'),(70,250,180,180))
        # 初始化当前报表和差异结果，应用浅色主题。
        self.current_report=None
        self.diff_rows=[]
        self.create_search_page()
        self.theme(False)

    # 高级搜索独立于原来的统计过滤，直接遍历已导入的原始 JSON。
    def create_search_page(self):
        page = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(page, text='高级搜索')
        self.advanced_page = page
        self.search_rows = []
        self.search_headers = ('文件', '路径', '键名', '键值', '类型', '匹配字段')
        self.query = tk.StringVar()
        self.target = tk.StringVar(value='全局')
        self.match_mode = tk.StringVar(value='模糊')
        self.scope = tk.StringVar(value='全部文件')
        self.case_sensitive = tk.BooleanVar(value=False)
        self.search_info = tk.StringVar(value='请输入关键词')
        bar = ttk.Frame(page); bar.pack(fill='x')
        for label, var, options in [('范围', self.scope, ('全部文件','选中文件')), ('字段', self.target, ('全局','键名','键值','键路径')), ('方式', self.match_mode, ('模糊','精确','正则'))]:
            ttk.Label(bar, text=label).pack(side='left')
            ttk.Combobox(bar, textvariable=var, values=options, state='readonly', width=9).pack(side='left', padx=3)
        ttk.Checkbutton(bar, text='区分大小写', variable=self.case_sensitive).pack(side='left')
        line = ttk.Frame(page); line.pack(fill='x', pady=5)
        entry = ttk.Entry(line, textvariable=self.query); entry.pack(side='left', fill='x', expand=True)
        entry.bind('<Return>', lambda event: self.run_search())
        ttk.Button(line, text='搜索', command=self.run_search).pack(side='left')
        ttk.Button(line, text='清空结果', command=self.clear_search).pack(side='left')
        ttk.Label(page, textvariable=self.search_info).pack(anchor='w')
        self.search_table = self.make_table(page, self.search_headers, (180,280,100,200,80,100))
        self.search_table.bind('<Double-1>', self.show_search_result)

    def clear_search(self):
        self.search_rows = []
        self.search_table.delete(*self.search_table.get_children())
        self.search_info.set('请输入关键词')

    def run_search(self):
        self.clear_search()
        try:
            if not self.query.get():
                raise ValueError('请输入搜索关键词')
            if not self.files:
                raise ValueError('请先导入 JSON 文件')
            paths = list(self.files)
            if self.scope.get() == '选中文件':
                selected = self.listbox.curselection()
                if not selected:
                    raise ValueError('请在左侧选择文件')
                paths = [self.listbox.get(selected[0])]
            # 每条结果保留完整文件路径和真实 JSON 路径，供导出及详情使用。
            for p in paths:
                for path, key, value, typ, hits in search_json(self.files[p], self.query.get(), self.target.get(), self.match_mode.get(), self.case_sensitive.get()):
                    self.search_rows.append((p, path, key if key is not None else '', dump(value), typ, hits))
            # 限制界面展示数量，完整结果仍可通过原有导出按钮保存。
            for i, row in enumerate(self.search_rows[:5000]):
                self.search_table.insert('', 'end', iid=str(i), values=tuple(v[:500] for v in row))
            self.search_info.set(f'匹配 {len(self.search_rows)} 条；显示前 {min(5000,len(self.search_rows))} 条；双击查看详情，工具栏可导出全部结果')
        except Exception as e:
            self.clear_search()
            messagebox.showerror('搜索失败', str(e))

    def show_search_result(self, event):
        item = self.search_table.identify_row(event.y)
        if not item:
            return
        row = self.search_rows[int(item)]
        window = tk.Toplevel(self.root); window.title('搜索结果详情'); window.geometry('750x450')
        text = tk.Text(window, wrap='word'); text.pack(fill='both', expand=True)
        text.insert('1.0', '\n\n'.join(f'{k}：{v}' for k,v in zip(self.search_headers,row)))
        text.configure(state='disabled')

    # 通用表格工厂：根据列名、宽度及是否需要树形列创建控件。
    def make_table(self,parent,cols,widths,tree=False):
        frame=ttk.Frame(parent); frame.pack(fill='both',expand=True,pady=5)
        t=ttk.Treeview(frame,columns=cols,show='tree headings' if tree else 'headings')
        # #0 是 Treeview 的树形专用列；普通表格只显示 headings。
        if tree: t.heading('#0',text='节点'); t.column('#0',width=240)
        for c,w in zip(cols,widths): t.heading(c,text=c); t.column(c,width=w)
        # 滚动条与表格双向绑定，实现横向和纵向滚动。
        y=ttk.Scrollbar(frame,orient='vertical',command=t.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=t.xview)
        t.configure(yscrollcommand=y.set,xscrollcommand=x.set); y.pack(side='right',fill='y'); x.pack(side='bottom',fill='x'); t.pack(fill='both',expand=True)
        return t

    # 文件选择支持多选，取消时返回空序列。
    def open_files(self): self.load_files(filedialog.askopenfilenames(filetypes=[('JSON','*.json')]))
    def open_folder(self):
        p=filedialog.askdirectory()
        # rglob 递归扫描目录及子目录中的 JSON 文件。
        if p: self.load_files(sorted(Path(p).rglob('*.json')))
    # 逐个导入文件，单个文件失败不阻止其他文件处理。
    def load_files(self,paths):
        errors=[]
        for path in paths:
            # 绝对路径用于去重，已加载的文件直接跳过。
            p=str(Path(path).resolve())
            if p in self.files: continue
            try:
                # 读取、分析并缓存结果，随后把路径加入左侧列表。
                a=JsonAnalyzer(p); data=a.load(); report=a.analyze(data)
                self.files[p]=data; self.reports[p]=report; self.listbox.insert('end',p)
            except Exception as e: errors.append(f'{p}: {e}')
        # 导入后默认显示全局统计；最多展示十条错误信息。
        self.aggregate()
        if errors: messagebox.showwarning('部分文件读取失败','\n'.join(errors[:10]))
    # 创建空的全局报表，逐份合并计数器和字段类型集合。
    def aggregate(self):
        r=dict(names=Counter(),paths=Counter(),types=Counter(),field_types=defaultdict(set),nodes=0,depth=0)
        for v in self.reports.values():
            # Counter.update 对相同键累加计数；集合 update 合并并去重。
            for k in ('names','paths','types'): r[k].update(v[k])
            for k,t in v['field_types'].items(): r['field_types'][k].update(t)
            # 节点数量求和，最大深度取各文件最大值。
            r['nodes']+=v['nodes']; r['depth']=max(r['depth'],v['depth'])
        self.current_report=r; self.refresh(); self.status.set(f'已加载 {len(self.files)} 个文件；当前为全局统计')
    # 获取选中项；没有选择时直接返回。
    def select_file(self,event=None):
        sel=self.listbox.curselection()
        if not sel:return
        # 切换当前报表，并把原始 JSON 美化后放入编辑器。
        p=self.listbox.get(sel[0]); data=self.files[p]; self.current_report=self.reports[p]; self.refresh()
        self.editor.delete('1.0','end'); self.editor.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2))
        # 清除旧树，使用栈逐个构建树节点。
        self.tree.delete(*self.tree.get_children())
        stack=[('', 'data',data)]
        while stack:
            parent,name,v=stack.pop(); container=isinstance(v,(dict,list))
            # 容器显示元素数量，普通值显示 JSON 文本。
            node=self.tree.insert(parent,'end',text=name,values=(kind(v),f'{len(v)} 项' if container else dump(v)))
            # 反向入栈使后进先出的遍历顺序与原始字典或数组顺序一致。
            if isinstance(v,dict): stack.extend((node,k,c) for k,c in reversed(list(v.items())))
            elif isinstance(v,list): stack.extend((node,f'[{i}]',v[i]) for i in range(len(v)-1,-1,-1))
        self.status.set(p)
    # 根据当前报表、统计模式及搜索关键词刷新界面。
    def refresh(self):
        r=self.current_report
        if r is None:return
        # 原始键次数求和，唯一键路径数量取 Counter 的长度。
        total=sum(r['paths'].values()); unique=len(r['paths'])
        self.summary.set(f'键总数：{total}    唯一路径：{unique}    重复路径：{total-unique}    唯一键名：{len(r["names"])}    节点：{r["nodes"]}    最大深度：{r["depth"]}')
        # 将中文模式映射到报告中的字段名。
        mode={'键路径':'paths','键名':'names','数据类型':'types'}[self.mode.get()]
        # 构造完整报表行；只有键路径模式展示字段类型集合。
        self.rows=[(k,n,', '.join(sorted(r['field_types'][k])) if mode=='paths' else '') for k,n in sorted(r[mode].items())]
        # 清除旧表格行，并进行不区分大小写的子串搜索。
        self.table.delete(*self.table.get_children()); q=self.search.get().lower()
        for row in self.rows:
            if q in row[0].lower(): self.table.insert('','end',values=row)
    # 遍历所有树节点，设置 open 属性实现展开或折叠。
    def expand(self,state):
        stack=list(self.tree.get_children())
        while stack:
            n=stack.pop(); self.tree.item(n,open=state); stack.extend(self.tree.get_children(n))
    def format_json(self,pretty):
        try:
            # 先解析编辑器文本以验证 JSON，再按缩进或紧凑分隔符重新序列化。
            data=json.loads(self.editor.get('1.0','end')); text=json.dumps(data,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))
            self.editor.delete('1.0','end'); self.editor.insert('1.0',text)
        except Exception as e: messagebox.showerror('格式错误',str(e))
    def save_json(self):
        try:
            # 另存为之前先验证 JSON；end-1c 排除 Tk 文本框自动添加的末尾换行。
            text=self.editor.get('1.0','end-1c'); json.loads(text)
            p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
            if p: Path(p).write_text(text,encoding='utf-8')
        except Exception as e: messagebox.showerror('保存失败',str(e))
    # 选择单个文件，并将路径写入传入的 StringVar。
    def pick(self,var):
        p=filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
        if p:var.set(p)
    def diff(self):
        try:
            # 读取两个文件并调用核心 compare；新增和删除的一侧用空文本显示。
            self.diff_rows=[(op,p,dump(a) if op!='新增' else '',dump(b) if op!='删除' else '') for op,p,a,b in compare(*(JsonAnalyzer(v.get()).load() for v in self.diff_paths))]
            self.diff_table.delete(*self.diff_table.get_children())
            for row in self.diff_rows:self.diff_table.insert('','end',values=row)
            self.status.set(f'发现 {len(self.diff_rows)} 处差异')
        except Exception as e:messagebox.showerror('对比失败',str(e))
    def export(self):
        # 根据当前选项卡选择导出差异或完整统计报表；搜索不影响导出范围。
        isdiff=self.tabs.index(self.tabs.select())==3
        rows=self.diff_rows if isdiff else self.rows; headers=['变化','路径','原值','新值'] if isdiff else ['项目','次数','类型']
        if self.tabs.select() == str(self.advanced_page):
            rows, headers = self.search_rows, self.search_headers
        p=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx'),('CSV','*.csv'),('JSON','*.json'),('TXT','*.txt')])
        if not p:return
        try:
            # 根据扩展名决定输出格式；Excel 库只在需要时导入。
            ext=Path(p).suffix.lower()
            if ext=='.xlsx':
                from openpyxl import Workbook
                w=Workbook(); s=w.active; s.append(headers)
                # 逐行写入 Excel；字符串显式设置为文本，避免被解释为公式。
                for row in rows:
                    s.append(row)
                    for cell in s[s.max_row]:
                        if isinstance(cell.value,str):cell.data_type='s'
                # 冻结首行并设置自动筛选范围。
                s.freeze_panes='A2'; s.auto_filter.ref=s.dimensions; w.save(p)
            # JSON 导出将每行与表头配对组成字典列表。
            elif ext=='.json':Path(p).write_text(json.dumps([dict(zip(headers,r)) for r in rows],ensure_ascii=False,indent=2),encoding='utf-8')
            elif ext in ('.csv','.txt'):
                # CSV 使用逗号，TXT 使用制表符；utf-8-sig 便于 Windows 软件识别中文。
                with open(p,'w',encoding='utf-8-sig',newline='') as f:
                    writer=csv.writer(f,delimiter=',' if ext=='.csv' else '\t'); writer.writerow(headers); writer.writerows(rows)
            else:raise ValueError('不支持的格式')
            self.status.set('导出成功：'+p)
        except Exception as e:messagebox.showerror('导出失败',str(e))
    # 清除缓存、文件列表、树、编辑器及差异结果，然后刷新全局统计。
    def clear(self):
        self.clear_search()
        self.files.clear(); self.reports.clear(); self.listbox.delete(0,'end'); self.tree.delete(*self.tree.get_children()); self.editor.delete('1.0','end'); self.diff_rows=[]; self.diff_table.delete(*self.diff_table.get_children()); self.aggregate()
    # 无参数时切换主题；传入布尔值时使用指定主题。
    def theme(self,state=None):
        self.dark=not self.dark if state is None else state
        # 根据主题选择背景、文字及输入区域颜色。
        bg,fg,field=('#20242b','#e5e7eb','#303640') if self.dark else ('#f0f2f5','#20242b','#ffffff')
        # ttk 样式与普通 Tk 控件需要分别配置颜色。
        self.root.configure(bg=bg); self.style.configure('.',background=bg,foreground=fg,fieldbackground=field); self.style.configure('Treeview',background=field,fieldbackground=field,foreground=fg); self.style.configure('TEntry',fieldbackground=field,foreground=fg); self.style.configure('TCombobox',fieldbackground=field,foreground=fg); self.style.map('Treeview',background=[('selected','#3569a8')],foreground=[('selected','white')]); self.style.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',fg)])
        for w in (self.editor,self.listbox):w.configure(bg=field,fg=fg,selectbackground='#3569a8')
        self.editor.configure(insertbackground=fg)

# 仅直接运行此文件时创建主窗口并进入事件循环。
if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
