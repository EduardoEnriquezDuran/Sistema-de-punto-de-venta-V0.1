"""
database.py
Maneja toda la conexion y operaciones con la base de datos SQLite del sistema POS.
Toda la informacion del negocio (productos, ventas, clientes, usuarios, caja,
configuracion) se guarda en un solo archivo: pos_database.db
"""

import sqlite3
import os
import sys
import hashlib
import secrets
from datetime import datetime


def _get_base_dir():
    """
    Devuelve la carpeta donde deben guardarse los datos del programa.
    - Si se ejecuta como script normal de Python, es la carpeta del proyecto.
    - Si se ejecuta como .exe generado con PyInstaller, es la carpeta donde
      esta el .exe (y NO la carpeta temporal donde se descomprime el
      programa, que se borra cada vez que se cierra).
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = _get_base_dir()
DB_NAME = os.path.join(BASE_DIR, "pos_database.db")


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Utilidades de contraseñas (hash seguro con salt, usando solo libreria estandar)
# ---------------------------------------------------------------------------
def hash_password(password: str, salt: str = None):
    if salt is None:
        salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${pwd_hash.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$")
    except ValueError:
        return False
    return hash_password(password, salt) == stored


# ---------------------------------------------------------------------------
# Inicializacion de la base de datos
# ---------------------------------------------------------------------------
def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            barcode TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            cost_price REAL DEFAULT 0,
            sale_price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            min_stock INTEGER DEFAULT 5,
            active INTEGER DEFAULT 1,
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            rfc TEXT,
            address TEXT,
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'cajero',
            active INTEGER DEFAULT 1,
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            user_id INTEGER,
            customer_id INTEGER,
            subtotal REAL,
            discount REAL,
            tax REAL,
            total REAL,
            payment_method TEXT,
            amount_paid REAL,
            change_given REAL,
            status TEXT DEFAULT 'completada',
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_id INTEGER,
            product_name TEXT,
            quantity REAL,
            unit_price REAL,
            subtotal REAL,
            FOREIGN KEY (sale_id) REFERENCES sales(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS cash_register (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            open_datetime TEXT,
            close_datetime TEXT,
            opening_amount REAL,
            closing_amount_expected REAL,
            closing_amount_actual REAL,
            difference REAL,
            notes TEXT,
            status TEXT DEFAULT 'abierta'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    conn.commit()

    # Valores por defecto de configuracion (solo si no existen)
    defaults = {
        "business_name": "Mi Negocio",
        "business_address": "",
        "business_phone": "",
        "business_rfc": "",
        "currency_symbol": "$",
        "tax_rate": "16",
        "tax_included_in_price": "0",   # 0 = el IVA se suma aparte, 1 = el precio ya incluye IVA
        "receipt_footer": "¡Gracias por su compra!",
        "low_stock_alert": "1",
    }
    for key, value in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))

    # Usuario administrador por defecto si no hay ningun usuario
    c.execute("SELECT COUNT(*) as cnt FROM users")
    if c.fetchone()["cnt"] == 0:
        c.execute(
            "INSERT INTO users (username, password_hash, full_name, role, active, created_at) "
            "VALUES (?, ?, ?, ?, 1, ?)",
            ("admin", hash_password("admin123"), "Administrador", "admin",
             datetime.now().isoformat())
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Configuracion (settings)
# ---------------------------------------------------------------------------
def get_setting(key, default=""):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def get_all_settings():
    conn = get_connection()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}


def set_setting(key, value):
    conn = get_connection()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value))
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Usuarios
# ---------------------------------------------------------------------------
def authenticate_user(username, password):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username=? AND active=1", (username,)
    ).fetchone()
    conn.close()
    if row and verify_password(password, row["password_hash"]):
        return dict(row)
    return None


def get_all_users():
    conn = get_connection()
    rows = conn.execute("SELECT id, username, full_name, role, active FROM users ORDER BY username").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_user(username, password, full_name, role):
    conn = get_connection()
    conn.execute(
        "INSERT INTO users (username, password_hash, full_name, role, active, created_at) "
        "VALUES (?, ?, ?, ?, 1, ?)",
        (username, hash_password(password), full_name, role, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def update_user(user_id, full_name, role, active, new_password=None):
    conn = get_connection()
    if new_password:
        conn.execute(
            "UPDATE users SET full_name=?, role=?, active=?, password_hash=? WHERE id=?",
            (full_name, role, active, hash_password(new_password), user_id)
        )
    else:
        conn.execute(
            "UPDATE users SET full_name=?, role=?, active=? WHERE id=?",
            (full_name, role, active, user_id)
        )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------
def get_product_by_barcode(barcode):
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE barcode=? AND active=1", (barcode,)).fetchone()
    conn.close()
    return dict(row) if row else None


def search_products(text):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM products WHERE active=1 AND (name LIKE ? OR barcode LIKE ? OR category LIKE ?) "
        "ORDER BY name",
        (f"%{text}%", f"%{text}%", f"%{text}%")
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_products(include_inactive=False):
    conn = get_connection()
    if include_inactive:
        rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    else:
        rows = conn.execute("SELECT * FROM products WHERE active=1 ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_low_stock_products():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM products WHERE active=1 AND stock <= min_stock ORDER BY stock ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_product(barcode, name, category, cost_price, sale_price, stock, min_stock):
    conn = get_connection()
    conn.execute(
        "INSERT INTO products (barcode, name, category, cost_price, sale_price, stock, min_stock, "
        "active, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
        (barcode, name, category, cost_price, sale_price, stock, min_stock, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def update_product(product_id, barcode, name, category, cost_price, sale_price, stock, min_stock):
    conn = get_connection()
    conn.execute(
        "UPDATE products SET barcode=?, name=?, category=?, cost_price=?, sale_price=?, "
        "stock=?, min_stock=? WHERE id=?",
        (barcode, name, category, cost_price, sale_price, stock, min_stock, product_id)
    )
    conn.commit()
    conn.close()


def adjust_stock(product_id, delta):
    """Suma (o resta si delta es negativo) unidades al stock de un producto."""
    conn = get_connection()
    conn.execute("UPDATE products SET stock = stock + ? WHERE id=?", (delta, product_id))
    conn.commit()
    conn.close()


def deactivate_product(product_id):
    conn = get_connection()
    conn.execute("UPDATE products SET active=0 WHERE id=?", (product_id,))
    conn.commit()
    conn.close()


def get_distinct_categories():
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category"
    ).fetchall()
    conn.close()
    return [r["category"] for r in rows]


# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------
def get_all_customers():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_customers(text):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name",
        (f"%{text}%", f"%{text}%", f"%{text}%")
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_customer(name, phone, email, rfc, address):
    conn = get_connection()
    conn.execute(
        "INSERT INTO customers (name, phone, email, rfc, address, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (name, phone, email, rfc, address, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def update_customer(customer_id, name, phone, email, rfc, address):
    conn = get_connection()
    conn.execute(
        "UPDATE customers SET name=?, phone=?, email=?, rfc=?, address=? WHERE id=?",
        (name, phone, email, rfc, address, customer_id)
    )
    conn.commit()
    conn.close()


def delete_customer(customer_id):
    conn = get_connection()
    conn.execute("DELETE FROM customers WHERE id=?", (customer_id,))
    conn.commit()
    conn.close()


def get_customer_purchase_history(customer_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sales WHERE customer_id=? ORDER BY date DESC", (customer_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Ventas
# ---------------------------------------------------------------------------
def create_sale(user_id, customer_id, items, subtotal, discount, tax, total,
                 payment_method, amount_paid, change_given):
    """
    items: lista de dicts con product_id, product_name, quantity, unit_price, subtotal
    Descuenta el stock automaticamente y guarda la venta y sus renglones.
    Devuelve el id de la venta creada.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO sales (date, user_id, customer_id, subtotal, discount, tax, total, "
        "payment_method, amount_paid, change_given, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'completada')",
        (datetime.now().isoformat(), user_id, customer_id, subtotal, discount, tax, total,
         payment_method, amount_paid, change_given)
    )
    sale_id = c.lastrowid

    for item in items:
        c.execute(
            "INSERT INTO sale_items (sale_id, product_id, product_name, quantity, unit_price, subtotal) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (sale_id, item["product_id"], item["product_name"], item["quantity"],
             item["unit_price"], item["subtotal"])
        )
        if item["product_id"] is not None:
            c.execute("UPDATE products SET stock = stock - ? WHERE id=?",
                      (item["quantity"], item["product_id"]))

    conn.commit()
    conn.close()
    return sale_id


def cancel_sale(sale_id):
    """Cancela una venta y regresa el stock de los productos vendidos."""
    conn = get_connection()
    c = conn.cursor()
    items = c.execute("SELECT * FROM sale_items WHERE sale_id=?", (sale_id,)).fetchall()
    for item in items:
        if item["product_id"] is not None:
            c.execute("UPDATE products SET stock = stock + ? WHERE id=?",
                      (item["quantity"], item["product_id"]))
    c.execute("UPDATE sales SET status='cancelada' WHERE id=?", (sale_id,))
    conn.commit()
    conn.close()


def get_sale(sale_id):
    conn = get_connection()
    sale = conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()
    items = conn.execute("SELECT * FROM sale_items WHERE sale_id=?", (sale_id,)).fetchall()
    conn.close()
    if not sale:
        return None, []
    return dict(sale), [dict(i) for i in items]


def get_sales_between(date_from, date_to):
    conn = get_connection()
    rows = conn.execute(
        "SELECT s.*, u.full_name as cashier_name, c.name as customer_name "
        "FROM sales s LEFT JOIN users u ON s.user_id = u.id "
        "LEFT JOIN customers c ON s.customer_id = c.id "
        "WHERE date(s.date) BETWEEN date(?) AND date(?) ORDER BY s.date DESC",
        (date_from, date_to)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_best_selling_products(date_from, date_to, limit=10):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT si.product_name, SUM(si.quantity) as total_qty, SUM(si.subtotal) as total_sold
        FROM sale_items si
        JOIN sales s ON si.sale_id = s.id
        WHERE date(s.date) BETWEEN date(?) AND date(?) AND s.status='completada'
        GROUP BY si.product_name
        ORDER BY total_qty DESC
        LIMIT ?
        """,
        (date_from, date_to, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_sales_summary(date_from, date_to):
    conn = get_connection()
    row = conn.execute(
        """
        SELECT COUNT(*) as num_sales, COALESCE(SUM(total),0) as total_revenue,
               COALESCE(SUM(tax),0) as total_tax, COALESCE(SUM(discount),0) as total_discount
        FROM sales WHERE date(date) BETWEEN date(?) AND date(?) AND status='completada'
        """,
        (date_from, date_to)
    ).fetchone()
    by_method = conn.execute(
        """
        SELECT payment_method, COUNT(*) as cnt, COALESCE(SUM(total),0) as total
        FROM sales WHERE date(date) BETWEEN date(?) AND date(?) AND status='completada'
        GROUP BY payment_method
        """,
        (date_from, date_to)
    ).fetchall()
    conn.close()
    return dict(row), [dict(r) for r in by_method]


# ---------------------------------------------------------------------------
# Caja (apertura / cierre de caja)
# ---------------------------------------------------------------------------
def get_open_cash_register():
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM cash_register WHERE status='abierta' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def open_cash_register(user_id, opening_amount):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO cash_register (user_id, open_datetime, opening_amount, status) "
        "VALUES (?, ?, ?, 'abierta')",
        (user_id, datetime.now().isoformat(), opening_amount)
    )
    conn.commit()
    reg_id = c.lastrowid
    conn.close()
    return reg_id


def close_cash_register(register_id, closing_amount_actual, notes=""):
    conn = get_connection()

    reg = conn.execute(
        "SELECT * FROM cash_register WHERE id=?",
        (register_id,)
    ).fetchone()

    sales_total = conn.execute(
        """
        SELECT COALESCE(SUM(total), 0) as t
        FROM sales
        WHERE datetime(date) >= datetime(?)
          AND status='completada'
          AND payment_method='Efectivo'
        """,
        (reg["open_datetime"],)
    ).fetchone()["t"]

    expected = reg["opening_amount"] + sales_total
    difference = closing_amount_actual - expected

    conn.execute(
        """
        UPDATE cash_register
        SET close_datetime=?,
            closing_amount_expected=?,
            closing_amount_actual=?,
            difference=?,
            notes=?,
            status='cerrada'
        WHERE id=?
        """,
        (
            datetime.now().isoformat(),
            expected,
            closing_amount_actual,
            difference,
            notes,
            register_id
        )
    )

    conn.commit()
    conn.close()

    return expected, difference


def get_cash_register_history(limit=30):
    conn = get_connection()
    rows = conn.execute(
        "SELECT cr.*, u.full_name as user_name FROM cash_register cr "
        "LEFT JOIN users u ON cr.user_id = u.id ORDER BY cr.id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
