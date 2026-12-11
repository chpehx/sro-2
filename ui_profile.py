import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk


def load_tk_image(path: str, size=(110, 110)):
    if not path:
        return None
    if not os.path.exists(path):
        fallback = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", os.path.basename(path))
        if os.path.exists(fallback):
            path = fallback
        else:
            return None
    try:
        img = Image.open(path).convert("RGB")
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None


def show_receipt_window(parent, db, sale_id: int):
    header, items = db.get_sale_details(sale_id)
    if not header:
        messagebox.showerror("Ошибка", f"Операция №{sale_id} не найдена.", parent=parent)
        return

    win = tk.Toplevel(parent)
    win.title(f"Туристический ваучер / Чек № {header[0]}")
    win.geometry("560x480")
    win.resizable(False, False)

    frm = ttk.LabelFrame(win, text="ТУРИСТИЧЕСКОЕ АГЕНТСТВО «SHARSHADYM» • ВАУЧЕР / ЧЕК", padding=12)
    frm.pack(fill="both", expand=True, padx=12, pady=12)

    info_text = (
        f"Номер брони/чека: № {header[0]}\n"
        f"Дата и время:     {header[1]}\n"
        f"Турагент/Кассир:  {header[2]}\n"
        f"Способ оплаты:    {header[6]}"
    )
    tk.Label(frm, text=info_text, font=("Consolas", 10), justify="left", anchor="w").pack(fill="x", pady=(0, 8))

    cols = ("Тур / Услуга", "Тип", "Кол-во", "Цена", "Сумма")
    tree = ttk.Treeview(frm, columns=cols, show="headings", height=8)
    for col, w in zip(cols, [215, 65, 55, 85, 95]):
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor="center" if col != "Тур / Услуга" else "w")
    tree.pack(fill="both", expand=True, pady=6)

    for name, itype, qty, uprice, ltotal in items:
        tree.insert("", "end", values=(name, itype, qty, f"{uprice:,.0f}", f"{ltotal:,.0f}"))

    totals_text = (
        f"Подытог: {header[3]:,.2f} тг   |   "
        f"Скидка: {header[4]:,.2f} тг   |   "
        f"ИТОГО: {header[5]:,.2f} тг"
    )
    tk.Label(frm, text=totals_text, font=("Arial", 10, "bold"), fg="#0F766E").pack(pady=(8, 4))
    ttk.Button(frm, text="Закрыть", command=win.destroy, width=16).pack(pady=4)


class ProfileTab(ttk.Frame):
    def __init__(self, parent, db, user: dict, on_logout):
        super().__init__(parent, padding=15)
        self.db = db
        self.user = user
        self.on_logout = on_logout
        self.avatar_tk = None
        self.avatar_path = user.get("avatar_path", "")

        container = ttk.LabelFrame(self, text="Личный кабинет сотрудника турагентства", padding=16)
        container.pack(fill="both", expand=True, padx=20, pady=10)

        left = ttk.Frame(container)
        left.pack(side="left", padx=20, pady=10, anchor="n")

        self.lbl_avatar = tk.Label(left, text="Нет фото", width=18, height=9, bg="#E2E8F0", relief="solid", bd=1)
        self.lbl_avatar.pack(pady=(0, 10))
        ttk.Button(left, text="Изменить аватар", command=self.choose_avatar, width=18).pack()

        right = ttk.Frame(container)
        right.pack(side="left", fill="both", expand=True, padx=20, pady=10)

        role_names = {"cashier": "Кассир / Турагент", "admin": "Администратор", "director": "Директор"}
        for idx, (k, v) in enumerate([
            ("ФИО:", user["full_name"]), ("ИИН:", user["iin"]), ("Пол:", user["gender"]),
            ("Телефон:", user["phone"]), ("Роль в системе:", role_names.get(user["role"], user["role"])),
            ("Статус:", "Активен" if user["status"] == "active" else "Заблокирован"),
            ("Дата регистрации:", user["created_at"]),
        ]):
            ttk.Label(right, text=k, font=("Arial", 10, "bold")).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 10))
            ttk.Label(right, text=v, font=("Arial", 10)).grid(row=idx, column=1, sticky="w", pady=4)

        ttk.Separator(right, orient="horizontal").grid(row=7, column=0, columnspan=2, sticky="ew", pady=12)

        ttk.Label(right, text="Новый логин:", font=("Arial", 10, "bold")).grid(row=8, column=0, sticky="w", pady=4)
        self.ent_login = ttk.Entry(right, width=28)
        self.ent_login.insert(0, user["login"])
        self.ent_login.grid(row=8, column=1, sticky="w", pady=4)

        ttk.Label(right, text="Новый пароль (пусто = не менять):", font=("Arial", 10, "bold")).grid(row=9, column=0, sticky="w", pady=4)
        self.ent_pass = ttk.Entry(right, width=28, show="*")
        self.ent_pass.grid(row=9, column=1, sticky="w", pady=4)

        btns = ttk.Frame(right)
        btns.grid(row=10, column=0, columnspan=2, sticky="w", pady=14)
        tk.Button(btns, text="Сохранить профиль", bg="#CCFBF1", font=("Arial", 10, "bold"), command=self.save_profile, width=18).pack(side="left", padx=(0, 10))
        tk.Button(btns, text="Выйти из аккаунта", bg="#FEE2E2", font=("Arial", 10, "bold"), command=self.on_logout, width=18).pack(side="left")

        self.refresh_avatar()

    def refresh_avatar(self):
        img = load_tk_image(self.avatar_path, size=(140, 140))
        if img:
            self.avatar_tk = img
            self.lbl_avatar.config(image=img, text="", width=140, height=140)
        else:
            self.lbl_avatar.config(image="", text="Аватар\nотсутствует", width=18, height=9)

    def choose_avatar(self):
        path = filedialog.askopenfilename(title="Выберите изображение аватара", filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp")])
        if not path:
            return
        if not os.path.exists(path) or load_tk_image(path, size=(140, 140)) is None:
            messagebox.showerror("Ошибка", "Неверный файл или формат изображения!")
            return
        self.avatar_path = path
        self.refresh_avatar()

    def save_profile(self):
        new_login, new_pass = self.ent_login.get().strip(), self.ent_pass.get().strip()
        if not new_login:
            messagebox.showwarning("Внимание", "Логин не может быть пустым!")
            return
        try:
            self.db.update_own_profile(self.user["id"], new_login, new_pass, self.avatar_path)
            self.user["login"] = new_login
            self.user["avatar_path"] = self.avatar_path
            self.ent_pass.delete(0, tk.END)
            messagebox.showinfo("Успех", "Данные профиля обновлены!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось обновить профиль:\n{e}")
