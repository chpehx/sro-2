import tkinter as tk
from tkinter import ttk, messagebox
from database import Database
from ui_cashier import CashierWindow
from ui_admin import AdminWindow
from ui_director import DirectorWindow


class TravelAgencyApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("СРО-2 (Вариант 10)  АИС «Туристическое агентство Sharshadym»")
        self.geometry("1120x740")
        self.minsize(980, 660)
        self.configure(bg="#F1F5F9")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"), background="#E2E8F0")
        style.configure("Treeview", font=("Arial", 9), rowheight=24)

        self.db = Database()
        self.current_frame = None
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_login()

    def clear_screen(self):
        if self.current_frame is not None:
            self.current_frame.destroy()
            self.current_frame = None

    def show_login(self):
        self.clear_screen()
        container = tk.Frame(self, bg="#F1F5F9")
        container.pack(fill="both", expand=True)
        self.current_frame = container

        banner = tk.Frame(container, bg="#0F766E", pady=22)
        banner.pack(fill="x")
        tk.Label(banner, text="Туристическое агентство Sharshadym (SQLite + Tkinter)", bg="#0F766E", fg="white", font=("Arial", 18, "bold")).pack()

        card = ttk.LabelFrame(container, text="Авторизация в системе", padding=24)
        card.place(relx=0.5, rely=0.53, anchor="center")

        ttk.Label(card, text="Логин:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w", pady=8, padx=(0, 12))
        self.ent_login = ttk.Entry(card, width=28, font=("Arial", 10)); self.ent_login.grid(row=0, column=1, pady=8); self.ent_login.focus_set()

        ttk.Label(card, text="Пароль:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky="w", pady=8, padx=(0, 12))
        self.ent_pass = ttk.Entry(card, width=28, show="*", font=("Arial", 10)); self.ent_pass.grid(row=1, column=1, pady=8)
        self.ent_pass.bind("<Return>", lambda e: self.try_login())

        tk.Button(card, text="Войти в систему", bg="#0F766E", fg="white", font=("Arial", 10, "bold"), width=24, pady=6, command=self.try_login).grid(row=2, column=0, columnspan=2, pady=(14, 10))

        hint = (
            "Тестовые учётные записи:\n"
            "• Турагент/Кассир: cashier1 / 1234 (Барри Аллен)\n"
            "                     cashier2 / 1234 (Кларк Кент)\n"
            "• Администратор:   admin / admin123 (Брюс Уэйн)\n"
            "• Директор:        director / dir123 (Брюс Бэннер)"
        )
        tk.Label(card, text=hint, font=("Consolas", 9), justify="left", bg="#F8FAFC", fg="#334155", relief="solid", bd=1, padx=10, pady=8).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))

    def try_login(self):
        login, pwd = self.ent_login.get().strip(), self.ent_pass.get().strip()
        if not login or not pwd:
            return messagebox.showwarning("Внимание", "Введите логин и пароль!")
        user, err = self.db.authenticate(login, pwd)
        if err:
            return messagebox.showerror("Ошибка входа", err)
        self.open_role_window(user)

    def open_role_window(self, user: dict):
        self.clear_screen()
        role = user["role"]
        if role == "cashier":
            self.current_frame = CashierWindow(self, self.db, user, self.show_login)
        elif role == "admin":
            self.current_frame = AdminWindow(self, self.db, user, self.show_login)
        elif role == "director":
            self.current_frame = DirectorWindow(self, self.db, user, self.show_login)

    def on_close(self):
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    app = TravelAgencyApp()
    app.mainloop()