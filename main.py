import customtkinter as ctk
from tkinter import messagebox, filedialog
from database import DatabaseManager
from export_manager import ExportManager
from PIL import Image
import pandas as pd
import os

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

class ClinicApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Sistema Integral de Cotización Clínica")
        self.geometry("1200x850")
        self.db = DatabaseManager()
        self.exporter = ExportManager()
        self.cart_items = []

        # Configuración
        self.clinic_name = self.db.get_config("clinic_name")
        self.logo_path = self.db.get_config("logo_path")

        # Grid Principal
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- HEADER ---
        self.header_frame = ctk.CTkFrame(self, height=100, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=5)
        
        self.logo_label = ctk.CTkLabel(self.header_frame, text="[Logo]")
        self.logo_label.pack(side="left", padx=20)
        
        self.title_label = ctk.CTkLabel(self.header_frame, text=self.clinic_name, font=("Arial", 32, "bold"), text_color="#2C3E50")
        self.title_label.pack(side="left", padx=10)
        
        self.update_header_visuals()

        # --- TABS ---
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")
        
        self.tab_quoter = self.tabview.add("Cotizador")
        self.tab_history = self.tabview.add("Historial")
        self.tab_admin = self.tabview.add("Administración")
        self.tab_config = self.tabview.add("Configuración")

        self.setup_quoter_ui()
        self.setup_history_ui()
        self.setup_admin_ui()
        self.setup_config_ui()

    # ================= UI HELPERS =================
    def update_header_visuals(self):
        self.title_label.configure(text=self.clinic_name)
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                img = ctk.CTkImage(Image.open(self.logo_path), size=(80, 80))
                self.logo_label.configure(image=img, text="")
            except:
                self.logo_label.configure(text="Err Logo")
        else:
            self.logo_label.configure(image=None, text="[Sin Logo]")

    # ================= COTIZADOR =================
    def setup_quoter_ui(self):
        self.tab_quoter.grid_columnconfigure(0, weight=1)
        self.tab_quoter.grid_columnconfigure(1, weight=1)
        self.tab_quoter.grid_rowconfigure(0, weight=1)

        # PANEL IZQ
        left = ctk.CTkFrame(self.tab_quoter)
        left.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        
        filter_frame = ctk.CTkFrame(left, fg_color="transparent")
        filter_frame.pack(fill="x", pady=5, padx=5)
        
        ctk.CTkLabel(filter_frame, text="Cat:").pack(side="left")
        self.cat_option = ctk.CTkOptionMenu(filter_frame, width=120, command=self.filter_items_trigger)
        self.cat_option.pack(side="left", padx=5)
        
        self.search_var = ctk.StringVar()
        self.search_var.trace("w", lambda *args: self.filter_items_trigger())
        self.entry_search = ctk.CTkEntry(filter_frame, textvariable=self.search_var, placeholder_text="Buscar servicio...", width=120)
        self.entry_search.pack(side="left", fill="x", expand=True, padx=5)

        self.services_scroll = ctk.CTkScrollableFrame(left, label_text="Resultados (Click +)")
        self.services_scroll.pack(pady=5, padx=5, fill="both", expand=True)

        self.refresh_categories_dropdown()

        # PANEL DER
        right = ctk.CTkFrame(self.tab_quoter)
        right.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        p_frame = ctk.CTkFrame(right)
        p_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        self.entry_name = ctk.CTkEntry(p_frame, placeholder_text="Nombre Paciente")
        self.entry_name.pack(side="left", fill="x", expand=True, padx=5)
        self.entry_doc = ctk.CTkEntry(p_frame, placeholder_text="DNI/ID", width=100)
        self.entry_doc.pack(side="left", padx=5)

        h = ctk.CTkFrame(right, height=30, fg_color="gray85")
        h.grid(row=1, column=0, sticky="ew", padx=10)
        ctk.CTkLabel(h, text="Desc.", width=150, anchor="w").pack(side="left", padx=5)
        ctk.CTkLabel(h, text="Cant", width=40).pack(side="left")
        ctk.CTkLabel(h, text="P.Unit", width=60).pack(side="left")
        ctk.CTkLabel(h, text="Total", width=60).pack(side="left")

        self.cart_scroll = ctk.CTkScrollableFrame(right)
        self.cart_scroll.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)

        f = ctk.CTkFrame(right, height=50)
        f.grid(row=3, column=0, sticky="ew", padx=10, pady=5)
        self.lbl_total = ctk.CTkLabel(f, text="Total: $0.00", font=("Arial", 20, "bold"), text_color="#2980B9")
        self.lbl_total.pack(side="right", padx=10)
        ctk.CTkButton(f, text="Limpiar", fg_color="#E74C3C", width=60, command=self.clear_cart).pack(side="left", padx=5)
        ctk.CTkButton(f, text="GUARDAR PDF", command=lambda: self.export("pdf"), fg_color="#27AE60").pack(side="left", padx=5)

    def refresh_categories_dropdown(self):
        cats_db = [c[1] for c in self.db.get_categories()]
        cats_ui = ["TODAS"] + cats_db
        self.cat_option.configure(values=cats_ui)
        self.cat_option.set("TODAS")
        if hasattr(self, 'new_item_cat'):
            self.new_item_cat.configure(values=cats_db if cats_db else ["Default"])
            if cats_db: self.new_item_cat.set(cats_db[0])
        self.filter_items_trigger()

    def filter_items_trigger(self, _=None):
        cat = self.cat_option.get()
        search = self.search_var.get()
        self.load_services_list(cat, search)

    def load_services_list(self, cat_name, search_term):
        for w in self.services_scroll.winfo_children(): w.destroy()
        services = self.db.get_services(cat_name, search_term)
        
        for s_id, name, price in services:
            f = ctk.CTkFrame(self.services_scroll)
            f.pack(fill="x", pady=2)
            
            f.grid_columnconfigure(0, weight=1)
            f.grid_columnconfigure(1, weight=0)
            f.grid_columnconfigure(2, weight=0)

            lbl = ctk.CTkLabel(f, text=name, anchor="w", justify="left", wraplength=250, font=("Arial", 12))
            lbl.grid(row=0, column=0, sticky="ew", padx=5, pady=2)
            lbl_p = ctk.CTkLabel(f, text=f"${price:.2f}", width=60, font=("Arial", 12, "bold"))
            lbl_p.grid(row=0, column=1, padx=5)
            btn = ctk.CTkButton(f, text="+", width=40, command=lambda i=s_id, n=name, p=price: self.add_to_cart(i,n,p))
            btn.grid(row=0, column=2, padx=5)

    def add_to_cart(self, item_id, name, price):
        row = ctk.CTkFrame(self.cart_scroll)
        row.pack(fill="x", pady=2)
        row.grid_columnconfigure(0, weight=1)
        
        lbl = ctk.CTkLabel(row, text=name, anchor="w", justify="left", wraplength=200)
        lbl.grid(row=0, column=0, sticky="ew", padx=5)
        
        qty_var = ctk.StringVar(value="1")
        price_var = ctk.StringVar(value=str(price))
        
        ctk.CTkEntry(row, textvariable=qty_var, width=40).grid(row=0, column=1, padx=2)
        ctk.CTkEntry(row, textvariable=price_var, width=60).grid(row=0, column=2, padx=2)
        lbl_sub = ctk.CTkLabel(row, text=f"${price}", width=60)
        lbl_sub.grid(row=0, column=3, padx=5)
        ctk.CTkButton(row, text="X", width=30, fg_color="darkred", command=lambda: self.remove_item(row)).grid(row=0, column=4, padx=2)

        self.cart_items.append({"frame": row, "name": name, "qty": qty_var, "price": price_var, "sub": lbl_sub})
        qty_var.trace_add("write", lambda *a: self.recalc())
        price_var.trace_add("write", lambda *a: self.recalc())
        self.recalc()

    def remove_item(self, frame):
        self.cart_items = [i for i in self.cart_items if i["frame"] != frame]
        frame.destroy()
        self.recalc()

    def recalc(self):
        t = 0
        for i in self.cart_items:
            try:
                sub = float(i["qty"].get()) * float(i["price"].get())
                i["sub"].configure(text=f"${sub:.2f}")
                t += sub
            except: pass
        self.lbl_total.configure(text=f"Total: ${t:.2f}")

    def clear_cart(self):
        for i in self.cart_items: i["frame"].destroy()
        self.cart_items = []
        self.entry_name.delete(0, 'end')
        self.entry_doc.delete(0, 'end')
        self.recalc()

    def export(self, fmt):
        if not self.cart_items or not self.entry_name.get():
            return messagebox.showwarning("Faltan Datos", "Ingrese nombre del paciente y servicios.")
        
        items_data = []
        total = 0
        try:
            for i in self.cart_items:
                q, p = float(i["qty"].get()), float(i["price"].get())
                items_data.append({"name": i["name"], "qty": q, "price": p})
                total += q*p
        except: return messagebox.showerror("Error", "Números inválidos.")

        try:
            p_name = self.entry_name.get()
            p_doc = self.entry_doc.get()
            ref_code = self.db.save_quotation(p_name, p_doc, total, items_data)
        except Exception as e:
            return messagebox.showerror("Error BD", f"Error guardando: {e}")

        path = filedialog.asksaveasfilename(initialfile=f"{ref_code}_{p_name}", defaultextension=f".{fmt}", filetypes=[(fmt.upper(), f"*.{fmt}")])
        if not path: return

        p_data = {"name": p_name, "doc": p_doc}
        try:
            if fmt == "pdf":
                self.exporter.generate_pdf(self.clinic_name, self.logo_path, p_data, items_data, total, ref_code, path)
            elif fmt == "excel":
                self.exporter.generate_excel(p_name, items_data, total, path)
            messagebox.showinfo("Éxito", f"Cotización {ref_code} guardada.")
            self.refresh_history_list()
        except Exception as e: messagebox.showerror("Error Export", str(e))

    # ================= HISTORIAL =================
    def setup_history_ui(self):
        self.tab_history.grid_columnconfigure(0, weight=1)
        self.tab_history.grid_rowconfigure(1, weight=1)

        search_frame = ctk.CTkFrame(self.tab_history)
        search_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        ctk.CTkLabel(search_frame, text="Buscar:").pack(side="left", padx=5)
        self.hist_search = ctk.CTkEntry(search_frame, width=200)
        self.hist_search.pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="🔍", width=50, command=self.refresh_history_list).pack(side="left", padx=5)

        self.hist_scroll = ctk.CTkScrollableFrame(self.tab_history)
        self.hist_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.refresh_history_list()

    def refresh_history_list(self):
        for w in self.hist_scroll.winfo_children(): w.destroy()
        
        h = ctk.CTkFrame(self.hist_scroll, fg_color="transparent")
        h.pack(fill="x")
        ctk.CTkLabel(h, text="REF", width=120, anchor="w", font=("Arial", 10, "bold")).pack(side="left")
        ctk.CTkLabel(h, text="FECHA", width=120, anchor="w", font=("Arial", 10, "bold")).pack(side="left")
        ctk.CTkLabel(h, text="PACIENTE", width=150, anchor="w", font=("Arial", 10, "bold")).pack(side="left")
        ctk.CTkLabel(h, text="TOTAL", width=80, anchor="w", font=("Arial", 10, "bold")).pack(side="left")
        
        term = self.hist_search.get()
        rows = self.db.get_history(term)
        for i, (code, pat, doc, date, total) in enumerate(rows):
            bg_color = "#EBEBEB" if i % 2 == 0 else "transparent"
            r = ctk.CTkFrame(self.hist_scroll, fg_color=bg_color)
            r.pack(fill="x", pady=0)
            
            ctk.CTkLabel(r, text=code, width=120, anchor="w").pack(side="left", padx=2, pady=5)
            ctk.CTkLabel(r, text=date[:10], width=120, anchor="w").pack(side="left", padx=2)
            ctk.CTkLabel(r, text=pat, width=150, anchor="w").pack(side="left", padx=2)
            ctk.CTkLabel(r, text=f"${total:.2f}", width=80, anchor="w", text_color="green").pack(side="left", padx=2)
            ctk.CTkButton(r, text="Ver", width=50, command=lambda c=code: self.view_history_details(c)).pack(side="right", padx=5)

    def view_history_details(self, ref_code):
        top = ctk.CTkToplevel(self)
        top.title(f"{ref_code}")
        top.geometry("500x400")
        top.grab_set()

        details = self.db.get_history_details(ref_code)
        ctk.CTkLabel(top, text=f"Detalles: {ref_code}", font=("Arial", 14, "bold")).pack(pady=10)
        s = ctk.CTkScrollableFrame(top)
        s.pack(fill="both", expand=True, padx=10, pady=5)
        for serv, cant, precio in details:
            r = ctk.CTkFrame(s)
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(r, text=serv, anchor="w", wraplength=300).pack(side="left", padx=5, fill="x", expand=True)
            ctk.CTkLabel(r, text=f"x{cant}  ${precio:.2f}").pack(side="right", padx=5)

    # ================= ADMIN (CORREGIDO) =================
    def setup_admin_ui(self):
        self.tab_admin.grid_columnconfigure(0, weight=1)
        self.tab_admin.grid_columnconfigure(1, weight=1)
        
        # CORRECCION: El peso va a la fila 2 (Lista), no a la fila 1 (Header)
        self.tab_admin.grid_rowconfigure(0, weight=0) # Controles
        self.tab_admin.grid_rowconfigure(1, weight=0) # Header
        self.tab_admin.grid_rowconfigure(2, weight=1) # Lista

        # --- CONTROLES ---
        controls_frame = ctk.CTkFrame(self.tab_admin)
        controls_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        
        # Categorias
        cat_box = ctk.CTkFrame(controls_frame, fg_color="transparent")
        cat_box.pack(side="left", padx=10, pady=5)
        ctk.CTkLabel(cat_box, text="Categorías", font=("Arial", 12, "bold")).pack()
        self.new_cat_entry = ctk.CTkEntry(cat_box, placeholder_text="Nueva Cat.", width=120)
        self.new_cat_entry.pack(pady=2)
        ctk.CTkButton(cat_box, text="Crear", width=120, command=self.create_category).pack(pady=2)
        self.del_cat_combo = ctk.CTkComboBox(cat_box, width=120, values=[])
        self.del_cat_combo.pack(pady=2)
        ctk.CTkButton(cat_box, text="Eliminar", width=120, fg_color="darkred", command=self.delete_category).pack(pady=2)
        
        # Nuevo Item
        item_box = ctk.CTkFrame(controls_frame, fg_color="transparent")
        item_box.pack(side="left", padx=10, pady=5)
        ctk.CTkLabel(item_box, text="Nuevo Servicio Manual", font=("Arial", 12, "bold")).pack()
        self.new_item_name = ctk.CTkEntry(item_box, placeholder_text="Nombre Servicio", width=200)
        self.new_item_name.pack(pady=2)
        sub_row = ctk.CTkFrame(item_box, fg_color="transparent")
        sub_row.pack(pady=2)
        self.new_item_price = ctk.CTkEntry(sub_row, placeholder_text="$ Precio", width=80)
        self.new_item_price.pack(side="left", padx=2)
        self.new_item_cat = ctk.CTkComboBox(sub_row, width=110, values=[])
        self.new_item_cat.pack(side="left", padx=2)
        ctk.CTkButton(item_box, text="Guardar Servicio", command=self.add_manual_item).pack(pady=5)

        # Importar
        imp_box = ctk.CTkFrame(controls_frame, fg_color="transparent")
        imp_box.pack(side="left", padx=20, pady=5)
        ctk.CTkLabel(imp_box, text="Masivo", font=("Arial", 12, "bold")).pack()
        ctk.CTkButton(imp_box, text="Importar Excel", fg_color="green", command=self.import_excel).pack(pady=10)
        ctk.CTkButton(imp_box, text="Refrescar Lista", fg_color="gray", command=self.refresh_admin_all).pack(pady=5)

        # --- LISTA TIPO TABLA ---
        # Encabezado Fijo
        header_frame = ctk.CTkFrame(self.tab_admin, height=30, fg_color="#CCCCCC")
        header_frame.grid(row=1, column=0, columnspan=2, sticky="new", padx=10, pady=(5,0))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=0)
        header_frame.grid_columnconfigure(2, weight=0)
        header_frame.grid_columnconfigure(3, weight=0)
        
        ctk.CTkLabel(header_frame, text="NOMBRE DEL SERVICIO", anchor="w", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="ew", padx=10)
        ctk.CTkLabel(header_frame, text="CATEGORIA", width=120, font=("Arial", 10, "bold")).grid(row=0, column=1, padx=5)
        ctk.CTkLabel(header_frame, text="PRECIO", width=80, font=("Arial", 10, "bold")).grid(row=0, column=2, padx=5)
        ctk.CTkLabel(header_frame, text="ACCIONES", width=100, font=("Arial", 10, "bold")).grid(row=0, column=3, padx=10)

        # Lista Scrollable
        self.admin_scroll = ctk.CTkScrollableFrame(self.tab_admin)
        self.admin_scroll.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=10, pady=(0,5))
        
        self.refresh_admin_all()

    def create_category(self):
        name = self.new_cat_entry.get()
        if name:
            if self.db.add_category(name):
                messagebox.showinfo("OK", "Categoría creada")
                self.new_cat_entry.delete(0, 'end')
                self.refresh_admin_all()
            else: messagebox.showerror("Error", "Existe")

    def delete_category(self):
        name = self.del_cat_combo.get()
        if name and messagebox.askyesno("Alerta", f"¿Borrar '{name}' y sus servicios?"):
            self.db.delete_category(name)
            self.refresh_admin_all()

    def add_manual_item(self):
        name = self.new_item_name.get()
        try: price = float(self.new_item_price.get())
        except: return messagebox.showerror("Error", "Precio inválido")
        cat = self.new_item_cat.get()
        
        if name and cat:
            if self.db.add_service(name, price, cat):
                messagebox.showinfo("OK", "Agregado")
                self.new_item_name.delete(0, 'end'); self.new_item_price.delete(0, 'end')
                self.refresh_admin_all()
            else: messagebox.showerror("Error", "Error BD")

    def import_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx;*.xls")])
        if path:
            try:
                df = pd.read_excel(path)
                df.columns = [c.lower() for c in df.columns]
                c = 0
                for _, row in df.iterrows():
                    self.db.add_category(row['categoria'])
                    if self.db.add_service(row['nombre'], float(row['precio']), row['categoria']): c += 1
                messagebox.showinfo("OK", f"Importados {c} items.")
                self.refresh_admin_all()
            except Exception as e: messagebox.showerror("Error", str(e))

    def refresh_admin_all(self):
        cats = [c[1] for c in self.db.get_categories()]
        if cats:
            self.del_cat_combo.configure(values=cats); self.del_cat_combo.set(cats[0])
            self.new_item_cat.configure(values=cats); self.new_item_cat.set(cats[0])
        
        for w in self.admin_scroll.winfo_children(): w.destroy()
        
        rows = self.db.get_all_services_admin()
        
        for i, (i_id, name, price, c_name) in enumerate(rows):
            bg_color = "#EBEBEB" if i % 2 == 0 else "transparent"
            r = ctk.CTkFrame(self.admin_scroll, fg_color=bg_color, corner_radius=0)
            r.pack(fill="x", pady=0)
            
            r.grid_columnconfigure(0, weight=1) 
            r.grid_columnconfigure(1, weight=0)
            r.grid_columnconfigure(2, weight=0)
            r.grid_columnconfigure(3, weight=0)

            ctk.CTkLabel(r, text=name, anchor="w", justify="left", wraplength=400).grid(row=0, column=0, sticky="ew", padx=10, pady=8)
            ctk.CTkLabel(r, text=c_name, width=120, text_color="gray").grid(row=0, column=1, padx=5)
            
            p_var = ctk.StringVar(value=str(price))
            ctk.CTkEntry(r, textvariable=p_var, width=60).grid(row=0, column=2, padx=5)
            
            btn_box = ctk.CTkFrame(r, fg_color="transparent")
            btn_box.grid(row=0, column=3, padx=10)
            ctk.CTkButton(btn_box, text="💾", width=30, command=lambda i=i_id, v=p_var: self.db.update_price(i, float(v.get()))).pack(side="left", padx=2)
            ctk.CTkButton(btn_box, text="🗑️", width=30, fg_color="darkred", command=lambda i=i_id: self.delete_svc(i)).pack(side="left", padx=2)

        self.refresh_categories_dropdown()

    def delete_svc(self, i_id):
        if messagebox.askyesno("Confirmar", "¿Eliminar?"):
            self.db.delete_service(i_id)
            self.refresh_admin_all()

    # ================= CONFIG =================
    def setup_config_ui(self):
        f = ctk.CTkFrame(self.tab_config)
        f.pack(padx=20, pady=20, fill="both", expand=True)
        ctk.CTkLabel(f, text="Configuración", font=("Arial", 18, "bold")).pack(pady=10)
        ctk.CTkLabel(f, text="Nombre Clínica:").pack()
        self.conf_name = ctk.CTkEntry(f, width=300)
        self.conf_name.insert(0, self.clinic_name)
        self.conf_name.pack(pady=5)
        ctk.CTkButton(f, text="Logo", command=self.pick_logo).pack(pady=10)
        self.lbl_path = ctk.CTkLabel(f, text=self.logo_path or "Sin logo")
        self.lbl_path.pack()
        ctk.CTkButton(f, text="Guardar", fg_color="green", command=self.save_config).pack(pady=20)

    def pick_logo(self):
        path = filedialog.askopenfilename(filetypes=[("Img", "*.png;*.jpg;*.jpeg")])
        if path: self.lbl_path.configure(text=path)

    def save_config(self):
        name = self.conf_name.get()
        path = self.lbl_path.cget("text")
        if "Sin logo" in path or "Err" in path: path = ""
        self.db.set_config("clinic_name", name)
        self.db.set_config("logo_path", path)
        self.clinic_name = name; self.logo_path = path
        self.update_header_visuals()
        messagebox.showinfo("OK", "Guardado")

if __name__ == "__main__":
    app = ClinicApp()
    app.mainloop()