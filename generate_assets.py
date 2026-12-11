import os
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)


def _get_font(size=16, bold=False):
    for p in ([r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"]):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def create_card_icon(filename, bg_color, accent_color, title, subtitle):
    img = Image.new("RGB", (240, 160), bg_color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 239, 159], outline=accent_color, width=3)
    draw.rectangle([0, 0, 239, 36], fill=accent_color)
    draw.text((12, 9), title, fill="white", font=_get_font(14, bold=True))
    draw.text((12, 64), subtitle, fill="#1E293B", font=_get_font(13, bold=False))
    img.save(os.path.join(ASSETS_DIR, filename))


def create_avatar(filename, bg_color, initials):
    img = Image.new("RGB", (160, 160), "#F1F5F9")
    draw = ImageDraw.Draw(img)
    draw.ellipse([10, 10, 150, 150], fill=bg_color, outline="#1E293B", width=3)
    f = _get_font(46, bold=True)
    bbox = draw.textbbox((0, 0), initials, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((160 - tw) // 2, (160 - th) // 2 - 6), initials, fill="white", font=f)
    img.save(os.path.join(ASSETS_DIR, filename))


def create_er_diagram(out_path):
    W, H = 1280, 760
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    f_h1 = _get_font(22, bold=True)
    f_tbl = _get_font(15, bold=True)
    f_col = _get_font(13, bold=False)
    f_lbl = _get_font(13, bold=True)

    draw.text((40, 20), "ER-диаграмма базы данных SQLite — Туристическое агентство (travel_agency.db)", fill="#0F172A", font=f_h1)

    def draw_table(x, y, w, title, cols, header_bg="#1E40AF"):
        row_h, head_h = 22, 32
        total_h = head_h + len(cols) * row_h + 8
        draw.rectangle([x, y, x + w, y + total_h], fill="#F8FAFC", outline="#334155", width=2)
        draw.rectangle([x, y, x + w, y + head_h], fill=header_bg, outline="#334155", width=2)
        draw.text((x + 10, y + 7), title, fill="white", font=f_tbl)
        cy = y + head_h + 4
        for c in cols:
            color = "#B91C1C" if c.startswith("PK") else ("#0369A1" if c.startswith("FK") else "#1E293B")
            draw.text((x + 10, cy), c, fill=color, font=f_col)
            cy += row_h

    draw_table(40, 80, 290, "Users (Пользователи)", [
        "PK  id : INTEGER", "    full_name : TEXT NOT NULL", "    iin : TEXT NOT NULL",
        "    gender : TEXT", "    phone : TEXT", "    login : TEXT UNIQUE",
        "    password_hash : TEXT", "    role : TEXT (cashier/admin/director)",
        "    status : TEXT (active/blocked)", "    avatar_path : TEXT", "    created_at : TEXT",
    ], "#1D4ED8")

    draw_table(40, 460, 290, "Categories (Категории)", [
        "PK  id : INTEGER", "    name : TEXT UNIQUE", "    description : TEXT",
    ], "#0F766E")

    draw_table(450, 385, 340, "ProductsServices (Туры и Услуги)", [
        "PK  id : INTEGER", "    name : TEXT NOT NULL", "    item_type : TEXT (товар/услуга)",
        "FK  category_id -> Categories.id", "    description : TEXT", "    purchase_price : REAL NOT NULL",
        "    markup_pct : REAL NOT NULL", "    price : REAL NOT NULL (вычисл.)",
        "    stock : INTEGER NOT NULL", "    duration_min : INTEGER", "    image_path : TEXT", "    is_active : INTEGER",
    ], "#0F766E")

    draw_table(450, 80, 340, "Sales (Продажи путёвок / услуг)", [
        "PK  id : INTEGER", "FK  cashier_id -> Users.id", "    sale_date : TEXT NOT NULL",
        "    subtotal : REAL NOT NULL", "    discount : REAL NOT NULL",
        "    total : REAL NOT NULL", "    payment_method : TEXT",
    ], "#7C3AED")

    draw_table(900, 70, 330, "SaleItems (Состав заказа)", [
        "PK  id : INTEGER", "FK  sale_id -> Sales.id", "FK  product_id -> ProductsServices.id",
        "    quantity : INTEGER NOT NULL", "    purchase_price : REAL NOT NULL",
        "    unit_price : REAL NOT NULL", "    line_total : REAL NOT NULL",
    ], "#7C3AED")

    draw_table(900, 350, 330, "Payments (Платежи)", [
        "PK  id : INTEGER", "FK  sale_id -> Sales.id", "    method : TEXT NOT NULL",
        "    amount : REAL NOT NULL", "    paid_at : TEXT NOT NULL",
    ], "#B45309")

    draw.line([(330, 150), (450, 150)], fill="#475569", width=2)
    draw.text((375, 130), "1 : N", fill="#0F172A", font=f_lbl)
    draw.line([(330, 520), (450, 520)], fill="#475569", width=2)
    draw.text((375, 500), "1 : N", fill="#0F172A", font=f_lbl)
    draw.line([(790, 140), (900, 140)], fill="#475569", width=2)
    draw.text((830, 120), "1 : N", fill="#0F172A", font=f_lbl)
    draw.line([(790, 500), (845, 500), (845, 200), (900, 200)], fill="#475569", width=2)
    draw.text((852, 295), "1 : N", fill="#0F172A", font=f_lbl)
    draw.line([(790, 230), (830, 230), (830, 410), (900, 410)], fill="#475569", width=2)
    draw.text((795, 252), "1 : N", fill="#0F172A", font=f_lbl)

    img.save(out_path)


def generate_all():
    create_avatar("avatar_admin.png", "#1D4ED8", "БУ")
    create_avatar("avatar_cashier1.png", "#0F766E", "БА")
    create_avatar("avatar_cashier2.png", "#7C3AED", "КК")
    create_avatar("avatar_director.png", "#B45309", "ББ")

    create_card_icon("tour_antalya.png", "#EFF6FF", "#0284C7", "ТУР • АНТАЛЬЯ", "5 stars All Inclusive\n7 ночей + перелёт")
    create_card_icon("tour_dubai.png", "#FFFBEB", "#D97706", "ТУР • ДУБАЙ", "ОАЭ Marina 4 stars\n6 ночей + завтраки")
    create_card_icon("tour_egypt.png", "#ECFDF5", "#059669", "ТУР • ЕГИПЕТ", "Шарм-эль-Шейх 5 stars\nКрасное море • 7 ночей")
    create_card_icon("tour_europe.png", "#F5F3FF", "#6D28D9", "ЕВРОТУР 10 ДН.", "Париж • Рим •\nБарселона")
    create_card_icon("tour_istanbul.png", "#FEF2F2", "#DC2626", "ТУР • СТАМБУЛ", "Уикенд 4 дня\nКруиз по Босфору")
    create_card_icon("tour_kz_eco.png", "#F0FDF4", "#15803D", "ЭКО-ТУР • РК", "Кольсай, Каинды\nи Чарынский каньон")
    create_card_icon("service_visa.png", "#F8FAFC", "#334155", "УСЛУГА • ВИЗА", "Шенгенская виза\nполное сопровождение")
    create_card_icon("service_transfer.png", "#EFF6FF", "#1E40AF", "VIP ТРАНСФЕР", "Встреча в аэропорту\n+ персональный гид")

    create_er_diagram(os.path.join(ASSETS_DIR, "er_diagram.png"))
    print("Assets & ER diagram generated in:", ASSETS_DIR)


if __name__ == "__main__":
    generate_all()
