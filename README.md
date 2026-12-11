АИС «Туристическое агентство Sharshadym» (`sro2_travel`)

Настольное приложение на Python (Tkinter / ttk) + SQLite + Matplotlib + Pillow для автоматизации работы туристического агентства: подбор и продажа туров/услуг, расчёт скидок, выдача ваучеров (чеков), администрирование сотрудников и каталога, а также визуальная аналитика выручки.
1. Требования и установка зависимостей
* Python: 3.10+ (проверено на `Python 3.14.5`)
* Стандартные модули (устанавливать не нужно): `tkinter`, `sqlite3`, `hashlib`, `csv`, `os`, `datetime`
* Внешние библиотеки:
* `matplotlib` (`3.11.2`) — построение 3 графиков в интерфейсе директора (`FigureCanvasTkAgg`)
* `Pillow` (`12.3.0`) — загрузка аватаров и изображений туров/услуг, генерация графики в `assets/`

Установка внешних библиотек:
```powershell
py -m pip install matplotlib pillow
```

2. Запустить проект через VS Code

1. Откройте папку `sro2_travel` (`File -> Open Folder...`).
2. В правом нижнем углу выберите интерпретатор Python, где установлены `matplotlib` и `Pillow`.
3. Откройте `main.py` и нажмите кнопку запуска `▶` (Run Python File).

---
3. Тестовые учётные записи

При авторизации в `TravelAgencyApp` (`main.py`) система проверяет логин, SHA-256 хеш пароля и статус (`active` / `blocked`), после чего открывает интерфейс соответствующей роли:

| Роль (`role`) | Логин | Пароль | ФИО в системе | Что доступно после входа |
| --- | --- | --- | --- | --- |
| `cashier` (Кассир / Турагент) | `cashier1` | `1234` | Барри Аллен | Поиск по каталогу, корзина, скидки `0% / 5% / 10%`, оплата и ваучер, свои продажи |
| `cashier` (Кассир / Турагент) | `cashier2` | `1234` | Кларк Кент | То же самое; каждый кассир видит только собственные оформленные чеки |
| `admin` (Администратор) | `admin` | `admin123` | Брюс Уэйн | Сотрудники (добавление/блокировка), каталог туров и услуг, архив, категории, просмотр всех продаж |
| `director` (Директор) | `director` | `dir123` | Брюс Бэннер | Аналитика (`read-only`): 4 KPI, графики Matplotlib, Топ-8, фильтры по периодам, все заказы, экспорт CSV |

У каждой роли есть общая вкладка «Личный кабинет» (`ui_profile.py`), где можно изменить логин, пароль и аватар.

---

4. Структура папки `sro2_travel`

```text
sro2_travel/
├── main.py                # Точка входа (TravelAgencyApp), окно авторизации, переключение ролей
├── database.py            # Слой работы с БД (Database): подключение SQLite, 6 таблиц, seed, CRUD, транзакции, SQL-аналитика
├── ui_cashier.py          # Окно кассира (CashierWindow): «Подбор тура и Касса», «Мои продажи и ваучеры», ЛК
├── ui_admin.py            # Окно администратора (AdminWindow): «Сотрудники», «Туры и услуги», «Категории», «История продаж», ЛК
├── ui_director.py         # Окно директора (DirectorWindow): «Аналитика и графики», «Все заказы и ваучеры», ЛК
├── ui_profile.py          # Переиспользуемые компоненты: ProfileTab, show_receipt_window() (ваучер), load_tk_image()
├── generate_assets.py     # Вспомогательный скрипт генерации картинок-заглушек, аватаров и ER-диаграммы через Pillow
├── travel_agency.db       # Файл базы данных SQLite с готовыми таблицами и тестовыми данными
├── README.md              # Документация проекта (текущий файл)
├── assets/                # Аватары пользователей, изображения туров/услуг (12 PNG) и er_diagram.png
└── screenshots/           # Скриншоты работы интерфейса всех ролей (fig01_login.png .. fig17_director_ops.png)

```

---
5. База данных (`travel_agency.db`): где что находится
Где лежит файл БД и как подключается

* Файл БД: `travel_agency.db` в корне папки `sro2_travel`.
* Путь в коде (`database.py`, строки 6–8):
```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "travel_agency.db")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

```

* Инициализация при запуске: в `Database.__init__()` открывается соединение `sqlite3.connect(self.db_path)`, включается контроль внешних ключей (`PRAGMA foreign_keys = ON`), вызываются `create_tables()` и `seed_initial_data()`.
* Автозаполнение (`seed_initial_data()`): срабатывает только если таблица `Users` пустая (создаёт 4 сотрудников, 5 категорий, 10 туров/услуг и 10 стартовых продаж).

Как сбросить базу данных к начальному состоянию

1. Закройте приложение.
2. Удалите или переименуйте файл `travel_agency.db`.
3. Запустите `py main.py` — файл `travel_agency.db` пересоздастся автоматически с начальными данными.

> Примечание: в `seed_initial_data()` первые 3 пляжных тура содержат символ `★` в названии, а в текущем сохранённом `travel_agency.db` названия отредактированы без символа `★` (`5 stars`, `4 stars`, `5stars`).

Таблицы базы данных (6 таблиц + системная `sqlite_sequence`)

Схема связей изображена в файле `assets/er_diagram.png`.

| Таблица | Назначение | Поля и внешние ключи |
| --- | --- | --- |
| `Users` | Учётные записи сотрудников | `id` (PK), `full_name`, `iin` (12 цифр), `gender`, `phone`, `login` (`UNIQUE`), `password_hash`, `role` (`cashier | admin | director`), `status` (`active | blocked`), `avatar_path`, `created_at` |
| `Categories` | Категории туров и услуг | `id` (PK), `name` (`UNIQUE`), `description` |
| `ProductsServices` | Каталог туров (`товар`) и услуг (`услуга`) | `id` (PK), `name`, `item_type` (`товар | услуга`), `category_id` (FK → `Categories.id ON UPDATE CASCADE`), `description`, `price`, `stock` (квота мест), `duration_min`, `image_path`, `is_active` (`1` — активен, `0` — в архиве) |
| `Sales` | Шапки заказов / ваучеров | `id` (PK), `cashier_id` (FK → `Users.id`), `sale_date`, `subtotal`, `discount`, `total`, `payment_method` |
| `SaleItems` | Позиции внутри заказа | `id` (PK), `sale_id` (FK → `Sales.id ON DELETE CASCADE`), `product_id` (FK → `ProductsServices.id`), `quantity`, `unit_price`, `line_total` |
| `Payments` | Журнал проведённых оплат | `id` (PK), `sale_id` (FK → `Sales.id ON DELETE CASCADE`), `method`, `amount`, `paid_at` |

(Таблица `sqlite_sequence` создаётся самой SQLite из-за `AUTOINCREMENT` и хранит последний выданный `id` для каждой таблицы.)

Где в `database.py` находится логика работы с БД

* `hash_password()` / `authenticate()` — SHA-256 хеширование пароля, проверка логина и статуса `active`.
* `create_sale()` — транзакция (`BEGIN ... COMMIT / ROLLBACK`):
* проверяет, что позиция активна (`is_active == 1`);
* для `item_type == "товар"` проверяет `stock >= qty` и списывает места (`UPDATE ProductsServices SET stock = stock - ?`);
* для `item_type == "услуга"` квоту не уменьшает;
* сохраняет записи в `Sales`, `SaleItems` и `Payments`.


* `list_products()` / `toggle_product_active()` — фильтрация каталога и мягкая архивация (`is_active = 0`) с сохранением истории прошлых чеков.
* `delete_category()` — блокирует удаление категории, если в `ProductsServices` есть привязанные позиции.
* `list_sales()` / `get_sale_details()` — выборка заказов по кассиру или датам (`JOIN Sales + Users`) и состав чека (`JOIN SaleItems + ProductsServices`).
* `get_analytics()` — SQL-запросы с `COUNT`, `SUM`, `AVG`, `GROUP BY`, `LIMIT 8` для KPI, 3 графиков директора и рейтинга Топ-8.

Как открыть `travel_agency.db` для просмотра

* VS Code: установите расширение SQLite Viewer и нажмите на `travel_agency.db` в списке файлов.
* Отдельное приложение: откройте `travel_agency.db` в программе DB Browser for SQLite.

---

6. Дополнительно: графика и экспорт CSV

* Перегенерация картинок в `assets/`:
```powershell
py generate_assets.py
```
Создаёт или обновляет 12 PNG-файлов (`tour_*.png`, `service_*.png`, `avatar_*.png`) и схему `assets/er_diagram.png`.
* Резервный поиск картинок (`ui_profile.py` → `load_tk_image()`): если в БД сохранён абсолютный путь с другого компьютера, функция автоматически ищет файл по имени в локальной папке `assets/`.
* Экспорт в Excel: кнопка «Экспорт CSV» во вкладке директора «Аналитика и графики» сохраняет заказы за выбранный период в `.csv` с разделителем `;` и кодировкой `utf-8-sig`.
