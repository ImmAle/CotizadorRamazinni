import sqlite3
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_name="clinica.db"):
        self.db_name = db_name
        self.init_db()

    def run_query(self, query, parameters=()):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(query, parameters)
            conn.commit()
            return cursor

    def init_db(self):
        # Tablas Base
        self.run_query("""CREATE TABLE IF NOT EXISTS categorias (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT UNIQUE
                    )""")
        self.run_query("""CREATE TABLE IF NOT EXISTS servicios (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT,
                        precio REAL,
                        categoria_id INTEGER,
                        FOREIGN KEY(categoria_id) REFERENCES categorias(id) ON DELETE CASCADE
                    )""")
        self.run_query("""CREATE TABLE IF NOT EXISTS config (
                        key TEXT PRIMARY KEY,
                        value TEXT
                    )""")
        
        # --- NUEVAS TABLAS PARA HISTORIAL ---
        self.run_query("""CREATE TABLE IF NOT EXISTS historial (
                        ref_code TEXT PRIMARY KEY,
                        paciente TEXT,
                        documento TEXT,
                        fecha TEXT,
                        total REAL
                    )""")
        
        self.run_query("""CREATE TABLE IF NOT EXISTS historial_detalles (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ref_code TEXT,
                        servicio TEXT,
                        cantidad REAL,
                        precio_unit REAL,
                        FOREIGN KEY(ref_code) REFERENCES historial(ref_code) ON DELETE CASCADE
                    )""")
        
        # Seed inicial
        if not self.run_query("SELECT * FROM categorias").fetchall():
            self.seed_data()
            self.set_config("clinic_name", "MI CLÍNICA")
            self.set_config("logo_path", "")

    def seed_data(self):
        cats = ["Consulta General", "Laboratorio", "Radiología"]
        for c in cats:
            self.run_query("INSERT INTO categorias (nombre) VALUES (?)", (c,))

    # --- CATEGORIAS & SERVICIOS ---
    def get_categories(self):
        return self.run_query("SELECT * FROM categorias ORDER BY nombre ASC").fetchall()

    def add_category(self, name):
        try:
            self.run_query("INSERT INTO categorias (nombre) VALUES (?)", (name,))
            return True
        except: return False

    def delete_category(self, name):
        cat_id = self.run_query("SELECT id FROM categorias WHERE nombre=?", (name,)).fetchone()
        if cat_id:
            self.run_query("DELETE FROM servicios WHERE categoria_id=?", (cat_id[0],))
            self.run_query("DELETE FROM categorias WHERE id=?", (cat_id[0],))

    def get_services(self, category_name=None, search_term=""):
        query = "SELECT s.id, s.nombre, s.precio FROM servicios s JOIN categorias c ON s.categoria_id = c.id WHERE 1=1"
        params = []
        if category_name and category_name != "TODAS":
            query += " AND c.nombre = ?"
            params.append(category_name)
        if search_term:
            query += " AND s.nombre LIKE ?"
            params.append(f"%{search_term}%")
        query += " ORDER BY s.nombre ASC"
        return self.run_query(query, tuple(params)).fetchall()

    def get_all_services_admin(self):
        return self.run_query("""SELECT s.id, s.nombre, s.precio, c.nombre 
                               FROM servicios s JOIN categorias c ON s.categoria_id = c.id
                               ORDER BY s.id DESC""").fetchall()

    def update_price(self, s_id, price):
        self.run_query("UPDATE servicios SET precio = ? WHERE id = ?", (price, s_id))

    def add_service(self, name, price, cat_name):
        cat = self.run_query("SELECT id FROM categorias WHERE nombre=?", (cat_name,)).fetchone()
        if cat:
            self.run_query("INSERT INTO servicios (nombre, precio, categoria_id) VALUES (?,?,?)", (name, price, cat[0]))
            return True
        return False

    def delete_service(self, s_id):
        self.run_query("DELETE FROM servicios WHERE id=?", (s_id,))

    # --- HISTORIAL (NUEVO) ---
    def save_quotation(self, patient, doc, total, items):
        # Generar Codigo Unico: REF-YYYYMMDD-HHMMSS
        now = datetime.now()
        ref_code = f"COT-{now.strftime('%Y%m%d-%H%M%S')}"
        date_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # Guardar Cabecera
        self.run_query("INSERT INTO historial VALUES (?,?,?,?,?)", (ref_code, patient, doc, date_str, total))

        # Guardar Detalles
        for item in items:
            self.run_query("INSERT INTO historial_detalles (ref_code, servicio, cantidad, precio_unit) VALUES (?,?,?,?)",
                           (ref_code, item['name'], item['qty'], item['price']))
        
        return ref_code

    def get_history(self, search_term=""):
        query = "SELECT ref_code, paciente, documento, fecha, total FROM historial WHERE 1=1"
        params = []
        if search_term:
            query += " AND (ref_code LIKE ? OR paciente LIKE ?)"
            params.append(f"%{search_term}%")
            params.append(f"%{search_term}%")
        query += " ORDER BY fecha DESC"
        return self.run_query(query, tuple(params)).fetchall()

    def get_history_details(self, ref_code):
        return self.run_query("SELECT servicio, cantidad, precio_unit FROM historial_detalles WHERE ref_code=?", (ref_code,)).fetchall()

    # --- CONFIG ---
    def get_config(self, key):
        res = self.run_query("SELECT value FROM config WHERE key=?", (key,)).fetchone()
        return res[0] if res else ""

    def set_config(self, key, value):
        self.run_query("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, value))