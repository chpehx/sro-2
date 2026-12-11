import csv
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from ui_profile import ProfileTab, show_receipt_window


class DirectorWindow(tk.Frame):
    def __init__(self, parent, db, user: dict, on_logout):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.on_logout = on_logout
        self.canvas = None
        self.pack(fill="both", expand=True)

        header = tk.Frame(self, bg="#6D28D9", height=48)
        header.pack(fill="x")
        tk.Label(
            header,
            text=f"  Турагентство «Sharshadym» • Аналитика директора: {user['full_name']} ({user['login']})",
            bg="#6D28D9", fg="white", font=("Arial", 11, "bold")
        ).pack(side="left", pady=10)
        tk.Button(header, text="Выйти", bg="#EF4444", fg="white", relief="flat", command=on_logout, padx=12).pack(side="right", padx=12, pady=8)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_dash = ttk.Frame(self.nb)
        self.tab_ops = ttk.Frame(self.nb)
        self.tab_profile = ProfileTab(self.nb, self.db, self.user, self.on_logout)

        self.nb.add(self.tab_dash, text="  Аналитика и графики  ")
        self.nb.add(self.tab_ops, text="  Все заказы и ваучеры  ")
        self.nb.add(self.tab_profile, text="  Личный кабинет  ")

        self.build_dashboard_tab()
        self.build_ops_tab()
        self.set_period("month")

    def build_dashboard_tab(self):
        pbar = ttk.LabelFrame(self.tab_dash, text="Период анализа", padding=6)
        pbar.pack(fill="x", padx=8, pady=4)
        ttk.Button(pbar, text="За день", command=lambda: self.set_period("day")).pack(side="left", padx=3)
        ttk.Button(pbar, text="За неделю", command=lambda: self.set_period("week")).pack(side="left", padx=3)
        ttk.Button(pbar, text="За месяц", command=lambda: self.set_period("month")).pack(side="left", padx=3)
        ttk.Label(pbar, text="   С:").pack(side="left", padx=(10, 3))
        self.ent_from = ttk.Entry(pbar, width=12); self.ent_from.pack(side="left", padx=2)
        ttk.Label(pbar, text="По:").pack(side="left", padx=(6, 3))
        self.ent_to = ttk.Entry(pbar, width=12); self.ent_to.pack(side="left", padx=2)
        tk.Button(pbar, text="Применить", bg="#EDE9FE", font=("Arial", 9, "bold"), command=self.refresh_analytics).pack(side="left", padx=8)
        tk.Button(pbar, text="Экспорт CSV", bg="#DCFCE7", command=self.export_csv).pack(side="right", padx=4)

        kpi_frame = ttk.Frame(self.tab_dash); kpi_frame.pack(fill="x", padx=8, pady=4)
        self.kpi_vars = [tk.StringVar() for _ in range(5)]
        for i, (t, bg) in enumerate(zip(
            ["Общая выручка", "Прибыль (прод. - закуп)", "Количество сделок", "Средний чек", "Продано позиций"],
            ["#EFF6FF", "#DCFCE7", "#ECFDF5", "#FEF3C7", "#F5F3FF"],
        )):
            c = tk.Frame(kpi_frame, bg=bg, relief="solid", bd=1, padx=10, pady=8)
            c.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(c, text=t, bg=bg, font=("Arial", 9, "bold"), fg="#475569").pack(anchor="w")
            tk.Label(c, textvariable=self.kpi_vars[i], bg=bg, font=("Arial", 12, "bold"), fg="#0F172A").pack(anchor="w")

        content = ttk.Frame(self.tab_dash); content.pack(fill="both", expand=True, padx=8, pady=4)
        self.chart_frame = ttk.LabelFrame(content, text="Визуализация показателей (Matplotlib)", padding=4)
        self.chart_frame.pack(side="left", fill="both", expand=True, padx=(0, 6))

        right = ttk.LabelFrame(content, text="Рейтинг популярных туров и услуг", padding=6)
        right.pack(side="right", fill="y")
        cols = ("Тур / Услуга", "Тип", "Кол-во", "Выручка (тг)", "Прибыль (тг)")
        self.tree_top = ttk.Treeview(right, columns=cols, show="headings", height=16)
        for c, w in zip(cols, [135, 46, 52, 82, 82]):
            self.tree_top.heading(c, text=c); self.tree_top.column(c, width=w, minwidth=40, anchor="center" if c != "Тур / Услуга" else "w")
        self.tree_top.pack(fill="both", expand=True)

    def set_period(self, mode: str):
        today = datetime.now().date()
        d_from = today if mode == "day" else (today - timedelta(days=7 if mode == "week" else 30))
        self.ent_from.delete(0, tk.END); self.ent_from.insert(0, d_from.strftime("%Y-%m-%d"))
        self.ent_to.delete(0, tk.END); self.ent_to.insert(0, today.strftime("%Y-%m-%d"))
        self.refresh_analytics()

    def refresh_analytics(self):
        d_from, d_to = self.ent_from.get().strip(), self.ent_to.get().strip()
        try:
            datetime.strptime(d_from, "%Y-%m-%d"); datetime.strptime(d_to, "%Y-%m-%d")
        except ValueError:
            return messagebox.showwarning("Ошибка формата", "Даты должны быть в формате ГГГГ-ММ-ДД!")
        data = self.db.get_analytics(d_from, d_to)
        self.kpi_vars[0].set(f"{data['total_revenue']:,.0f} тг")
        self.kpi_vars[1].set(f"{data['total_profit']:,.0f} тг")
        self.kpi_vars[2].set(f"{data['ops_count']}")
        self.kpi_vars[3].set(f"{data['avg_check']:,.0f} тг")
        self.kpi_vars[4].set(f"{data['total_qty']} шт")
        for r in self.tree_top.get_children():
            self.tree_top.delete(r)
        for it in data["top_items"]:
            self.tree_top.insert("", "end", values=(it[0], it[1], it[2], f"{it[3]:,.0f}", f"{it[4]:,.0f}"))
        self.draw_charts(data)
        self.load_all_ops(d_from, d_to)

    def draw_charts(self, data: dict):
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        fig = Figure(figsize=(6.65, 4.8), dpi=95)
        fig.patch.set_facecolor("#FFFFFF")

        ax1 = fig.add_subplot(2, 2, (1, 2))
        if data["daily"]:
            dates = [r[0][5:] for r in data["daily"]]
            revs = [r[1] / 1000.0 for r in data["daily"]]
            profs = [r[2] / 1000.0 for r in data["daily"]]
            ax1.plot(dates, revs, marker="o", color="#0F766E", linewidth=2, label="Выручка")
            ax1.fill_between(range(len(dates)), revs, color="#CCFBF1", alpha=0.55)
            ax1.plot(dates, profs, marker="s", color="#16A34A", linewidth=2, linestyle="--", label="Прибыль")
            ax1.set_title("Ежедневная выручка и прибыль (тыс. тг)", fontsize=9, fontweight="bold")
            ax1.legend(fontsize=7, loc="upper left")
            ax1.tick_params(labelsize=8); ax1.grid(True, ls="--", alpha=0.4)

        ax2 = fig.add_subplot(2, 2, 3)
        if data["by_category"]:
            labels = [r[0][:14] + (".." if len(r[0]) > 14 else "") for r in data["by_category"]]
            ax2.pie([r[1] for r in data["by_category"]], labels=labels, autopct="%1.0f%%", textprops={"fontsize": 7})
            ax2.set_title("Доля по категориям туров", fontsize=9, fontweight="bold")

        ax3 = fig.add_subplot(2, 2, 4)
        if data["by_cashier"]:
            names = [r[0] for r in data["by_cashier"]]
            revs = [r[2] / 1000.0 for r in data["by_cashier"]]
            profs = [r[3] / 1000.0 for r in data["by_cashier"]]
            xs = list(range(len(names)))
            w = 0.36
            ax3.bar([x - w / 2 for x in xs], revs, width=w, color="#1D4ED8", label="Выручка")
            ax3.bar([x + w / 2 for x in xs], profs, width=w, color="#16A34A", label="Прибыль")
            ax3.set_xticks(xs)
            ax3.set_xticklabels(names, fontsize=8)
            ax3.set_title("Выручка и прибыль кассиров (тыс. тг)", fontsize=8.5, fontweight="bold")
            ax3.legend(fontsize=7, loc="upper right")
            ax3.tick_params(labelsize=8); ax3.grid(axis="y", ls="--", alpha=0.4)

        fig.tight_layout(pad=1.4)
        self.canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile="travel_sales_report.csv")
        if path:
            rows = self.db.list_sales_with_profit(date_from=self.ent_from.get().strip(), date_to=self.ent_to.get().strip())
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["ID", "Дата", "Турагент", "Подытог", "Скидка", "Итого (Выручка)", "Прибыль", "Оплата"])
                w.writerows(rows)
            messagebox.showinfo("Экспорт", f"Отчёт сохранён:\n{path}")

    def build_ops_tab(self):
        bar = ttk.Frame(self.tab_ops, padding=8); bar.pack(fill="x")
        ttk.Label(bar, text="Все заказы за период (двойной клик открывает ваучер):", font=("Arial", 10, "bold")).pack(side="left")
        ttk.Button(bar, text="Открыть ваучер", command=self.open_op).pack(side="right")
        cols = ("ID чека", "Дата и время", "Турагент", "Подытог", "Скидка", "Итого (тг)", "Прибыль (тг)", "Оплата")
        self.tree_ops = ttk.Treeview(self.tab_ops, columns=cols, show="headings", height=18)
        for c, w in zip(cols, [65, 145, 145, 88, 80, 98, 98, 120]):
            self.tree_ops.heading(c, text=c); self.tree_ops.column(c, width=w, anchor="center")
        self.tree_ops.pack(fill="both", expand=True, padx=8, pady=6)
        self.tree_ops.bind("<Double-1>", lambda e: self.open_op())

    def load_all_ops(self, d_from, d_to):
        for r in self.tree_ops.get_children():
            self.tree_ops.delete(r)
        for s in self.db.list_sales_with_profit(date_from=d_from, date_to=d_to):
            self.tree_ops.insert("", "end", values=(s[0], s[1], s[2], f"{s[3]:,.2f}", f"{s[4]:,.2f}", f"{s[5]:,.2f}", f"{s[6]:,.2f}", s[7]))

    def open_op(self):
        sel = self.tree_ops.selection()
        if sel:
            show_receipt_window(self, self.db, self.tree_ops.item(sel[0])["values"][0])
