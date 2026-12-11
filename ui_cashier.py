import tkinter as tk
from tkinter import ttk, messagebox
from ui_profile import ProfileTab, load_tk_image, show_receipt_window


class CashierWindow(tk.Frame):
    def __init__(self, parent, db, user: dict, on_logout):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.on_logout = on_logout
        self.cart = {}
        self.detail_img = None
        self.pack(fill="both", expand=True)

        header = tk.Frame(self, bg="#0F766E", height=48)
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"  Турагентство «Sharshadym» • Кассир / Турагент: {user['full_name']} ({user['login']})",
            bg="#0F766E", fg="white", font=("Arial", 11, "bold")
        ).pack(side="left", pady=10)
        tk.Button(header, text="Выйти", bg="#EF4444", fg="white", relief="flat", command=on_logout, padx=12).pack(side="right", padx=12, pady=8)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_pos = ttk.Frame(self.nb)
        self.tab_history = ttk.Frame(self.nb)
        self.tab_profile = ProfileTab(self.nb, self.db, self.user, self.on_logout)

        self.nb.add(self.tab_pos, text="  Подбор тура и Касса  ")
        self.nb.add(self.tab_history, text="  Мои продажи и ваучеры  ")
        self.nb.add(self.tab_profile, text="  Личный кабинет  ")

        self.build_pos_tab()
        self.build_history_tab()
        self.load_catalog()
        self.load_my_sales()

    def build_pos_tab(self):
        fbar = ttk.LabelFrame(self.tab_pos, text="Поиск туров, визовых услуг и трансферов", padding=8)
        fbar.pack(fill="x", padx=8, pady=(6, 4))

        ttk.Label(fbar, text="Поиск:").pack(side="left", padx=(4, 4))
        self.ent_search = ttk.Entry(fbar, width=26)
        self.ent_search.pack(side="left", padx=4)
        self.ent_search.bind("<KeyRelease>", lambda e: self.load_catalog())

        ttk.Label(fbar, text="Категория:").pack(side="left", padx=(10, 4))
        cats = ["Все"] + [c[1] for c in self.db.list_categories()]
        self.cb_cat = ttk.Combobox(fbar, values=cats, state="readonly", width=24)
        self.cb_cat.set("Все")
        self.cb_cat.pack(side="left", padx=4)
        self.cb_cat.bind("<<ComboboxSelected>>", lambda e: self.load_catalog())

        ttk.Label(fbar, text="Тип:").pack(side="left", padx=(10, 4))
        self.cb_type = ttk.Combobox(fbar, values=["Все", "товар", "услуга"], state="readonly", width=10)
        self.cb_type.set("Все")
        self.cb_type.pack(side="left", padx=4)
        self.cb_type.bind("<<ComboboxSelected>>", lambda e: self.load_catalog())

        ttk.Button(fbar, text="Обновить", command=self.load_catalog).pack(side="left", padx=8)

        body = ttk.Frame(self.tab_pos)
        body.pack(fill="both", expand=True, padx=8, pady=4)

        left_col = ttk.Frame(body)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 6))

        cat_frame = ttk.LabelFrame(left_col, text="Каталог путёвок и туристических услуг", padding=6)
        cat_frame.pack(fill="both", expand=True)

        cols = ("ID", "Наименование", "Тип", "Категория", "Цена (тг)", "Мест/Мин")
        self.tree_cat = ttk.Treeview(cat_frame, columns=cols, show="headings", height=11)
        for col, w in zip(cols, [40, 235, 65, 145, 85, 80]):
            self.tree_cat.heading(col, text=col)
            self.tree_cat.column(col, width=w, anchor="center" if col not in ("Наименование", "Категория") else "w")
        self.tree_cat.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(cat_frame, orient="vertical", command=self.tree_cat.yview)
        sb.pack(side="right", fill="y")
        self.tree_cat.configure(yscrollcommand=sb.set)
        self.tree_cat.bind("<<TreeviewSelect>>", self.on_select_product)

        det_frame = ttk.LabelFrame(left_col, text="Подробное описание тура / услуги", padding=8)
        det_frame.pack(fill="x", pady=(6, 0))

        self.lbl_prod_img = tk.Label(det_frame, text="Фото", width=18, height=5, bg="#F1F5F9", relief="solid", bd=1)
        self.lbl_prod_img.pack(side="left", padx=(0, 10))

        det_info = ttk.Frame(det_frame)
        det_info.pack(side="left", fill="both", expand=True)
        self.lbl_prod_title = ttk.Label(det_info, text="Выберите тур или услугу из каталога", font=("Arial", 10, "bold"))
        self.lbl_prod_title.pack(anchor="w")
        self.lbl_prod_desc = ttk.Label(det_info, text="", wraplength=340, justify="left")
        self.lbl_prod_desc.pack(anchor="w", pady=4)

        add_row = ttk.Frame(det_info)
        add_row.pack(anchor="w", pady=4)
        ttk.Label(add_row, text="Путёвок / кол-во:").pack(side="left")
        self.spin_qty = tk.Spinbox(add_row, from_=1, to=30, width=6)
        self.spin_qty.pack(side="left", padx=6)
        tk.Button(add_row, text="+ В корзину", bg="#CCFBF1", font=("Arial", 9, "bold"), command=self.add_to_cart, width=14).pack(side="left", padx=6)

        right_col = ttk.LabelFrame(body, text="Корзина бронирования и оплата", padding=8)
        right_col.pack(side="right", fill="both", expand=False)

        c_cols = ("Наименование", "Кол-во", "Цена", "Сумма")
        self.tree_cart = ttk.Treeview(right_col, columns=c_cols, show="headings", height=10)
        for col, w in zip(c_cols, [185, 55, 70, 80]):
            self.tree_cart.heading(col, text=col)
            self.tree_cart.column(col, width=w, anchor="center" if col != "Наименование" else "w")
        self.tree_cart.pack(fill="both", expand=True)

        cart_btns = ttk.Frame(right_col)
        cart_btns.pack(fill="x", pady=6)
        ttk.Button(cart_btns, text="+1", width=5, command=lambda: self.change_cart_qty(1)).pack(side="left", padx=2)
        ttk.Button(cart_btns, text="-1", width=5, command=lambda: self.change_cart_qty(-1)).pack(side="left", padx=2)
        ttk.Button(cart_btns, text="Удалить позицию", command=self.remove_from_cart).pack(side="left", padx=6)
        ttk.Button(cart_btns, text="Очистить", command=self.clear_cart).pack(side="right")

        pay_frame = ttk.Frame(right_col)
        pay_frame.pack(fill="x", pady=4)
        ttk.Label(pay_frame, text="Скидка:").grid(row=0, column=0, sticky="w", pady=3)
        self.cb_discount = ttk.Combobox(pay_frame, values=["0% (Без скидки)", "5% (Раннее бронирование)", "10% (Семейный / VIP)"], state="readonly", width=26)
        self.cb_discount.current(0)
        self.cb_discount.grid(row=0, column=1, sticky="ew", padx=6, pady=3)
        self.cb_discount.bind("<<ComboboxSelected>>", lambda e: self.refresh_cart())

        ttk.Label(pay_frame, text="Оплата:").grid(row=1, column=0, sticky="w", pady=3)
        self.cb_pay = ttk.Combobox(pay_frame, values=["Банковская карта", "Наличные", "QR / Kaspi"], state="readonly", width=26)
        self.cb_pay.current(0)
        self.cb_pay.grid(row=1, column=1, sticky="ew", padx=6, pady=3)

        self.lbl_totals = ttk.Label(right_col, text="Подытог: 0 тг\nСкидка: 0 тг\nИТОГО: 0 тг", font=("Arial", 10, "bold"), foreground="#0F766E")
        self.lbl_totals.pack(anchor="w", pady=8)

        tk.Button(
            right_col, text="Оформить заказ и выдать ваучер",
            bg="#0F766E", fg="white", font=("Arial", 10, "bold"),
            height=2, command=self.checkout
        ).pack(fill="x", pady=4)

    def build_history_tab(self):
        top = ttk.Frame(self.tab_history, padding=6)
        top.pack(fill="x")
        ttk.Label(top, text="Мои оформленные туры и услуги (двойной клик открывает ваучер/чек):", font=("Arial", 10, "bold")).pack(side="left")
        ttk.Button(top, text="Открыть ваучер", command=self.open_selected_receipt).pack(side="right", padx=4)
        ttk.Button(top, text="Обновить", command=self.load_my_sales).pack(side="right", padx=4)

        cols = ("ID чека", "Дата и время", "Турагент", "Подытог", "Скидка", "Итого (тг)", "Способ оплаты")
        self.tree_hist = ttk.Treeview(self.tab_history, columns=cols, show="headings", height=18)
        for col, w in zip(cols, [70, 150, 160, 95, 85, 105, 130]):
            self.tree_hist.heading(col, text=col)
            self.tree_hist.column(col, width=w, anchor="center")
        self.tree_hist.pack(fill="both", expand=True, padx=8, pady=6)
        self.tree_hist.bind("<Double-1>", lambda e: self.open_selected_receipt())

    def load_catalog(self):
        for r in self.tree_cat.get_children():
            self.tree_cat.delete(r)
        rows = self.db.list_products(self.ent_search.get(), self.cb_cat.get(), self.cb_type.get(), active_only=True)
        for p in rows:
            s_or_d = f"{p[6]} мест" if p[2] == "товар" else f"{p[7]} мин"
            self.tree_cat.insert("", "end", values=(p[0], p[1], p[2], p[3], f"{p[5]:,.0f}", s_or_d))

    def on_select_product(self, event=None):
        sel = self.tree_cat.selection()
        if not sel:
            return
        p = self.db.get_product(self.tree_cat.item(sel[0])["values"][0])
        if not p:
            return
        extra = f"Осталось мест: {p[6]}" if p[2] == "товар" else f"Услуга ({p[7]} мин.)"
        self.lbl_prod_title.config(text=f"{p[1]} — {p[5]:,.0f} тг ({extra})")
        self.lbl_prod_desc.config(text=p[4])
        img = load_tk_image(p[8], size=(130, 86))
        if img:
            self.detail_img = img
            self.lbl_prod_img.config(image=img, text="", width=130, height=86)
        else:
            self.lbl_prod_img.config(image="", text="Нет фото", width=18, height=5)

    def add_to_cart(self):
        sel = self.tree_cat.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите тур или услугу из каталога!")
            return
        pid = self.tree_cat.item(sel[0])["values"][0]
        p = self.db.get_product(pid)
        try:
            qty = int(self.spin_qty.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Внимание", "Количество должно быть положительным целым числом!")
            return

        cur_qty = self.cart[pid]["qty"] if pid in self.cart else 0
        if p[2] == "товар" and (cur_qty + qty) > p[6]:
            messagebox.showwarning("Недостаточно мест", f"По туру «{p[1]}» доступно только {p[6]} мест.")
            return
        if pid in self.cart:
            self.cart[pid]["qty"] += qty
        else:
            self.cart[pid] = {"product_id": pid, "name": p[1], "item_type": p[2], "price": p[5], "stock": p[6], "qty": qty}
        self.refresh_cart()

    def change_cart_qty(self, delta: int):
        sel = self.tree_cart.selection()
        if not sel:
            return
        pid = int(sel[0])
        item = self.cart.get(pid)
        if not item:
            return
        nq = item["qty"] + delta
        if nq <= 0:
            del self.cart[pid]
        elif item["item_type"] == "товар" and nq > item["stock"]:
            messagebox.showwarning("Внимание", f"Доступно только {item['stock']} мест.")
            return
        else:
            item["qty"] = nq
        self.refresh_cart()

    def remove_from_cart(self):
        sel = self.tree_cart.selection()
        if sel and int(sel[0]) in self.cart:
            del self.cart[int(sel[0])]
        self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def _get_discount_rate(self) -> float:
        idx = self.cb_discount.current()
        return [0.0, 0.05, 0.10][idx] if idx in (0, 1, 2) else 0.0

    def refresh_cart(self):
        for r in self.tree_cart.get_children():
            self.tree_cart.delete(r)
        subtotal = 0.0
        for pid, it in self.cart.items():
            lt = it["price"] * it["qty"]
            subtotal += lt
            self.tree_cart.insert("", "end", iid=str(pid), values=(it["name"], it["qty"], f"{it['price']:,.0f}", f"{lt:,.0f}"))
        disc = round(subtotal * self._get_discount_rate(), 2)
        total = round(subtotal - disc, 2)
        self.lbl_totals.config(text=f"Подытог: {subtotal:,.2f} тг\nСкидка: {disc:,.2f} тг\nИТОГО: {total:,.2f} тг")

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Корзина пуста", "Добавьте хотя бы один тур или услугу!")
            return
        items = [{"product_id": pid, "qty": it["qty"]} for pid, it in self.cart.items()]
        try:
            rec = self.db.create_sale(self.user["id"], items, self._get_discount_rate(), self.cb_pay.get())
            self.cart.clear()
            self.refresh_cart()
            self.load_catalog()
            self.load_my_sales()
            show_receipt_window(self, self.db, rec["sale_id"])
        except Exception as e:
            messagebox.showerror("Ошибка оформления", str(e))

    def load_my_sales(self):
        for r in self.tree_hist.get_children():
            self.tree_hist.delete(r)
        for s in self.db.list_sales(cashier_id=self.user["id"]):
            self.tree_hist.insert("", "end", values=(s[0], s[1], s[2], f"{s[3]:,.2f}", f"{s[4]:,.2f}", f"{s[5]:,.2f}", s[6]))

    def open_selected_receipt(self):
        sel = self.tree_hist.selection()
        if sel:
            show_receipt_window(self, self.db, self.tree_hist.item(sel[0])["values"][0])
