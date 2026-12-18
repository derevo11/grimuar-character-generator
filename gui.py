"""Графический интерфейс генератора и архива персонажей."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import random
import sqlite3
from character import RACES, CLASSES, STATS, generate, modifier
from database import Database
from export_file import write_export
from portraits import draw

BG='#171b26'; PANEL='#222938'; TEXT='#e9e5db'; MUTED='#aeb8c9'; GOLD='#e5bb72'
ANY='Случайно'

class App(tk.Tk):
    def __init__(self, db=None):
        super().__init__()
        self.title('Генератор персонажей | Гримуар')
        self.geometry('1050x760'); self.minsize(890,700); self.configure(bg=BG)
        self.current = None
        try:
            self.db = db if db is not None else Database()
        except (sqlite3.Error, OSError) as err:
            messagebox.showerror('Ошибка базы данных', f'Не удалось открыть архив.\n{err}', parent=self)
            self.destroy()
            raise SystemExit(1) from err
        style=ttk.Style(self); style.theme_use('clam')
        style.configure('TFrame',background=BG); style.configure('TLabel',background=BG,foreground=TEXT,font=('Segoe UI',11))
        style.configure('TButton',font=('Segoe UI',10),padding=9,background=PANEL,foreground=TEXT)
        style.map('TButton',background=[('active','#39465b')]); style.configure('Gold.TButton',background=GOLD,foreground=BG)
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=32,font=('Segoe UI',10)); style.configure('Treeview.Heading',background='#30394a',foreground=TEXT)
        style.map('Treeview',background=[('selected','#53617a')]); style.configure('TNotebook',background=BG,borderwidth=0); style.configure('TNotebook.Tab',padding=(18,9),background=PANEL,foreground=MUTED,bordercolor=BG,lightcolor=BG,darkcolor=BG); style.map('TNotebook.Tab',background=[('selected','#343e50'),('active','#30394a')],foreground=[('selected',GOLD),('active',TEXT)])
        style.configure('TNotebook',bordercolor=BG,lightcolor=BG,darkcolor=BG)
        for widget in ('TCombobox','TEntry'):
            style.configure(widget,fieldbackground=PANEL,background=PANEL,foreground=TEXT,insertcolor=TEXT,arrowcolor=GOLD,bordercolor='#45516a',lightcolor=PANEL,darkcolor=PANEL,padding=6)
            style.map(widget,fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
        self.option_add('*TCombobox*Listbox.background',PANEL); self.option_add('*TCombobox*Listbox.foreground',TEXT); self.option_add('*TCombobox*Listbox.selectBackground','#43516a'); self.option_add('*TCombobox*Listbox.selectForeground',TEXT)
        style.configure('TButton',bordercolor='#43516a',lightcolor=PANEL,darkcolor=PANEL); style.map('Gold.TButton',background=[('active','#f2d297')],foreground=[('active',BG)])
        head=tk.Frame(self,bg=BG);head.pack(fill='x',padx=28,pady=(20,12))
        ttk.Button(head,text='Справка (F1)',command=self.show_help).pack(side='right')
        self.bind('<F1>',lambda event:self.show_help())
        tk.Label(head,text='ГРИМУАР',bg=BG,fg=GOLD,font=('Georgia',26,'bold')).pack(anchor='w')
        tk.Label(head,text='Мастерская героев  /  Фэнтезийная RPG',bg=BG,fg=MUTED,font=('Segoe UI',11)).pack(anchor='w')
        self.tabs=ttk.Notebook(self);self.tabs.pack(fill='both',expand=True,padx=24,pady=(0,12))
        self.gen=ttk.Frame(self.tabs); self.archive=ttk.Frame(self.tabs);self.tabs.add(self.gen,text='Создание героя');self.tabs.add(self.archive,text='Архив персонажей')
        left=ttk.Frame(self.gen,padding=16);left.pack(side='left',fill='y')
        right=ttk.Frame(self.gen,padding=16);right.pack(side='left',fill='both',expand=True)
        self.race=tk.StringVar(value=ANY);self.cls=tk.StringVar(value=ANY);self.level=tk.StringVar(value='1');self.seed=tk.StringVar()
        for label,var,values in [('Раса',self.race,[ANY]+list(RACES)),('Класс',self.cls,[ANY]+list(CLASSES)),('Уровень',self.level,[str(i) for i in range(1,21)]+[ANY])]:
            ttk.Label(left,text=label).pack(anchor='w',pady=(12,5));ttk.Combobox(left,textvariable=var,values=values,state='readonly',width=22).pack(fill='x')
        ttk.Label(left,text='Зерно (необязательно)').pack(anchor='w',pady=(12,5));ttk.Entry(left,textvariable=self.seed).pack(fill='x')
        ttk.Button(left,text='Сгенерировать',style='Gold.TButton',command=self.on_generate).pack(fill='x',pady=(24,8))
        ttk.Button(left,text='Сохранить в архив',command=self.on_save).pack(fill='x',pady=4)
        ttk.Button(left,text='Экспорт JSON',command=self.export).pack(fill='x',pady=4)
        identity=tk.Frame(right,bg=BG);identity.pack(fill='x',pady=(0,8))
        self.portrait=tk.Canvas(identity,width=116,height=116,bg=BG,highlightthickness=0);self.portrait.pack(side='left',padx=(0,14))
        identity_text=tk.Frame(identity,bg=BG);identity_text.pack(side='left',fill='x',expand=True)
        self.name=tk.Label(identity_text,text='Создайте своего героя',bg=BG,fg=GOLD,font=('Georgia',23,'bold'),anchor='w');self.name.pack(fill='x')
        self.meta=tk.Label(identity_text,text='',bg=BG,fg=MUTED,font=('Segoe UI',12),anchor='w');self.meta.pack(fill='x',pady=(4,12))
        grid=tk.Frame(right,bg=BG);grid.pack(fill='x');self.stat_labels={}
        for i,s in enumerate(STATS):
            card=tk.Frame(grid,bg=PANEL,padx=10,pady=8);card.grid(row=i//3,column=i%3,sticky='nsew',padx=3,pady=3);grid.columnconfigure(i%3,weight=1)
            tk.Label(card,text=s,bg=PANEL,fg=MUTED,font=('Segoe UI',10)).pack();val=tk.Label(card,text='—',bg=PANEL,fg=GOLD,font=('Segoe UI',19,'bold'));val.pack();self.stat_labels[s]=val
        details_frame = tk.Frame(right, bg=PANEL)
        details_frame.pack(fill='both', expand=True, pady=12)
        self.details = tk.Text(details_frame, bg=PANEL, fg=TEXT, relief='flat', font=('Segoe UI',11),
                               wrap='word', padx=14, pady=8, height=10, state='disabled')
        self.details.pack(side='left', fill='both', expand=True)
        style.configure('Details.Vertical.TScrollbar', background=PANEL, troughcolor=BG,
                        arrowcolor=MUTED, bordercolor=PANEL)
        self.details_scroll = ttk.Scrollbar(details_frame, orient='vertical',
                                            style='Details.Vertical.TScrollbar', command=self.details.yview)
        self.details.configure(yscrollcommand=self._scroll_details)
        self.tree=ttk.Treeview(self.archive,columns=('name','race','class','level'),show='headings',selectmode='browse')
        for c,title,w in [('name','Имя',200),('race','Раса',150),('class','Класс',150),('level','Уровень',80)]:self.tree.heading(c,text=title);self.tree.column(c,width=w,anchor='center')
        self.tree.pack(fill='both',expand=True,padx=16,pady=16);self.tree.bind('<Double-1>',lambda e:self.load_selected())
        bar=ttk.Frame(self.archive,padding=12);bar.pack(fill='x')
        for title,fn in [('Открыть',self.load_selected),('Удалить',self.delete_selected),('Обновить',self.refresh)]:ttk.Button(bar,text=title,command=fn).pack(side='left',padx=5)
        self.status=tk.StringVar(value='Готово');tk.Label(self,textvariable=self.status,bg=BG,fg=MUTED,anchor='w',padx=24).pack(fill='x',pady=(0,10));self.refresh();self.on_generate()

    def show_help(self):
        messagebox.showinfo('Справка — Гримуар',
            '1. Выберите расу, класс и уровень (1–20) или «Случайно».\n'
            '2. Зерно — необязательное целое число для повторения результата.\n'
            '3. Нажмите «Сгенерировать».\n'
            '4. Сохраните героя в архив или экспортируйте JSON.\n'
            '5. В архиве выберите запись, чтобы открыть или удалить её.\n'
            '6. Повторное сохранение создаёт отдельную запись.\n\n'
            'База данных: ' + str(self.db.path), parent=self)

    def show(self,hero):
        self.current = hero
        if hero.race in RACES and hero.char_class in CLASSES:
            draw(self.portrait, hero.race, hero.char_class)
        else:
            self.portrait.delete('all')
        self.name.config(text=hero.name)
        self.meta.config(text=f'{hero.race}  /  {hero.char_class}  /  уровень {hero.level}')
        for stat, value in hero.stats.items():
            self.stat_labels[stat].config(text=f'{value} ({modifier(value):+d})')
        self.details.config(state='normal')
        self.details.delete('1.0', 'end')
        self.details.insert('end', f'Здоровье: {hero.hp}     Скорость: {hero.speed} фт.\n\n'
                            f'Мировоззрение: {hero.alignment}\nПредыстория: {hero.background}\n'
                            'Снаряжение:\n' + '\n'.join('• ' + item for item in hero.gear))
        self.details.config(state='disabled')
        self.details.yview_moveto(0)

    def _scroll_details(self, first, last):
        self.details_scroll.set(first, last)
        if float(first) > 0 or float(last) < 1:
            self.details_scroll.pack(side='right', fill='y', before=self.details)
        else:
            self.details_scroll.pack_forget()

    def on_generate(self):
        try:
            rng=random.Random(int(self.seed.get()) if self.seed.get().strip() else None)
            level=rng.randint(1,20) if self.level.get()==ANY else int(self.level.get())
            self.show(generate(None if self.race.get()==ANY else self.race.get(),None if self.cls.get()==ANY else self.cls.get(),level,rng));self.status.set('Новый персонаж создан')
        except ValueError as err:messagebox.showerror('Ошибка',str(err))

    def on_save(self):
        if self.current:
            try:
                hid=self.db.save(self.current);self.refresh();self.status.set(f'Персонаж сохранён в архиве (№ {hid})')
            except (sqlite3.Error, OSError, ValueError) as err:
                messagebox.showerror('Ошибка базы данных', str(err), parent=self)

    def refresh(self):
        try:
            rows = self.db.list()
        except (sqlite3.Error, OSError) as err:
            messagebox.showerror('Ошибка базы данных', str(err), parent=self)
            return
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert('', 'end', iid=str(row['id']), values=(row['name'], row['race'], row['class'], row['level']))

    def load_selected(self):
        if self.tree.selection():
            try:self.show(self.db.get(int(self.tree.selection()[0])));self.tabs.select(self.gen);self.status.set('Персонаж открыт из архива')
            except (ValueError, sqlite3.Error, OSError) as err:
                messagebox.showerror('Ошибка', str(err), parent=self)

    def delete_selected(self):
        if self.tree.selection() and messagebox.askyesno('Удаление','Удалить выбранного персонажа из архива?'):
            try:self.db.delete(int(self.tree.selection()[0]));self.refresh();self.status.set('Персонаж удалён из архива')
            except (sqlite3.Error, OSError) as err:
                messagebox.showerror('Ошибка', str(err), parent=self)

    def export(self):
        if not self.current:
            return
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON','*.json')])
        if path:
            try:
                write_export(path, self.current.to_json(), self.db.path)
                self.status.set('JSON сохранён')
            except (OSError, ValueError) as err:
                messagebox.showerror('Ошибка записи', str(err), parent=self)

if __name__=='__main__':App().mainloop()
