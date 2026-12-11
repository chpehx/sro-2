import os
import sqlite3
import hashlib
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "travel_agency.db")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def compute_sale_price(purchase_price: float, markup_pct: float) -> float:
    """Вычисляемое поле «цена продажи» по формуле: цена_закупа * (1 + наценка / 100)."""
    return round(float(purchase_price) * (1.0 + float(markup_pct) / 100.0), 2)


class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.seed_initial_data()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS Users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            iin TEXT NOT NULL,
            gender TEXT NOT NULL,
            phone TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('cashier', 'admin', 'director')),
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'blocked')),
            avatar_path TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS ProductsServices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            item_type TEXT NOT NULL CHECK(item_type IN ('товар', 'услуга')),
            category_id INTEGER NOT NULL,
            description TEXT DEFAULT '',
            purchase_price REAL NOT NULL DEFAULT 0 CHECK(purchase_price >= 0),
            markup_pct REAL NOT NULL DEFAULT 0 CHECK(markup_pct >= 0),
            price REAL NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            duration_min INTEGER NOT NULL DEFAULT 0,
            image_path TEXT DEFAULT '',
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (category_id) REFERENCES Categories(id) ON UPDATE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cashier_id INTEGER NOT NULL,
            sale_date TEXT NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL DEFAULT 0,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            FOREIGN KEY (cashier_id) REFERENCES Users(id)
        );

        CREATE TABLE IF NOT EXISTS SaleItems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            purchase_price REAL NOT NULL DEFAULT 0,
            unit_price REAL NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES Sales(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES ProductsServices(id)
        );

        CREATE TABLE IF NOT EXISTS Payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            method TEXT NOT NULL,
            amount REAL NOT NULL,
            paid_at TEXT NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES Sales(id) ON DELETE CASCADE
        );
        """)
        self.conn.commit()
        self._ensure_pricing_columns()

    def _ensure_pricing_columns(self):
        cur = self.conn.cursor()
        prod_cols = {r[1] for r in cur.execute("PRAGMA table_info(ProductsServices)").fetchall()}
        if "purchase_price" not in prod_cols:
            cur.execute("ALTER TABLE ProductsServices ADD COLUMN purchase_price REAL NOT NULL DEFAULT 0")
        if "markup_pct" not in prod_cols:
            cur.execute("ALTER TABLE ProductsServices ADD COLUMN markup_pct REAL NOT NULL DEFAULT 0")

        si_cols = {r[1] for r in cur.execute("PRAGMA table_info(SaleItems)").fetchall()}
        if "purchase_price" not in si_cols:
            cur.execute("ALTER TABLE SaleItems ADD COLUMN purchase_price REAL NOT NULL DEFAULT 0")

        defaults_by_price = {
            420000.0: (350000.0, 20.0),
            510000.0: (425000.0, 20.0),
            385000.0: (350000.0, 10.0),
            690000.0: (575000.0, 20.0),
            245000.0: (196000.0, 25.0),
            48000.0: (40000.0, 20.0),
            95000.0: (76000.0, 25.0),
            55000.0: (50000.0, 10.0),
            12500.0: (10000.0, 25.0),
            35000.0: (28000.0, 25.0),
        }
        for pid, pr in cur.execute("SELECT id, price FROM ProductsServices WHERE purchase_price = 0 AND price > 0").fetchall():
            pp, mk = defaults_by_price.get(float(pr), (round(float(pr) / 1.2, 2), 20.0))
            cur.execute("UPDATE ProductsServices SET purchase_price=?, markup_pct=? WHERE id=?", (pp, mk, pid))

        cur.execute("""
            UPDATE SaleItems
            SET purchase_price = COALESCE((SELECT p.purchase_price FROM ProductsServices p WHERE p.id = SaleItems.product_id), 0)
            WHERE purchase_price = 0
        """)
        self.conn.commit()

    def seed_initial_data(self):
        cur = self.conn.cursor()
        if cur.execute("SELECT COUNT(*) FROM Users").fetchone()[0] > 0:
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        users = [
            ("Брюс Уэйн", "040512550123", "Мужской", "+7 701 555 0101", "admin", hash_password("admin123"), "admin", "active", os.path.join(ASSETS_DIR, "avatar_admin.png"), now_str),
            ("Барри Аллен", "010815550234", "Мужской", "+7 702 555 0202", "cashier1", hash_password("1234"), "cashier", "active", os.path.join(ASSETS_DIR, "avatar_cashier1.png"), now_str),
            ("Кларк Кент", "021120550345", "Мужской", "+7 705 555 0303", "cashier2", hash_password("1234"), "cashier", "active", os.path.join(ASSETS_DIR, "avatar_cashier2.png"), now_str),
            ("Брюс Бэннер", "850310350456", "Мужской", "+7 707 555 0404", "director", hash_password("dir123"), "director", "active", os.path.join(ASSETS_DIR, "avatar_director.png"), now_str),
        ]
        cur.executemany("""
            INSERT INTO Users (full_name, iin, gender, phone, login, password_hash, role, status, avatar_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, users)

        categories = [
            ("Пляжные туры", "Морские курорты: Турция, ОАЭ, Египет (All Inclusive)"),
            ("Экскурсионные туры", "Европа и Стамбул: авторские и групповые маршруты"),
            ("Эко-туры по Казахстану", "Природные парки: Кольсай, Каинды, Чарын, Шымбулак"),
            ("Визы и страхование", "Консультация, подача документов и медстраховка туриста"),
            ("VIP-трансфер и гиды", "Индивидуальный трансфер и персональное сопровождение"),
        ]
        cur.executemany("INSERT INTO Categories (name, description) VALUES (?, ?)", categories)
        cat_map = {row[1]: row[0] for row in cur.execute("SELECT id, name FROM Categories").fetchall()}

        products = [
            ("Тур в Анталью (5 stars, All Inclusive, 7 ноч.)", "товар", cat_map["Пляжные туры"], "Прямой перелёт Алматы–Анталья, отель 5 stars на первой линии.", 350000.0, 20.0, 420000.0, 18, 0, os.path.join(ASSETS_DIR, "tour_antalya.png"), 1),
            ("Тур в Дубай (ОАЭ, Marina 4 stars, 6 ноч.)", "товар", cat_map["Пляжные туры"], "Проживание в районе Dubai Marina, завтраки и трансфер.", 425000.0, 20.0, 510000.0, 14, 0, os.path.join(ASSETS_DIR, "tour_dubai.png"), 1),
            ("Тур в Шарм-эль-Шейх (Египет, 5stars, 7 ноч.)", "товар", cat_map["Пляжные туры"], "Курорт Красного моря, система «всё включено», дайвинг-зона.", 350000.0, 10.0, 385000.0, 22, 0, os.path.join(ASSETS_DIR, "tour_egypt.png"), 1),
            ("Евротур: Париж – Рим – Барселона (10 дн.)", "товар", cat_map["Экскурсионные туры"], "Групповой экскурсионный тур по 3 столицам с русскоязычным гидом.", 575000.0, 20.0, 690000.0, 10, 0, os.path.join(ASSETS_DIR, "tour_europe.png"), 1),
            ("Тур в Стамбул (Уикенд + Босфор, 4 дня)", "товар", cat_map["Экскурсионные туры"], "Исторический центр Султанахмет, отель 4 stars, прогулка по Босфору.", 196000.0, 25.0, 245000.0, 25, 0, os.path.join(ASSETS_DIR, "tour_istanbul.png"), 1),
            ("Кольсай, Каинды и Чарынский каньон (2 дня)", "товар", cat_map["Эко-туры по Казахстану"], "Эко-тур с ночёвкой в гостевых домиках в Саты и питанием.", 40000.0, 20.0, 48000.0, 35, 0, os.path.join(ASSETS_DIR, "tour_kz_eco.png"), 1),
            ("Горный уикенд на Шымбулак / Алматы (3 дня)", "товар", cat_map["Эко-туры по Казахстану"], "Проживание в высокогорном шале и ски-пасс на канатку.", 76000.0, 25.0, 95000.0, 20, 0, os.path.join(ASSETS_DIR, "tour_kz_eco.png"), 1),
            ("Оформление шенгенской визы (под ключ)", "услуга", cat_map["Визы и страхование"], "Проверка анкеты, бронь для консульства и запись на биометрию.", 50000.0, 10.0, 55000.0, 0, 60, os.path.join(ASSETS_DIR, "service_visa.png"), 1),
            ("Туристическая медстраховка (50 000 €)", "услуга", cat_map["Визы и страхование"], "Полис на весь срок поездки с покрытием активного отдыха.", 10000.0, 25.0, 12500.0, 0, 15, os.path.join(ASSETS_DIR, "service_visa.png"), 1),
            ("VIP-трансфер из аэропорта + гид", "услуга", cat_map["VIP-трансфер и гиды"], "Бизнес-авто от трапа до отеля и индивидуальная экскурсия.", 28000.0, 25.0, 35000.0, 0, 180, os.path.join(ASSETS_DIR, "service_transfer.png"), 1),
        ]
        cur.executemany("""
            INSERT INTO ProductsServices (name, item_type, category_id, description, purchase_price, markup_pct, price, stock, duration_min, image_path, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, products)

        c1_id = cur.execute("SELECT id FROM Users WHERE login='cashier1'").fetchone()[0]
        c2_id = cur.execute("SELECT id FROM Users WHERE login='cashier2'").fetchone()[0]
        prod_rows = cur.execute("SELECT id, price, purchase_price FROM ProductsServices").fetchall()

        sample_orders = [
            (9, c1_id, "Банковская карта", 0.0, [(0, 2), (8, 2)]),
            (8, c2_id, "QR / Kaspi", 0.05, [(1, 1), (9, 1)]),
            (7, c1_id, "Банковская карта", 0.0, [(3, 1), (7, 1), (8, 1)]),
            (5, c2_id, "Наличные", 0.0, [(5, 3), (8, 3)]),
            (4, c1_id, "QR / Kaspi", 0.10, [(2, 2), (9, 1)]),
            (3, c2_id, "Банковская карта", 0.0, [(4, 2), (8, 2)]),
            (2, c1_id, "QR / Kaspi", 0.0, [(6, 2), (9, 1)]),
            (1, c2_id, "Банковская карта", 0.05, [(0, 1), (7, 1)]),
            (0, c1_id, "Банковская карта", 0.0, [(1, 2), (8, 2)]),
            (0, c2_id, "Наличные", 0.0, [(5, 4), (9, 1)]),
        ]
        for days_ago, cid, method, disc_rate, items in sample_orders:
            dt = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
            subtotal = sum(prod_rows[idx][1] * qty for idx, qty in items)
            discount = round(subtotal * disc_rate, 2)
            total = round(subtotal - discount, 2)
            cur.execute("""
                INSERT INTO Sales (cashier_id, sale_date, subtotal, discount, total, payment_method)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (cid, dt, subtotal, discount, total, method))
            sale_id = cur.lastrowid
            for idx, qty in items:
                pid, uprice, pprice = prod_rows[idx]
                cur.execute("""
                    INSERT INTO SaleItems (sale_id, product_id, quantity, purchase_price, unit_price, line_total)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (sale_id, pid, qty, pprice, uprice, uprice * qty))
            cur.execute("""
                INSERT INTO Payments (sale_id, method, amount, paid_at)
                VALUES (?, ?, ?, ?)
            """, (sale_id, method, total, dt))

        self.conn.commit()

    def authenticate(self, login: str, password: str):
        row = self.conn.execute("""
            SELECT id, full_name, iin, gender, phone, login, password_hash, role, status, avatar_path, created_at
            FROM Users WHERE login = ?
        """, (login.strip(),)).fetchone()
        if not row:
            return None, "Пользователь с таким логином не найден."
        if row[6] != hash_password(password):
            return None, "Неверный пароль."
        if row[8] != "active":
            return None, "Учётная запись заблокирована администратором."
        return {
            "id": row[0], "full_name": row[1], "iin": row[2], "gender": row[3],
            "phone": row[4], "login": row[5], "role": row[7], "status": row[8],
            "avatar_path": row[9], "created_at": row[10]
        }, ""

    def get_user_by_id(self, user_id: int):
        row = self.conn.execute("""
            SELECT id, full_name, iin, gender, phone, login, role, status, avatar_path, created_at
            FROM Users WHERE id = ?
        """, (user_id,)).fetchone()
        if not row:
            return None
        return {
            "id": row[0], "full_name": row[1], "iin": row[2], "gender": row[3],
            "phone": row[4], "login": row[5], "role": row[6], "status": row[7],
            "avatar_path": row[8], "created_at": row[9]
        }

    def update_own_profile(self, user_id: int, new_login: str, new_password: str, avatar_path: str):
        if new_password:
            self.conn.execute("UPDATE Users SET login=?, password_hash=?, avatar_path=? WHERE id=?",
                              (new_login.strip(), hash_password(new_password), avatar_path, user_id))
        else:
            self.conn.execute("UPDATE Users SET login=?, avatar_path=? WHERE id=?",
                              (new_login.strip(), avatar_path, user_id))
        self.conn.commit()

    def list_users(self, search: str = "", role_filter: str = "Все"):
        q = "SELECT id, full_name, iin, gender, phone, login, role, status, avatar_path, created_at FROM Users WHERE 1=1"
        params = []
        if search.strip():
            s = f"%{search.strip()}%"
            q += " AND (full_name LIKE ? OR login LIKE ? OR iin LIKE ?)"
            params.extend([s, s, s])
        if role_filter != "Все":
            q += " AND role = ?"
            params.append(role_filter)
        return self.conn.execute(q + " ORDER BY id", params).fetchall()

    def add_user(self, full_name, iin, gender, phone, login, password, role, status, avatar_path):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute("""
            INSERT INTO Users (full_name, iin, gender, phone, login, password_hash, role, status, avatar_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (full_name, iin, gender, phone, login, hash_password(password), role, status, avatar_path, now_str))
        self.conn.commit()

    def update_user(self, user_id, full_name, iin, gender, phone, login, password, role, status, avatar_path):
        if password:
            self.conn.execute("""
                UPDATE Users SET full_name=?, iin=?, gender=?, phone=?, login=?, password_hash=?, role=?, status=?, avatar_path=?
                WHERE id=?
            """, (full_name, iin, gender, phone, login, hash_password(password), role, status, avatar_path, user_id))
        else:
            self.conn.execute("""
                UPDATE Users SET full_name=?, iin=?, gender=?, phone=?, login=?, role=?, status=?, avatar_path=?
                WHERE id=?
            """, (full_name, iin, gender, phone, login, role, status, avatar_path, user_id))
        self.conn.commit()

    def toggle_user_status(self, user_id: int):
        row = self.conn.execute("SELECT status FROM Users WHERE id=?", (user_id,)).fetchone()
        if not row:
            return
        new_status = "blocked" if row[0] == "active" else "active"
        self.conn.execute("UPDATE Users SET status=? WHERE id=?", (new_status, user_id))
        self.conn.commit()
        return new_status

    def list_categories(self):
        return self.conn.execute("SELECT id, name, description FROM Categories ORDER BY id").fetchall()

    def add_category(self, name: str, description: str):
        self.conn.execute("INSERT INTO Categories (name, description) VALUES (?, ?)", (name.strip(), description.strip()))
        self.conn.commit()

    def update_category(self, cat_id: int, name: str, description: str):
        self.conn.execute("UPDATE Categories SET name=?, description=? WHERE id=?", (name.strip(), description.strip(), cat_id))
        self.conn.commit()

    def delete_category(self, cat_id: int):
        if self.conn.execute("SELECT COUNT(*) FROM ProductsServices WHERE category_id=?", (cat_id,)).fetchone()[0] > 0:
            raise ValueError("Нельзя удалить категорию, так как к ней привязаны туры или услуги!")
        self.conn.execute("DELETE FROM Categories WHERE id=?", (cat_id,))
        self.conn.commit()

    def list_products(self, search: str = "", category_name: str = "Все", item_type: str = "Все", active_only: bool = True):
        q = """
            SELECT p.id, p.name, p.item_type, c.name, p.description, p.price, p.stock, p.duration_min, p.image_path, p.is_active, p.purchase_price, p.markup_pct
            FROM ProductsServices p JOIN Categories c ON p.category_id = c.id WHERE 1=1
        """
        params = []
        if active_only:
            q += " AND p.is_active = 1"
        if search.strip():
            s = f"%{search.strip()}%"
            q += " AND (p.name LIKE ? OR p.description LIKE ?)"
            params.extend([s, s])
        if category_name != "Все":
            q += " AND c.name = ?"
            params.append(category_name)
        if item_type != "Все":
            q += " AND p.item_type = ?"
            params.append(item_type)
        return self.conn.execute(q + " ORDER BY p.id", params).fetchall()

    def get_product(self, prod_id: int):
        return self.conn.execute("""
            SELECT p.id, p.name, p.item_type, c.name, p.description, p.price, p.stock, p.duration_min, p.image_path, p.is_active, p.category_id, p.purchase_price, p.markup_pct
            FROM ProductsServices p JOIN Categories c ON p.category_id = c.id WHERE p.id = ?
        """, (prod_id,)).fetchone()

    def add_product(self, name, item_type, category_id, description, purchase_price, markup_pct, stock, duration_min, image_path, is_active=1):
        price = compute_sale_price(purchase_price, markup_pct)
        self.conn.execute("""
            INSERT INTO ProductsServices (name, item_type, category_id, description, purchase_price, markup_pct, price, stock, duration_min, image_path, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, item_type, category_id, description, purchase_price, markup_pct, price, stock, duration_min, image_path, is_active))
        self.conn.commit()

    def update_product(self, prod_id, name, item_type, category_id, description, purchase_price, markup_pct, stock, duration_min, image_path, is_active):
        price = compute_sale_price(purchase_price, markup_pct)
        self.conn.execute("""
            UPDATE ProductsServices
            SET name=?, item_type=?, category_id=?, description=?, purchase_price=?, markup_pct=?, price=?, stock=?, duration_min=?, image_path=?, is_active=?
            WHERE id=?
        """, (name, item_type, category_id, description, purchase_price, markup_pct, price, stock, duration_min, image_path, is_active, prod_id))
        self.conn.commit()

    def toggle_product_active(self, prod_id: int):
        row = self.conn.execute("SELECT is_active FROM ProductsServices WHERE id=?", (prod_id,)).fetchone()
        if not row:
            return
        new_val = 0 if row[0] == 1 else 1
        self.conn.execute("UPDATE ProductsServices SET is_active=? WHERE id=?", (new_val, prod_id))
        self.conn.commit()
        return new_val

    def create_sale(self, cashier_id: int, cart_items: list, discount_rate: float, payment_method: str):
        if not cart_items:
            raise ValueError("Корзина пуста!")
        cur = self.conn.cursor()
        try:
            cur.execute("BEGIN")
            subtotal = 0.0
            resolved = []
            for item in cart_items:
                pid, qty = item["product_id"], int(item["qty"])
                if qty <= 0:
                    raise ValueError("Количество должно быть больше нуля!")
                row = cur.execute("SELECT name, item_type, purchase_price, price, stock, is_active FROM ProductsServices WHERE id=?", (pid,)).fetchone()
                if not row:
                    raise ValueError(f"Позиция ID={pid} не найдена.")
                name, itype, pprice, price, stock, active = row
                if not active:
                    raise ValueError(f"Позиция «{name}» в архиве и недоступна для продажи.")
                if itype == "товар":
                    if stock < qty:
                        raise ValueError(f"Недостаточно мест/путёвок для «{name}» (доступно: {stock}, запрошено: {qty}).")
                    cur.execute("UPDATE ProductsServices SET stock = stock - ? WHERE id = ?", (qty, pid))
                lt = round(price * qty, 2)
                subtotal += lt
                resolved.append((pid, name, itype, qty, pprice, price, lt))

            discount = round(subtotal * discount_rate, 2)
            total = round(subtotal - discount, 2)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("INSERT INTO Sales (cashier_id, sale_date, subtotal, discount, total, payment_method) VALUES (?, ?, ?, ?, ?, ?)",
                        (cashier_id, now_str, subtotal, discount, total, payment_method))
            sale_id = cur.lastrowid
            for pid, _n, _t, qty, pprice, price, lt in resolved:
                cur.execute("INSERT INTO SaleItems (sale_id, product_id, quantity, purchase_price, unit_price, line_total) VALUES (?, ?, ?, ?, ?, ?)",
                            (sale_id, pid, qty, pprice, price, lt))
            cur.execute("INSERT INTO Payments (sale_id, method, amount, paid_at) VALUES (?, ?, ?, ?)",
                        (sale_id, payment_method, total, now_str))
            self.conn.commit()
            return {"sale_id": sale_id, "sale_date": now_str, "subtotal": subtotal, "discount": discount, "total": total, "payment_method": payment_method, "items": resolved}
        except Exception:
            self.conn.rollback()
            raise

    def list_sales(self, cashier_id: int = None, date_from: str = None, date_to: str = None):
        q = "SELECT s.id, s.sale_date, u.full_name, s.subtotal, s.discount, s.total, s.payment_method FROM Sales s JOIN Users u ON s.cashier_id = u.id WHERE 1=1"
        params = []
        if cashier_id is not None:
            q += " AND s.cashier_id = ?"
            params.append(cashier_id)
        if date_from:
            q += " AND date(s.sale_date) >= date(?)"
            params.append(date_from)
        if date_to:
            q += " AND date(s.sale_date) <= date(?)"
            params.append(date_to)
        return self.conn.execute(q + " ORDER BY s.id DESC", params).fetchall()

    def list_sales_with_profit(self, date_from: str = None, date_to: str = None):
        q = """
            SELECT s.id, s.sale_date, u.full_name, s.subtotal, s.discount, s.total,
                   COALESCE((SELECT SUM(si.quantity * (si.unit_price - si.purchase_price)) FROM SaleItems si WHERE si.sale_id = s.id), 0),
                   s.payment_method
            FROM Sales s JOIN Users u ON s.cashier_id = u.id WHERE 1=1
        """
        params = []
        if date_from:
            q += " AND date(s.sale_date) >= date(?)"
            params.append(date_from)
        if date_to:
            q += " AND date(s.sale_date) <= date(?)"
            params.append(date_to)
        return self.conn.execute(q + " ORDER BY s.id DESC", params).fetchall()

    def get_sale_details(self, sale_id: int):
        h = self.conn.execute("""
            SELECT s.id, s.sale_date, u.full_name, s.subtotal, s.discount, s.total, s.payment_method
            FROM Sales s JOIN Users u ON s.cashier_id = u.id WHERE s.id = ?
        """, (sale_id,)).fetchone()
        items = self.conn.execute("""
            SELECT p.name, p.item_type, si.quantity, si.unit_price, si.line_total
            FROM SaleItems si JOIN ProductsServices p ON si.product_id = p.id WHERE si.sale_id = ?
        """, (sale_id,)).fetchall()
        return h, items

    def get_analytics(self, date_from: str, date_to: str):
        cur = self.conn.cursor()
        kpi = cur.execute("SELECT COUNT(*), COALESCE(SUM(total), 0), COALESCE(AVG(total), 0) FROM Sales WHERE date(sale_date) BETWEEN date(?) AND date(?)", (date_from, date_to)).fetchone()
        qty_prof = cur.execute("""
            SELECT COALESCE(SUM(si.quantity), 0),
                   COALESCE(SUM(si.quantity * (si.unit_price - si.purchase_price)), 0)
            FROM SaleItems si JOIN Sales s ON si.sale_id=s.id
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
        """, (date_from, date_to)).fetchone()
        daily = cur.execute("""
            SELECT d, SUM(rev), SUM(prof) FROM (
                SELECT date(s.sale_date) as d, s.total as rev,
                       COALESCE((SELECT SUM(si.quantity * (si.unit_price - si.purchase_price)) FROM SaleItems si WHERE si.sale_id=s.id), 0) as prof
                FROM Sales s WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
            ) GROUP BY d ORDER BY d
        """, (date_from, date_to)).fetchall()
        by_cat = cur.execute("SELECT c.name, SUM(si.line_total) FROM SaleItems si JOIN Sales s ON si.sale_id=s.id JOIN ProductsServices p ON si.product_id=p.id JOIN Categories c ON p.category_id=c.id WHERE date(s.sale_date) BETWEEN date(?) AND date(?) GROUP BY c.name ORDER BY SUM(si.line_total) DESC", (date_from, date_to)).fetchall()
        by_cashier = cur.execute("""
            SELECT full_name, COUNT(sid), COALESCE(SUM(rev), 0), COALESCE(SUM(prof), 0) FROM (
                SELECT u.id as uid, u.full_name, s.id as sid, s.total as rev,
                       COALESCE((SELECT SUM(si.quantity * (si.unit_price - si.purchase_price)) FROM SaleItems si WHERE si.sale_id=s.id), 0) as prof
                FROM Sales s JOIN Users u ON s.cashier_id=u.id
                WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
            ) GROUP BY uid ORDER BY SUM(rev) DESC
        """, (date_from, date_to)).fetchall()
        top = cur.execute("""
            SELECT p.name, p.item_type, SUM(si.quantity), SUM(si.line_total),
                   SUM(si.quantity * (si.unit_price - si.purchase_price))
            FROM SaleItems si JOIN Sales s ON si.sale_id=s.id JOIN ProductsServices p ON si.product_id=p.id
            WHERE date(s.sale_date) BETWEEN date(?) AND date(?)
            GROUP BY p.id ORDER BY SUM(si.line_total) DESC LIMIT 8
        """, (date_from, date_to)).fetchall()
        return {"ops_count": kpi[0], "total_revenue": kpi[1], "avg_check": kpi[2], "total_qty": qty_prof[0], "total_profit": qty_prof[1], "daily": daily, "by_category": by_cat, "by_cashier": by_cashier, "top_items": top}

    def close(self):
        self.conn.close()
