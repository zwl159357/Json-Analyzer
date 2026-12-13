import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json, csv
from pathlib import Path
from collections import Counter, defaultdict
from Json_Proc import JsonAnalyzer, compare, kind


def dump(v):
    return json.dumps(v, ensure_ascii=False)


class App:
    def __init__(self, root):
        self.root = root
        root.title('JSON Analyzer V2.0')
        root.geometry('1100x720')
        root.minsize(780, 500)
        self.files = {}
        self.reports = {}
        self.rows = []
        self.dark = False
        self.style = ttk.Style(root)
        self.style.theme_use('clam')
        bar = ttk.Frame(root, padding=10); bar.pack(fill='x')
        for label, cmd in [('导入文件', self.open_files), ('扫描文件夹', self.open_folder), ('清空', self.clear), ('导出报表', self.export), ('切换主题', self.theme)]:
            ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=3)
        self.status = tk.StringVar(value='请选择 JSON 文件')
        ttk.Label(root,textvariable=self.status,padding=8).pack(side='bottom',fill='x')
        pane = ttk.Panedwindow(root,orient='horizontal'); pane.pack(fill='both',expand=True,padx=10,pady=5)
        left = ttk.Frame(pane,padding=5); pane.add(left,weight=1)
        ttk.Label(left,text='文件列表（点击查看单文件）').pack(anchor='w')
        self.listbox = tk.Listbox(left,exportselection=False,width=30); self.listbox.pack(fill='both',expand=True)
        self.listbox.bind('<<ListboxSelect>>',self.select_file)
        ttk.Button(left,text='查看全部统计',command=self.aggregate).pack(fill='x',pady=5)
        self.tabs = ttk.Notebook(pane); pane.add(self.tabs,weight=4)
        report = ttk.Frame(self.tabs,padding=10); self.tabs.add(report,text='结构分析')
        self.summary = tk.StringVar(value='暂无数据'); ttk.Label(report,textvariable=self.summary,wraplength=700).pack(anchor='w',pady=5)
        controls = ttk.Frame(report); controls.pack(fill='x')
        self.mode = tk.StringVar(value='键路径'); self.search = tk.StringVar()
        cb = ttk.Combobox(controls,textvariable=self.mode,values=['键路径','键名','数据类型'],state='readonly',width=12); cb.pack(side='left'); cb.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        ttk.Label(controls,text=' 搜索：').pack(side='left'); ttk.Entry(controls,textvariable=self.search).pack(side='left',fill='x',expand=True)
        self.table = self.make_table(report,('项目','次数','类型'),(420,90,180))
        self.search.trace_add('write',lambda *a:self.refresh())
        treepage = ttk.Frame(self.tabs,padding=8); self.tabs.add(treepage,text='树状结构')
        tb = ttk.Frame(treepage); tb.pack(fill='x')
        ttk.Button(tb,text='展开全部',command=lambda:self.expand(True)).pack(side='left'); ttk.Button(tb,text='折叠全部',command=lambda:self.expand(False)).pack(side='left')
        self.tree = self.make_table(treepage,('类型','值'),(100,300),tree=True)
        fmt = ttk.Frame(self.tabs,padding=8); self.tabs.add(fmt,text='格式化 / 压缩')
        fb = ttk.Frame(fmt); fb.pack(fill='x')
        for label,cmd in [('美化',lambda:self.format_json(True)),('压缩',lambda:self.format_json(False)),('另存为',self.save_json)]: ttk.Button(fb,text=label,command=cmd).pack(side='left',padx=3)
        self.editor = tk.Text(fmt,wrap='none',undo=True); self.editor.pack(fill='both',expand=True,pady=5)
        diff = ttk.Frame(self.tabs,padding=8); self.tabs.add(diff,text='文件差异对比')
        self.diff_paths = [tk.StringVar(),tk.StringVar()]
        for i,var in enumerate(self.diff_paths):
            r=ttk.Frame(diff); r.pack(fill='x',pady=3); ttk.Label(r,text=f'文件 {i+1}').pack(side='left'); ttk.Entry(r,textvariable=var).pack(side='left',fill='x',expand=True); ttk.Button(r,text='浏览',command=lambda v=var:self.pick(v)).pack(side='left')
        ttk.Button(diff,text='开始对比',command=self.diff).pack(anchor='w')
        self.diff_table=self.make_table(diff,('变化','路径','原值','新值'),(70,250,180,180))
        self.current_report=None
        self.diff_rows=[]
        self.theme(False)

    def make_table(self,parent,cols,widths,tree=False):
        frame=ttk.Frame(parent); frame.pack(fill='both',expand=True,pady=5)
        t=ttk.Treeview(frame,columns=cols,show='tree headings' if tree else 'headings')
        if tree: t.heading('#0',text='节点'); t.column('#0',width=240)
        for c,w in zip(cols,widths): t.heading(c,text=c); t.column(c,width=w)
        y=ttk.Scrollbar(frame,orient='vertical',command=t.yview); x=ttk.Scrollbar(frame,orient='horizontal',command=t.xview)
        t.configure(yscrollcommand=y.set,xscrollcommand=x.set); y.pack(side='right',fill='y'); x.pack(side='bottom',fill='x'); t.pack(fill='both',expand=True)
        return t

    def open_files(self): self.load_files(filedialog.askopenfilenames(filetypes=[('JSON','*.json')]))
    def open_folder(self):
        p=filedialog.askdirectory()
        if p: self.load_files(sorted(Path(p).rglob('*.json')))
    def load_files(self,paths):
        errors=[]
        for path in paths:
            p=str(Path(path).resolve())
            if p in self.files: continue
            try:
                a=JsonAnalyzer(p); data=a.load(); report=a.analyze(data)
                self.files[p]=data; self.reports[p]=report; self.listbox.insert('end',p)
            except Exception as e: errors.append(f'{p}: {e}')
        self.aggregate()
        if errors: messagebox.showwarning('部分文件读取失败','\n'.join(errors[:10]))
    def aggregate(self):
        r=dict(names=Counter(),paths=Counter(),types=Counter(),field_types=defaultdict(set),nodes=0,depth=0)
        for v in self.reports.values():
            for k in ('names','paths','types'): r[k].update(v[k])
            for k,t in v['field_types'].items(): r['field_types'][k].update(t)
            r['nodes']+=v['nodes']; r['depth']=max(r['depth'],v['depth'])
        self.current_report=r; self.refresh(); self.status.set(f'已加载 {len(self.files)} 个文件；当前为全局统计')
    def select_file(self,event=None):
        sel=self.listbox.curselection()
        if not sel:return
        p=self.listbox.get(sel[0]); data=self.files[p]; self.current_report=self.reports[p]; self.refresh()
        self.editor.delete('1.0','end'); self.editor.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2))
        self.tree.delete(*self.tree.get_children())
        stack=[('', 'data',data)]
        while stack:
            parent,name,v=stack.pop(); container=isinstance(v,(dict,list))
            node=self.tree.insert(parent,'end',text=name,values=(kind(v),f'{len(v)} 项' if container else dump(v)))
            if isinstance(v,dict): stack.extend((node,k,c) for k,c in reversed(list(v.items())))
            elif isinstance(v,list): stack.extend((node,f'[{i}]',v[i]) for i in range(len(v)-1,-1,-1))
        self.status.set(p)
    def refresh(self):
        r=self.current_report
        if r is None:return
        total=sum(r['paths'].values()); unique=len(r['paths'])
        self.summary.set(f'键总数：{total}    唯一路径：{unique}    重复路径：{total-unique}    唯一键名：{len(r["names"])}    节点：{r["nodes"]}    最大深度：{r["depth"]}')
        mode={'键路径':'paths','键名':'names','数据类型':'types'}[self.mode.get()]
        self.rows=[(k,n,', '.join(sorted(r['field_types'][k])) if mode=='paths' else '') for k,n in sorted(r[mode].items())]
        self.table.delete(*self.table.get_children()); q=self.search.get().lower()
        for row in self.rows:
            if q in row[0].lower(): self.table.insert('','end',values=row)
    def expand(self,state):
        stack=list(self.tree.get_children())
        while stack:
            n=stack.pop(); self.tree.item(n,open=state); stack.extend(self.tree.get_children(n))
    def format_json(self,pretty):
        try:
            data=json.loads(self.editor.get('1.0','end')); text=json.dumps(data,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))
            self.editor.delete('1.0','end'); self.editor.insert('1.0',text)
        except Exception as e: messagebox.showerror('格式错误',str(e))
    def save_json(self):
        try:
            text=self.editor.get('1.0','end-1c'); json.loads(text)
            p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
            if p: Path(p).write_text(text,encoding='utf-8')
        except Exception as e: messagebox.showerror('保存失败',str(e))
    def pick(self,var):
        p=filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
        if p:var.set(p)
    def diff(self):
        try:
            self.diff_rows=[(op,p,dump(a) if op!='新增' else '',dump(b) if op!='删除' else '') for op,p,a,b in compare(*(JsonAnalyzer(v.get()).load() for v in self.diff_paths))]
            self.diff_table.delete(*self.diff_table.get_children())
            for row in self.diff_rows:self.diff_table.insert('','end',values=row)
            self.status.set(f'发现 {len(self.diff_rows)} 处差异')
        except Exception as e:messagebox.showerror('对比失败',str(e))
    def export(self):
        isdiff=self.tabs.index(self.tabs.select())==3
        rows=self.diff_rows if isdiff else self.rows; headers=['变化','路径','原值','新值'] if isdiff else ['项目','次数','类型']
        p=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx'),('CSV','*.csv'),('JSON','*.json'),('TXT','*.txt')])
        if not p:return
        try:
            ext=Path(p).suffix.lower()
            if ext=='.xlsx':
                from openpyxl import Workbook
                w=Workbook(); s=w.active; s.append(headers)
                for row in rows:
                    s.append(row)
                    for cell in s[s.max_row]:
                        if isinstance(cell.value,str):cell.data_type='s'
                s.freeze_panes='A2'; s.auto_filter.ref=s.dimensions; w.save(p)
            elif ext=='.json':Path(p).write_text(json.dumps([dict(zip(headers,r)) for r in rows],ensure_ascii=False,indent=2),encoding='utf-8')
            elif ext in ('.csv','.txt'):
                with open(p,'w',encoding='utf-8-sig',newline='') as f:
                    writer=csv.writer(f,delimiter=',' if ext=='.csv' else '\t'); writer.writerow(headers); writer.writerows(rows)
            else:raise ValueError('不支持的格式')
            self.status.set('导出成功：'+p)
        except Exception as e:messagebox.showerror('导出失败',str(e))
    def clear(self):
        self.files.clear(); self.reports.clear(); self.listbox.delete(0,'end'); self.tree.delete(*self.tree.get_children()); self.editor.delete('1.0','end'); self.diff_rows=[]; self.diff_table.delete(*self.diff_table.get_children()); self.aggregate()
    def theme(self,state=None):
        self.dark=not self.dark if state is None else state
        bg,fg,field=('#20242b','#e5e7eb','#303640') if self.dark else ('#f0f2f5','#20242b','#ffffff')
        self.root.configure(bg=bg); self.style.configure('.',background=bg,foreground=fg,fieldbackground=field); self.style.configure('Treeview',background=field,fieldbackground=field,foreground=fg); self.style.configure('TEntry',fieldbackground=field,foreground=fg); self.style.configure('TCombobox',fieldbackground=field,foreground=fg); self.style.map('Treeview',background=[('selected','#3569a8')],foreground=[('selected','white')]); self.style.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',fg)])
        for w in (self.editor,self.listbox):w.configure(bg=field,fg=fg,selectbackground='#3569a8')
        self.editor.configure(insertbackground=fg)

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
