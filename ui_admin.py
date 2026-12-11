import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import compute_sale_price
from ui_profile import ProfileTab, load_tk_image, show_receipt_window


class AdminWindow(tk.Frame):
    def __init__(self, parent, db, user: dict, on_logout):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.on_logout = on_logout
        self.pack(fill="both", expand=True)

        header = tk.Frame(self, bg="#1E3A8A", height=48)
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"  Турагентство «Sharshadym» • Администратор: {user['full_name']} ({user['login']})",
            bg="#1E3A8A", fg="white", font=("Arial", 11, "bold")
        ).pack(side="left", pady=10)
        tk.Button(header, text="Выйти", bg="#EF4444", fg="white", relief="flat", command=on_logout, padx=12).pack(side="right", padx=12, pady=8)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_users = ttk.Frame(self.nb)
        self.tab_products = ttk.Frame(self.nb)
        self.tab_cats = ttk.Frame(self.nb)
        self.tab_sales = ttk.Frame(self.nb)
        self.tab_profile = ProfileTab(self.nb, self.db, self.user, self.on_logout)

        self.nb.add(self.tab_users, text="  Сотрудники  ")
        self.nb.add(self.tab_products, text="  Туры и услуги  ")
        self.nb.add(self.tab_cats, text="  Категории  ")
        self.nb.add(self.tab_sales, text="  История продаж  ")
        self.nb.add(self.tab_profile, text="  Личный кабинет  ")

        self.build_users_tab()
        self.build_products_tab()
        self.build_cats_tab()
        self.build_sales_tab()

        self.load_users()
        self.load_products()
        self.load_cats()
        self.load_sales()

    def build_users_tab(self):
        bar = ttk.Frame(self.tab_users, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Поиск:").pack(side="left")
        self.ent_u_search = ttk.Entry(bar, width=22)
        self.ent_u_search.pack(side="left", padx=4)
        self.ent_u_search.bind("<KeyRelease>", lambda e: self.load_users())

        ttk.Label(bar, text="Роль:").pack(side="left", padx=(8, 4))
        self.cb_u_role = ttk.Combobox(bar, values=["Все", "cashier", "admin", "director"], state="readonly", width=12)
        self.cb_u_role.set("Все")
        self.cb_u_role.pack(side="left", padx=4)
        self.cb_u_role.bind("<<ComboboxSelected>>", lambda e: self.load_users())

        tk.Button(bar, text="+ Добавить", bg="#DBEAFE", command=lambda: self.open_user_form(None)).pack(side="right", padx=4)
        tk.Button(bar, text="Редактировать", bg="#FEF3C7", command=self.edit_selected_user).pack(side="right", padx=4)
        tk.Button(bar, text="Блок / Разблок", bg="#FEE2E2", command=self.toggle_selected_user).pack(side="right", padx=4)

        cols = ("ID", "ФИО", "ИИН", "Пол", "Телефон", "Логин", "Роль", "Статус")
        self.tree_users = ttk.Treeview(self.tab_users, columns=cols, show="headings", height=18)
        for c, w in zip(cols, [40, 175, 110, 80, 125, 100, 85, 85]):
            self.tree_users.heading(c, text=c)
            self.tree_users.column(c, width=w, anchor="center" if c != "ФИО" else "w")
        self.tree_users.pack(fill="both", expand=True, padx=8, pady=6)

    def load_users(self):
        for r in self.tree_users.get_children():
            self.tree_users.delete(r)
        for u in self.db.list_users(self.ent_u_search.get(), self.cb_u_role.get()):
            st = "Активен" if u[7] == "active" else "Заблокирован"
            self.tree_users.insert("", "end", values=(u[0], u[1], u[2], u[3], u[4], u[5], u[6], st))

    def edit_selected_user(self):
        sel = self.tree_users.selection()
        if sel:
            self.open_user_form(self.tree_users.item(sel[0])["values"][0])

    def toggle_selected_user(self):
        sel = self.tree_users.selection()
        if not sel:
            return
        uid = self.tree_users.item(sel[0])["values"][0]
        if uid == self.user["id"]:
            messagebox.showwarning("Ошибка", "Нельзя заблокировать самого себя!")
            return
        self.db.toggle_user_status(uid)
        self.load_users()

    def open_user_form(self, user_id):
        existing = self.db.get_user_by_id(user_id) if user_id else None
        win = tk.Toplevel(self)
        win.title("Редактирование сотрудника" if existing else "Новый сотрудник")
        win.geometry("440x430")
        win.resizable(False, False)

        frm = ttk.LabelFrame(win, text="Учётная запись сотрудника", padding=12)
        frm.pack(fill="both", expand=True, padx=12, pady=12)

        fields = [
            ("ФИО:", tk.Entry(frm, width=30)), ("ИИН (12 цифр):", tk.Entry(frm, width=30)),
            ("Пол:", ttk.Combobox(frm, values=["Мужской", "Женский"], state="readonly", width=28)),
            ("Телефон:", tk.Entry(frm, width=30)), ("Логин:", tk.Entry(frm, width=30)),
            ("Пароль:", tk.Entry(frm, width=30, show="*")),
            ("Роль:", ttk.Combobox(frm, values=["cashier", "admin", "director"], state="readonly", width=28)),
            ("Статус:", ttk.Combobox(frm, values=["active", "blocked"], state="readonly", width=28)),
        ]
        for idx, (lbl, w) in enumerate(fields):
            ttk.Label(frm, text=lbl).grid(row=idx, column=0, sticky="w", pady=4, padx=4)
            w.grid(row=idx, column=1, sticky="ew", pady=4, padx=4)

        e_name, e_iin, cb_gender, e_phone, e_login, e_pass, cb_role, cb_status = [f[1] for f in fields]
        avatar_var = tk.StringVar(value=existing["avatar_path"] if existing else "")

        ttk.Label(frm, text="Аватар:").grid(row=8, column=0, sticky="w", pady=4, padx=4)
        av_row = ttk.Frame(frm)
        av_row.grid(row=8, column=1, sticky="ew", pady=4)
        ttk.Entry(av_row, textvariable=avatar_var, width=20).pack(side="left")
        ttk.Button(av_row, text="...", width=4, command=lambda: self._pick_img(avatar_var, win)).pack(side="left", padx=4)

        if existing:
            e_name.insert(0, existing["full_name"]); e_iin.insert(0, existing["iin"])
            cb_gender.set(existing["gender"]); e_phone.insert(0, existing["phone"])
            e_login.insert(0, existing["login"]); cb_role.set(existing["role"]); cb_status.set(existing["status"])
        else:
            cb_gender.current(0); cb_role.current(0); cb_status.current(0)

        def save():
            name, iin, phone, login, pwd = e_name.get().strip(), e_iin.get().strip(), e_phone.get().strip(), e_login.get().strip(), e_pass.get().strip()
            if not all([name, iin, phone, login]):
                return messagebox.showwarning("Ошибка", "Заполните обязательные поля!", parent=win)
            if not (iin.isdigit() and len(iin) == 12):
                return messagebox.showwarning("Ошибка", "ИИН должен содержать ровно 12 цифр!", parent=win)
            if not existing and not pwd:
                return messagebox.showwarning("Ошибка", "Укажите пароль!", parent=win)
            try:
                if existing:
                    self.db.update_user(existing["id"], name, iin, cb_gender.get(), phone, login, pwd, cb_role.get(), cb_status.get(), avatar_var.get().strip())
                else:
                    self.db.add_user(name, iin, cb_gender.get(), phone, login, pwd, cb_role.get(), cb_status.get(), avatar_var.get().strip())
                self.load_users(); win.destroy()
                messagebox.showinfo("Успех", "Данные сотрудника сохранены!")
            except Exception as err:
                messagebox.showerror("Ошибка", f"Не удалось сохранить:\n{err}", parent=win)

        tk.Button(frm, text="Сохранить", bg="#1E3A8A", fg="white", font=("Arial", 10, "bold"), command=save, width=18).grid(row=9, column=0, columnspan=2, pady=12)

    def _pick_img(self, var, parent_win):
        p = filedialog.askopenfilename(parent=parent_win, filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp")])
        if p:
            if not os.path.exists(p) or load_tk_image(p, (60, 60)) is None:
                return messagebox.showerror("Ошибка", "Неверный файл изображения!", parent=parent_win)
            var.set(p)

    def build_products_tab(self):
        bar = ttk.Frame(self.tab_products, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Поиск:").pack(side="left")
        self.ent_p_search = ttk.Entry(bar, width=20)
        self.ent_p_search.pack(side="left", padx=4)
        self.ent_p_search.bind("<KeyRelease>", lambda e: self.load_products())

        ttk.Label(bar, text="Категория:").pack(side="left", padx=(6, 4))
        self.cb_p_cat = ttk.Combobox(bar, values=["Все"], state="readonly", width=22)
        self.cb_p_cat.set("Все"); self.cb_p_cat.pack(side="left", padx=4)
        self.cb_p_cat.bind("<<ComboboxSelected>>", lambda e: self.load_products())

        self.var_active_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Только активные", variable=self.var_active_only, command=self.load_products).pack(side="left", padx=8)

        tk.Button(bar, text="+ Добавить", bg="#DBEAFE", command=lambda: self.open_product_form(None)).pack(side="right", padx=4)
        tk.Button(bar, text="Редактировать", bg="#FEF3C7", command=self.edit_selected_product).pack(side="right", padx=4)
        tk.Button(bar, text="Архив / Актив", bg="#FEE2E2", command=self.archive_selected_product).pack(side="right", padx=4)

        cols = ("ID", "Наименование", "Тип", "Категория", "Закуп (тг)", "Наценка %", "Цена продажи (тг)", "Квота мест", "Длит.(мин)", "Статус")
        self.tree_prods = ttk.Treeview(self.tab_products, columns=cols, show="headings", height=18)
        for c, w in zip(cols, [36, 205, 55, 130, 80, 72, 105, 68, 68, 72]):
            self.tree_prods.heading(c, text=c)
            self.tree_prods.column(c, width=w, anchor="center" if c not in ("Наименование", "Категория") else "w")
        self.tree_prods.pack(fill="both", expand=True, padx=8, pady=6)

    def load_products(self):
        self.cb_p_cat["values"] = ["Все"] + [c[1] for c in self.db.list_categories()]
        for r in self.tree_prods.get_children():
            self.tree_prods.delete(r)
        for p in self.db.list_products(self.ent_p_search.get(), self.cb_p_cat.get(), active_only=self.var_active_only.get()):
            self.tree_prods.insert("", "end", values=(
                p[0], p[1], p[2], p[3],
                f"{p[10]:,.0f}", f"{p[11]:g}%", f"{p[5]:,.0f}",
                p[6], p[7], "Активен" if p[9] == 1 else "В архиве"
            ))

    def edit_selected_product(self):
        sel = self.tree_prods.selection()
        if sel:
            self.open_product_form(self.tree_prods.item(sel[0])["values"][0])

    def archive_selected_product(self):
        sel = self.tree_prods.selection()
        if not sel:
            return
        new_st = self.db.toggle_product_active(self.tree_prods.item(sel[0])["values"][0])
        self.load_products()
        messagebox.showinfo("Статус изменён", "Тур/услуга восстановлена." if new_st == 1 else "Позиция переведена в архив (история продаж сохранена).")

    def open_product_form(self, prod_id):
        existing = self.db.get_product(prod_id) if prod_id else None
        cats = self.db.list_categories()
        if not cats:
            return messagebox.showwarning("Внимание", "Сначала создайте категорию!")

        win = tk.Toplevel(self)
        win.title("Редактирование тура/услуги" if existing else "Новый тур / услуга")
        win.geometry("510x520")
        win.resizable(False, False)

        frm = ttk.LabelFrame(win, text="Карточка тура или услуги", padding=12)
        frm.pack(fill="both", expand=True, padx=12, pady=12)

        sale_price_var = tk.StringVar()
        e_name, e_desc = tk.Entry(frm, width=34), tk.Entry(frm, width=34)
        e_purchase, e_markup = tk.Entry(frm, width=34), tk.Entry(frm, width=34)
        e_sale_calc = tk.Entry(frm, textvariable=sale_price_var, width=34, state="readonly", readonlybackground="#EFF6FF", fg="#0F766E", font=("Arial", 10, "bold"))
        e_stock, e_dur = tk.Entry(frm, width=34), tk.Entry(frm, width=34)
        cb_type = ttk.Combobox(frm, values=["товар", "услуга"], state="readonly", width=32)
        cb_cat = ttk.Combobox(frm, values=[c[1] for c in cats], state="readonly", width=32)
        img_var = tk.StringVar(value=existing[8] if existing else "")
        var_active = tk.IntVar(value=existing[9] if existing else 1)

        for idx, (lbl, w) in enumerate([
            ("Название:", e_name), ("Тип:", cb_type), ("Категория:", cb_cat), ("Описание:", e_desc),
            ("Цена закупа (тг):", e_purchase), ("Наценка (%):", e_markup), ("Цена продажи (вычисл.):", e_sale_calc),
            ("Квота мест (товар):", e_stock), ("Длительность (мин):", e_dur),
        ]):
            ttk.Label(frm, text=lbl).grid(row=idx, column=0, sticky="w", pady=4, padx=4)
            w.grid(row=idx, column=1, sticky="ew", pady=4, padx=4)

        ttk.Label(frm, text="Изображение:").grid(row=9, column=0, sticky="w", pady=4, padx=4)
        ir = ttk.Frame(frm); ir.grid(row=9, column=1, sticky="ew", pady=4)
        ttk.Entry(ir, textvariable=img_var, width=24).pack(side="left")
        ttk.Button(ir, text="...", width=4, command=lambda: self._pick_img(img_var, win)).pack(side="left", padx=4)
        ttk.Checkbutton(frm, text="Активен в продаже", variable=var_active).grid(row=10, column=1, sticky="w", pady=6)

        def recalc_price(*_args):
            try:
                pp = float(e_purchase.get().strip().replace(",", ".") or 0)
                mk = float(e_markup.get().strip().replace(",", ".") or 0)
                if pp < 0 or mk < 0:
                    sale_price_var.set("Ошибка (значение < 0)")
                    return
                sale_price_var.set(f"{compute_sale_price(pp, mk):,.2f} тг")
            except ValueError:
                sale_price_var.set("Введите корректные числа")

        e_purchase.bind("<KeyRelease>", recalc_price)
        e_markup.bind("<KeyRelease>", recalc_price)

        if existing:
            e_name.insert(0, existing[1]); cb_type.set(existing[2]); cb_cat.set(existing[3]); e_desc.insert(0, existing[4])
            e_purchase.insert(0, f"{existing[11]:g}"); e_markup.insert(0, f"{existing[12]:g}")
            e_stock.insert(0, str(existing[6])); e_dur.insert(0, str(existing[7]))
        else:
            cb_type.current(0); cb_cat.current(0)
            e_purchase.insert(0, "100000"); e_markup.insert(0, "20")
            e_stock.insert(0, "15"); e_dur.insert(0, "0")
        recalc_price()

        def save():
            name = e_name.get().strip()
            if not name:
                return messagebox.showwarning("Ошибка", "Укажите название!", parent=win)
            try:
                pp = float(e_purchase.get().strip().replace(",", "."))
                mk = float(e_markup.get().strip().replace(",", ".") or 0)
                stock = int(e_stock.get().strip() or 0)
                dur = int(e_dur.get().strip() or 0)
                if pp < 0 or mk < 0 or stock < 0 or dur < 0:
                    raise ValueError
            except ValueError:
                return messagebox.showwarning("Ошибка", "Цена закупа, наценка, квота и длительность должны быть >= 0!", parent=win)
            cat_id = next(c[0] for c in cats if c[1] == cb_cat.get())
            if existing:
                self.db.update_product(existing[0], name, cb_type.get(), cat_id, e_desc.get().strip(), pp, mk, stock, dur, img_var.get().strip(), var_active.get())
            else:
                self.db.add_product(name, cb_type.get(), cat_id, e_desc.get().strip(), pp, mk, stock, dur, img_var.get().strip(), var_active.get())
            self.load_products(); win.destroy()
            messagebox.showinfo("Успех", "Позиция сохранена!")

        tk.Button(frm, text="Сохранить", bg="#1E3A8A", fg="white", font=("Arial", 10, "bold"), command=save, width=18).grid(row=11, column=0, columnspan=2, pady=10)

    def build_cats_tab(self):
        top = ttk.Frame(self.tab_cats, padding=8); top.pack(fill="x")
        ttk.Label(top, text="Название:").pack(side="left")
        self.ent_c_name = ttk.Entry(top, width=22); self.ent_c_name.pack(side="left", padx=4)
        ttk.Label(top, text="Описание:").pack(side="left", padx=(8, 4))
        self.ent_c_desc = ttk.Entry(top, width=32); self.ent_c_desc.pack(side="left", padx=4)
        tk.Button(top, text="Добавить", bg="#DBEAFE", command=self.add_cat).pack(side="left", padx=6)
        tk.Button(top, text="Обновить", bg="#FEF3C7", command=self.update_cat).pack(side="left", padx=4)
        tk.Button(top, text="Удалить", bg="#FEE2E2", command=self.delete_cat).pack(side="left", padx=4)

        cols = ("ID", "Название категории", "Описание")
        self.tree_cats = ttk.Treeview(self.tab_cats, columns=cols, show="headings", height=16)
        for c, w in zip(cols, [50, 240, 480]):
            self.tree_cats.heading(c, text=c); self.tree_cats.column(c, width=w, anchor="center" if c == "ID" else "w")
        self.tree_cats.pack(fill="both", expand=True, padx=8, pady=6)
        self.tree_cats.bind("<<TreeviewSelect>>", self.on_select_cat)

    def load_cats(self):
        for r in self.tree_cats.get_children():
            self.tree_cats.delete(r)
        for c in self.db.list_categories():
            self.tree_cats.insert("", "end", values=c)

    def on_select_cat(self, event=None):
        sel = self.tree_cats.selection()
        if sel:
            v = self.tree_cats.item(sel[0])["values"]
            self.ent_c_name.delete(0, tk.END); self.ent_c_name.insert(0, v[1])
            self.ent_c_desc.delete(0, tk.END); self.ent_c_desc.insert(0, v[2])

    def add_cat(self):
        if self.ent_c_name.get().strip():
            try:
                self.db.add_category(self.ent_c_name.get(), self.ent_c_desc.get()); self.load_cats(); self.load_products()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def update_cat(self):
        sel = self.tree_cats.selection()
        if sel:
            try:
                self.db.update_category(self.tree_cats.item(sel[0])["values"][0], self.ent_c_name.get(), self.ent_c_desc.get())
                self.load_cats(); self.load_products()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def delete_cat(self):
        sel = self.tree_cats.selection()
        if sel:
            try:
                self.db.delete_category(self.tree_cats.item(sel[0])["values"][0]); self.load_cats(); self.load_products()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def build_sales_tab(self):
        bar = ttk.Frame(self.tab_sales, padding=8); bar.pack(fill="x")
        ttk.Label(bar, text="Все продажи туров и услуг (режим просмотра):", font=("Arial", 10, "bold")).pack(side="left")
        ttk.Button(bar, text="Открыть ваучер", command=self.open_sale).pack(side="right", padx=4)
        ttk.Button(bar, text="Обновить", command=self.load_sales).pack(side="right", padx=4)
        cols = ("ID чека", "Дата и время", "Турагент", "Подытог", "Скидка", "Итого (тг)", "Оплата")
        self.tree_sales = ttk.Treeview(self.tab_sales, columns=cols, show="headings", height=18)
        for c, w in zip(cols, [70, 150, 170, 95, 85, 105, 130]):
            self.tree_sales.heading(c, text=c); self.tree_sales.column(c, width=w, anchor="center")
        self.tree_sales.pack(fill="both", expand=True, padx=8, pady=6)
        self.tree_sales.bind("<Double-1>", lambda e: self.open_sale())

    def load_sales(self):
        for r in self.tree_sales.get_children():
            self.tree_sales.delete(r)
        for s in self.db.list_sales():
            self.tree_sales.insert("", "end", values=(s[0], s[1], s[2], f"{s[3]:,.2f}", f"{s[4]:,.2f}", f"{s[5]:,.2f}", s[6]))

    def open_sale(self):
        sel = self.tree_sales.selection()
        if sel:
            show_receipt_window(self, self.db, self.tree_sales.item(sel[0])["values"][0])
