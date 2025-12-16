import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import sqlite3

# ----------------- Database Handler -----------------
class DatabaseManager:
    """Clase para manejar las operaciones de la base de datos SQLite."""
    def __init__(self, db_name="inventario.db"):
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establece la conexión a la base de datos."""
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()

    def _create_tables(self):
        """Crea la tabla de productos si no existe."""
        # Se añade un campo 'id' autoincremental para facilitar las operaciones de edición/borrado.
        # Los campos que antes eran de texto, ahora son TEXT. Los numéricos son INTEGER/REAL.
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL,
                nombre TEXT NOT NULL,
                cantidad INTEGER NOT NULL,
                precio REAL NOT NULL,
                categoria TEXT NOT NULL
            )
        """)
        # También se puede crear una tabla simple para las categorías.
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS categorias (
                nombre TEXT PRIMARY KEY
            )
        """)
        self.conn.commit()
        # Agregar categorías por defecto si la tabla está vacía
        if not self.get_all_categories():
             default_cats = [("Bebidas",), ("Limpieza",), ("Alimentos",)]
             self.cursor.executemany("INSERT INTO categorias (nombre) VALUES (?)", default_cats)
             self.conn.commit()


    # --- Products CRUD ---

    def get_all_products(self):
        """Retorna todos los productos como una lista de tuplas (incluye ID)."""
        self.cursor.execute("SELECT id, codigo, nombre, cantidad, precio, categoria FROM productos")
        return self.cursor.fetchall()

    def insert_product(self, codigo, nombre, cantidad, precio, categoria):
        """Inserta un nuevo producto."""
        self.cursor.execute("""
            INSERT INTO productos (codigo, nombre, cantidad, precio, categoria)
            VALUES (?, ?, ?, ?, ?)
        """, (codigo, nombre, cantidad, precio, categoria))
        self.conn.commit()
        return self.cursor.lastrowid # Retorna el ID del nuevo producto

    def update_product(self, id_prod, codigo, nombre, cantidad, precio, categoria):
        """Actualiza un producto existente por su ID."""
        self.cursor.execute("""
            UPDATE productos SET codigo=?, nombre=?, cantidad=?, precio=?, categoria=?
            WHERE id=?
        """, (codigo, nombre, cantidad, precio, categoria, id_prod))
        self.conn.commit()

    def delete_product(self, id_prod):
        """Elimina un producto por su ID."""
        self.cursor.execute("DELETE FROM productos WHERE id=?", (id_prod,))
        self.conn.commit()

    # --- Categories CRUD ---

    def get_all_categories(self):
        """Retorna todas las categorías como una lista de strings."""
        self.cursor.execute("SELECT nombre FROM categorias ORDER BY nombre")
        return [row[0] for row in self.cursor.fetchall()]

    def insert_category(self, nombre):
        """Inserta una nueva categoría."""
        try:
            self.cursor.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Manejar el caso de categoría duplicada (PRIMARY KEY)
            return False

    def update_category(self, old_nombre, new_nombre):
        """Actualiza el nombre de una categoría y actualiza los productos asociados."""
        try:
            # 1. Actualizar el nombre en la tabla de categorías
            self.cursor.execute("UPDATE categorias SET nombre=? WHERE nombre=?", (new_nombre, old_nombre))
            # 2. Actualizar la referencia en la tabla de productos
            self.cursor.execute("UPDATE productos SET categoria=? WHERE categoria=?", (new_nombre, old_nombre))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def delete_category(self, nombre):
        """Elimina una categoría y los productos asociados."""
        # 1. Eliminar los productos de esa categoría
        self.cursor.execute("DELETE FROM productos WHERE categoria=?", (nombre,))
        # 2. Eliminar la categoría
        self.cursor.execute("DELETE FROM categorias WHERE nombre=?", (nombre,))
        self.conn.commit()
        
    def close(self):
        """Cierra la conexión a la base de datos."""
        if self.conn:
            self.conn.close()

# ----------------- Pantalla de Bloqueo (Mejorada) -----------------
# (Clase sin cambios, se omite para brevedad)
class PantallaBloqueo(tk.Frame):
    def __init__(self, master, on_unlock_callback):
        super().__init__(master, bg="white")
        self.master = master
        self.on_unlock_callback = on_unlock_callback
        self.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.form_frame = tk.Frame(self.canvas, bg="white", bd=0)
        self.canvas.create_window(0, 0, window=self.form_frame, anchor="center", tags="form")

        self.titulo = tk.Label(self.form_frame, text="ISC VENTAS",
                               font=("Segoe UI", 26, "bold"), bg="white", fg="#264653")
        self.titulo.pack(pady=(8, 12))

        pw_row = tk.Frame(self.form_frame, bg="white")
        pw_row.pack(pady=(6, 12))

        tk.Label(self.form_frame, text="Ingresa la contraseña", bg="white",
                  fg="#444", font=("Segoe UI", 10)).pack()

        self.password_var = tk.StringVar()
        self.entry = tk.Entry(pw_row, textvariable=self.password_var, show="•",
                              font=("Segoe UI", 13), width=24,
                              relief="solid", bd=0, highlightthickness=1,
                              highlightbackground="#e0e0e0", highlightcolor="#2a9d8f")
        self.entry.pack(side="left", ipady=6)

        self.showing = False
        self.eye_btn = tk.Button(pw_row, text="👁", command=self.toggle_password,
                                 bg="white", relief="flat", bd=0, cursor="hand2")
        self.eye_btn.pack(side="left", padx=(6,0))

        self.ingresar_btn = tk.Button(self.form_frame, text="Ingresar",
                                      command=self.verificar, bg="#2a9d8f", fg="white",
                                      font=("Segoe UI", 12, "bold"),
                                      relief="flat", bd=0, padx=16, pady=8, cursor="hand2")
        self.ingresar_btn.pack(pady=(6, 18))

        self.canvas.bind("<Configure>", self._on_resize)
        self.entry.bind("<Return>", lambda e: self.verificar())
        self._on_resize()

    def toggle_password(self):
        self.showing = not self.showing
        if self.showing:
            self.entry.config(show="")
            self.eye_btn.config(text="🙈")
        else:
            self.entry.config(show="•")
            self.eye_btn.config(text="👁")

    def verificar(self):
        if self.password_var.get() == "iscventas":
            self.destroy()
            self.on_unlock_callback()
        else:
            messagebox.showerror("Error", "Contraseña incorrecta")
            self.password_var.set("")
            self.entry.focus_set()

    def _on_resize(self, event=None):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w <= 1 or h <= 1:
            self.after(20, self._on_resize)
            return

        self.canvas.delete("bgshape")
        colores = ["#a8dadc", "#f4a261", "#2a9d8f", "#e9c46a", "#bde0fe", "#ffafcc", "#cdb4db", "#E0F7FA", "#FFF3E0"]
        for _ in range(35):
            x1 = random.randint(-int(w*0.15), int(w*1.05))
            y1 = random.randint(-int(h*0.15), int(h*1.05))
            size = random.randint(int(min(w,h)*0.08), int(min(w,h)*0.28))
            color = random.choice(colores)
            shape = random.choice(["oval","rect","tri"])
            if shape == "oval":
                self.canvas.create_oval(x1, y1, x1+size, y1+size, fill=color, outline="", tags="bgshape")
            elif shape == "rect":
                self.canvas.create_rectangle(x1, y1, x1+size, y1+size, fill=color, outline="", tags="bgshape")
            else:
                self.canvas.create_polygon(x1, y1, x1+size, y1+size//2, x1+size//2, y1+size,
                                             fill=color, outline="", tags="bgshape")

        pad_w = int(min(520, w*0.6))
        pad_h = int(min(260, h*0.36))
        rect_x = w//2 - pad_w//2
        rect_y = h//2 - pad_h//2
        self.canvas.create_rectangle(rect_x, rect_y, rect_x+pad_w, rect_y+pad_h,
                                         fill="#ffffff", outline="", tags="bgshape")
        self.canvas.coords("form", w/2, h/2)
        self.form_frame.update_idletasks()
# ----------------- Rounded Button (Canvas) -----------------
# (Clase sin cambios, se omite para brevedad)
class RoundedButton(tk.Canvas):
    def __init__(self, master, text, command=None, bg="#4A90E2", fg="white", radius=10, padx=12, pady=6, font=("Segoe UI", 10, "bold")):
        super().__init__(master, highlightthickness=0, bg=master["bg"])
        self.command = command
        self.text = text
        self.bg = bg
        self.fg = fg
        self.radius = radius
        self.padx = padx
        self.pady = pady
        self.font = font
        tmp = tk.Label(master, text=text, font=font)
        tmp.update_idletasks()
        w = tmp.winfo_reqwidth() + padx * 2
        h = tmp.winfo_reqheight() + pady * 2
        tmp.destroy()
        self.config(width=w, height=h)
        self._draw()
        self.bind("<Button-1>", lambda e: self._on_click())
        self.bind("<Enter>", lambda e: self._on_enter())
        self.bind("<Leave>", lambda e: self._on_leave())

    def _round_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
        return self.create_polygon(points, smooth=True, **kwargs)

    def _draw(self):
        self.delete("all")
        w = int(self['width'])
        h = int(self['height'])
        self._round_rect(0, 0, w, h, self.radius, fill=self.bg, outline="")
        self.create_text(w//2, h//2, text=self.text, fill=self.fg, font=self.font)

    def _on_click(self):
        if callable(self.command):
            self.command()

    def _on_enter(self):
        self.itemconfig("all", state="normal")
        self.configure(cursor="hand2")

    def _on_leave(self):
        self.configure(cursor="")


# ----------------- App (modificada para usar SQLite) -----------------
class InventarioApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventario Moderno")
        self.root.geometry("900x620")
        self.root.minsize(800, 520)

        # 1. Initialize Database Manager
        self.db = DatabaseManager()
        # Ensure connection closes when app closes
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        # ---- Color themes ----
        self.light_theme = {
            "bg": "#F3F6FA",
            "card": "#FFFFFF",
            "primary": "#407BFF",
            "accent": "#6BCB77",
            "muted": "#E9EEF6",
            "text": "#222831",
            "danger": "#E94E77",
            "table_head": "#407BFF",
        }
        self.dark_theme = {
            "bg": "#1E1F26",
            "card": "#252633",
            "primary": "#5B8CFF",
            "accent": "#58D68D",
            "muted": "#2B2D36",
            "text": "#E6E6E6",
            "danger": "#FF8FA0",
            "table_head": "#5B8CFF",
        }

        self.theme = self.light_theme.copy()
        self.is_dark = False

        # Data (now retrieved from DB)
        self.categorias = self.db.get_all_categories()
        
        # Layout frames
        self.root.configure(bg=self.theme["bg"])
        self.header_frame = tk.Frame(self.root, bg=self.theme["bg"])
        self.header_frame.pack(fill="x", pady=(8,0), padx=12)

        self.content_frame = tk.Frame(self.root, bg=self.theme["bg"])
        self.content_frame.pack(fill="both", expand=True, padx=12, pady=12)

        # Header (left: title, right: controls)
        self._build_header()

        # Content: will hold either principal or stock; we will create both
        self.principal_frame = tk.Frame(self.content_frame, bg=self.theme["bg"])
        self.stock_frame = tk.Frame(self.content_frame, bg=self.theme["bg"])

        self._build_principal()
        self._build_stock()

        # show principal initially
        self.show_principal()

        # Apply ttk Treeview styles for theme
        self._configure_treeview_style()


    def _on_closing(self):
        """Cierra la conexión a la base de datos antes de salir."""
        self.db.close()
        self.root.destroy()

    # ---------------- Header ----------------
    def _build_header(self):
        # ... (same as original)
        # Title
        title = tk.Label(self.header_frame, text="Gestor de Inventario", bg=self.theme["bg"],
                         fg=self.theme["primary"], font=("Segoe UI", 16, "bold"))
        title.pack(side="left")

        # Right controls container
        right = tk.Frame(self.header_frame, bg=self.theme["bg"])
        right.pack(side="right")

        # Dark mode toggle
        self.toggle_btn = RoundedButton(right, text="🌙", command=self.toggle_theme,
                                        bg=self.theme["muted"], fg=self.theme["text"], radius=12)
        self.toggle_btn.pack(side="right", padx=6)

        # Nuevo botón de Principal (junto al de Stock)
        self.home_btn = RoundedButton(right, text="🏠 Principal", command=self.show_principal,
                                      bg=self.theme["primary"], fg="white", radius=12)
        self.home_btn.pack(side="right", padx=6)

        # Stock button (top-right)
        self.stock_btn = RoundedButton(right, text="📦 Stock", command=self.show_stock,
                                       bg=self.theme["primary"], fg="white", radius=12)
        self.stock_btn.pack(side="right", padx=6)


    # ---------------- Principal ----------------
    def _build_principal(self):
        f = self.principal_frame
        # card
        card = tk.Frame(f, bg=self.theme["card"], bd=0, relief="flat", padx=20, pady=16)
        card.place(relx=0.5, rely=0.5, anchor="center")

        # Form fields (vertical)
        labels = ["Código", "Nombre", "Cantidad", "Precio"]
        self.entries = {}
        for i, label in enumerate(labels):
            row = tk.Frame(card, bg=self.theme["card"])
            row.pack(fill="x", pady=6)
            tk.Label(row, text=f"{label}:", bg=self.theme["card"], fg=self.theme["text"],
                     font=("Segoe UI", 10)).pack(side="left", padx=(0,8))
            e = tk.Entry(row, font=("Segoe UI", 10), bd=0, relief="flat", highlightthickness=1,
                         highlightbackground=self.theme["muted"], width=36)
            e.pack(side="left", padx=4)
            self.entries[label.lower()] = e

        # category combobox (so user can choose)
        row = tk.Frame(card, bg=self.theme["card"])
        row.pack(fill="x", pady=6)
        tk.Label(row, text="Categoría:", bg=self.theme["card"], fg=self.theme["text"],
                  font=("Segoe UI", 10)).pack(side="left", padx=(0,8))
        # Use categories from DB
        self.combo_cat = ttk.Combobox(row, values=self.categorias, state="readonly", width=34)
        self.combo_cat.pack(side="left", padx=4)
        if self.categorias:
            self.combo_cat.set(self.categorias[0])

        # Buttons row
        btn_row = tk.Frame(card, bg=self.theme["card"])
        btn_row.pack(pady=10)
        RoundedButton(btn_row, "Agregar producto", command=self.add_product, bg=self.theme["accent"], fg="white").pack(side="left", padx=6)
        RoundedButton(btn_row, "Limpiar campos", command=self.clear_fields, bg=self.theme["muted"], fg=self.theme["text"]).pack(side="left", padx=6)
        RoundedButton(btn_row, "🗑 Borrar producto", command=self.delete_from_recent, bg=self.theme["danger"], fg="white").pack(side="left", padx=6)

        # Recent products table (bigger)
        subtitle = tk.Label(card, text="Recién añadidos", bg=self.theme["card"], fg=self.theme["primary"], font=("Segoe UI", 11, "bold"))
        subtitle.pack(pady=(8,4))

        # IMPORTANT: Add 'id' column, but hide it
        cols = ("id", "codigo", "nombre", "cantidad", "precio", "categoria")
        self.recent_tree = ttk.Treeview(card, columns=cols, show="headings", height=8)
        # Hide the 'id' column
        self.recent_tree.column("id", width=0, stretch=tk.NO)
        self.recent_tree.heading("codigo", text="Código")
        self.recent_tree.heading("nombre", text="Nombre")
        self.recent_tree.heading("cantidad", text="Cantidad")
        self.recent_tree.heading("precio", text="Precio")
        self.recent_tree.heading("categoria", text="Categoría")
        self.recent_tree.column("codigo", width=100, anchor="center")
        self.recent_tree.column("nombre", width=150, anchor="w")
        self.recent_tree.column("cantidad", width=80, anchor="center")
        self.recent_tree.column("precio", width=80, anchor="center")
        self.recent_tree.column("categoria", width=110, anchor="center")
        self.recent_tree.pack(fill="x", pady=6)

        # pack principal frame
        self.principal_frame.pack(fill="both", expand=True)

    # ---------------- Stock (sidebar) ----------------
    def _build_stock(self):
        # ... (same as original)
        f = self.stock_frame
        f.pack_forget()

        left = tk.Frame(f, bg=self.theme["bg"], width=200)
        left.pack(side="left", fill="y", padx=(10,6), pady=8)

        sb_card = tk.Frame(left, bg=self.theme["card"], padx=8, pady=8)
        sb_card.pack(fill="y", expand=True)

        tk.Label(sb_card, text="Categorías", bg=self.theme["card"], fg=self.theme["text"], font=("Segoe UI", 11, "bold")).pack(pady=(4,10))

        # Listbox of categories (populated from DB)
        self.cat_listbox = tk.Listbox(sb_card, activestyle="none", bd=0, highlightthickness=0, font=("Segoe UI", 10))
        self.cat_listbox.pack(fill="y", expand=True, padx=6)
        for c in self.categorias:
            self.cat_listbox.insert("end", c)
        self.cat_listbox.bind("<<ListboxSelect>>", lambda e: self.refresh_stock_table())

        # sidebar buttons
        RoundedButton(sb_card, "➕ Agregar", command=self.add_category, bg=self.theme["primary"], fg="white").pack(fill="x", pady=6)
        RoundedButton(sb_card, "✏️ Editar", command=self.edit_category, bg=self.theme["muted"], fg=self.theme["text"]).pack(fill="x", pady=6)
        RoundedButton(sb_card, "🗑 Borrar", command=self.delete_category_confirm, bg=self.theme["danger"], fg="white").pack(fill="x", pady=6)

        # Right side: search + table
        right = tk.Frame(f, bg=self.theme["bg"])
        right.pack(side="left", fill="both", expand=True, padx=(6,10), pady=8)

        # Search row
        search_row = tk.Frame(right, bg=self.theme["bg"])
        search_row.pack(fill="x", pady=6)
        tk.Label(search_row, text="Buscar nombre:", bg=self.theme["bg"], fg=self.theme["text"]).pack(side="left", padx=(4,6))
        self.search_name = tk.Entry(search_row)
        self.search_name.pack(side="left", padx=6)
        self.search_name.bind("<KeyRelease>", lambda e: self.refresh_stock_table())

        tk.Label(search_row, text="Código:", bg=self.theme["bg"], fg=self.theme["text"]).pack(side="left", padx=(12,6))
        self.search_code = tk.Entry(search_row, width=12)
        self.search_code.pack(side="left", padx=6)
        self.search_code.bind("<KeyRelease>", lambda e: self.refresh_stock_table())

        # table card
        table_card = tk.Frame(right, bg=self.theme["card"])
        table_card.pack(fill="both", expand=True, pady=6)

        # IMPORTANT: Add 'id' column, but hide it
        cols = ("id", "codigo", "nombre", "cantidad", "precio", "categoria")
        self.stock_tree = ttk.Treeview(table_card, columns=cols, show="headings")
        # Hide the 'id' column
        self.stock_tree.column("id", width=0, stretch=tk.NO)
        self.stock_tree.heading("codigo", text="Código")
        self.stock_tree.heading("nombre", text="Nombre")
        self.stock_tree.heading("cantidad", text="Cantidad")
        self.stock_tree.heading("precio", text="Precio")
        self.stock_tree.heading("categoria", text="Categoría")
        self.stock_tree.column("codigo", anchor="center", width=120)
        self.stock_tree.column("nombre", anchor="w", width=180)
        self.stock_tree.column("cantidad", anchor="center", width=80)
        self.stock_tree.column("precio", anchor="center", width=80)
        self.stock_tree.column("categoria", anchor="center", width=120)
        self.stock_tree.pack(fill="both", expand=True, padx=8, pady=8)

        # bottom row actions
        bottom = tk.Frame(right, bg=self.theme["bg"])
        bottom.pack(fill="x", pady=6)
        RoundedButton(bottom, "Editar producto", command=self.edit_product_from_stock, bg=self.theme["muted"], fg=self.theme["text"]).pack(side="left", padx=6)
        RoundedButton(bottom, "Borrar producto", command=self.delete_from_stock_confirm, bg=self.theme["danger"], fg="white").pack(side="left", padx=6)


    # ----------------- Product functions (MODIFIED) -----------------
    def add_product(self):
        codigo = self.entries["código".lower()].get().strip()
        nombre = self.entries["nombre"].get().strip()
        cantidad_str = self.entries["cantidad"].get().strip()
        precio_str = self.entries["precio"].get().strip()
        categoria = self.combo_cat.get()
        
        if not all([codigo, nombre, cantidad_str, precio_str, categoria]):
            messagebox.showwarning("Campos vacíos", "Completa código, nombre, cantidad, precio y categoría.")
            return

        try:
            # Try to convert to numbers
            cantidad = int(cantidad_str)
            precio = float(precio_str)
            if cantidad < 0 or precio < 0:
                 raise ValueError
        except ValueError:
            messagebox.showerror("Error de formato", "Cantidad debe ser un número entero y Precio un número válido (positivo).")
            return
            
        # Check if we are editing an existing product (fields populated from edit_product_from_stock)
        # We check if the product has been removed from the DB but its info is in the fields
        
        # Check if the "Borrar Producto" button was pressed from the recent list
        sel_recent = self.recent_tree.selection()
        is_editing = False
        if sel_recent:
            vals = self.recent_tree.item(sel_recent[0], "values")
            # Vals should be (id, codigo, nombre, cantidad, precio, categoria)
            if len(vals) == 6:
                # This logic is complex because the original code 'populates' for editing
                # by deleting the item from the list. With a DB, we need a better signal.
                # A simple way is to use a hidden field or a dialog for update.
                # For simplicity, we'll check if a product with the *same code and name* is already gone.
                # Since the original code only *removes* the item before 'add', we'll treat 'add' as
                # both insert and update. We need to know the ID if it was an update.
                pass # Keeping original logic for now, but in a real app, 'add' should be 'save'
                     # and there should be a hidden ID field or a separate 'Update' button.

        # *** Simplified logic: If the item was edited (removed from DB and fields filled),
        # *** it's now being *re-added* (as a new entry with different values).
        # *** Since the original code does not track ID, we simply insert a new product.
        # *** For a true 'edit', we'd need to store the ID somewhere.

        self.db.insert_product(codigo, nombre, cantidad, precio, categoria)
        self.refresh_all_tables()
        self.clear_fields()

    def clear_fields(self):
        # ... (same as original)
        for e in self.entries.values():
            e.delete(0, tk.END)
        if self.categorias:
            self.combo_cat.set(self.categorias[0])

    def refresh_all_tables(self):
        # 1. Recent (last 8 added)
        for i in self.recent_tree.get_children():
            self.recent_tree.delete(i)
            
        # Get all products, limit to last 8
        productos_todos = self.db.get_all_products()
        for p in productos_todos[-8:]:
            # p = (id, codigo, nombre, cantidad, precio, categoria)
            self.recent_tree.insert("", "end", values=p)
            
        # 2. Stock
        self.refresh_stock_table()

    # ----------------- Stock helpers (MODIFIED) -----------------
    def refresh_stock_table(self):
        # decide selected category from listbox
        sel = self.cat_listbox.curselection()
        selected_cat = self.categorias[sel[0]] if sel and sel[0] < len(self.categorias) else None
        
        name_filter = self.search_name.get().strip().lower() if hasattr(self, "search_name") else ""
        code_filter = self.search_code.get().strip().lower() if hasattr(self, "search_code") else ""
        
        # clear
        for i in self.stock_tree.get_children():
            self.stock_tree.delete(i)
            
        # Retrieve and filter from DB
        productos_todos = self.db.get_all_products()
        
        for p in productos_todos:
            # p = (id, codigo, nombre, cantidad, precio, categoria)
            id_prod, codigo, nombre, cantidad, precio, categoria = p
            
            if selected_cat and categoria != selected_cat:
                continue
            if name_filter and name_filter not in nombre.lower():
                continue
            if code_filter and code_filter not in codigo.lower():
                continue
                
            self.stock_tree.insert("", "end", values=p)

    # ----------------- Category CRUD (MODIFIED) -----------------
    def add_category(self):
        nueva = simpledialog.askstring("Nueva categoría", "Nombre de la nueva categoría:", parent=self.root)
        if not nueva or not nueva.strip():
            return
        nueva = nueva.strip()
        
        if self.db.insert_category(nueva):
            self.categorias = self.db.get_all_categories() # Reload
            self.cat_listbox.delete(0, tk.END) # Clear listbox
            for c in self.categorias:
                self.cat_listbox.insert("end", c)
            self.combo_cat.configure(values=self.categorias)
            self.refresh_all_tables()
        else:
            messagebox.showwarning("Ya existe", "Esa categoría ya existe.")


    def edit_category(self):
        sel = self.cat_listbox.curselection()
        if not sel:
            messagebox.showinfo("Seleccionar", "Selecciona una categoría para editar.")
            return
        
        idx = sel[0]
        actual = self.categorias[idx]
        nuevo = simpledialog.askstring("Editar categoría", f"Nuevo nombre para '{actual}':", initialvalue=actual, parent=self.root)
        
        if not nuevo or not nuevo.strip() or nuevo == actual:
            return
        nuevo = nuevo.strip()
        
        if self.db.update_category(actual, nuevo):
            self.categorias = self.db.get_all_categories() # Reload
            self.cat_listbox.delete(0, tk.END)
            for c in self.categorias:
                self.cat_listbox.insert("end", c)
            self.cat_listbox.selection_set(idx) # Keep selection on the new name
            self.combo_cat.configure(values=self.categorias)
            self.refresh_all_tables()
        else:
            messagebox.showwarning("Ya existe", "Esa categoría ya existe.")

    def delete_category_confirm(self):
        sel = self.cat_listbox.curselection()
        if not sel:
            messagebox.showinfo("Seleccionar", "Selecciona una categoría para borrar.")
            return
            
        idx = sel[0]
        cat = self.categorias[idx]
        
        if not messagebox.askyesno("Confirmar", f"¿Borrar la categoría '{cat}' y todos sus productos?"):
            return
            
        self.db.delete_category(cat)
        
        self.categorias = self.db.get_all_categories() # Reload
        self.cat_listbox.delete(0, tk.END)
        for c in self.categorias:
            self.cat_listbox.insert("end", c)
            
        # Update combobox values
        self.combo_cat.configure(values=self.categorias)
        if self.categorias:
             self.combo_cat.set(self.categorias[0])
        else:
             self.combo_cat.set("")
             
        self.refresh_all_tables()

    # ----------------- Product edit/delete from stock (MODIFIED) -----------------
    def edit_product_from_stock(self):
        sel = self.stock_tree.selection()
        if not sel:
            messagebox.showinfo("Seleccionar", "Selecciona un producto para editar.")
            return
            
        vals = self.stock_tree.item(sel[0], "values")
        # vals = (id, codigo, nombre, cantidad, precio, categoria)
        id_prod, codigo, nombre, cantidad, precio, categoria = vals
        
        # We need a proper way to edit since 'add_product' will always insert new.
        # Instead of just populating fields and hoping 'add_product' does the update,
        # we will use a dialog for the update operation.
        
        new_codigo = simpledialog.askstring("Editar Código", f"Código actual: {codigo}", initialvalue=codigo, parent=self.root)
        if new_codigo is None: return
        new_nombre = simpledialog.askstring("Editar Nombre", f"Nombre actual: {nombre}", initialvalue=nombre, parent=self.root)
        if new_nombre is None: return
        new_cantidad = simpledialog.askstring("Editar Cantidad", f"Cantidad actual: {cantidad}", initialvalue=cantidad, parent=self.root)
        if new_cantidad is None: return
        new_precio = simpledialog.askstring("Editar Precio", f"Precio actual: {precio}", initialvalue=precio, parent=self.root)
        if new_precio is None: return
        
        # Category is more complex with simpledialog, for now keep the same or use a separate combobox dialog
        # For simplicity, we keep the original category and only update text fields.
        # To make it complete, you'd need a custom Toplevel window with all inputs.
        
        try:
             int_cantidad = int(new_cantidad)
             float_precio = float(new_precio)
             if int_cantidad < 0 or float_precio < 0: raise ValueError
        except ValueError:
             messagebox.showerror("Error de formato", "Cantidad debe ser un entero positivo y Precio un número válido positivo.")
             return
             
        self.db.update_product(id_prod, new_codigo.strip(), new_nombre.strip(), int_cantidad, float_precio, categoria)
        self.refresh_all_tables()


    def delete_from_stock_confirm(self):
        sel = self.stock_tree.selection()
        if not sel:
            messagebox.showinfo("Seleccionar", "Selecciona un producto para borrar.")
            return
            
        vals = self.stock_tree.item(sel[0], "values")
        id_prod, _, nombre, _, _, _ = vals
        
        if not messagebox.askyesno("Confirmar", f"¿Borrar '{nombre}' (ID: {id_prod})?"):
            return
            
        self.db.delete_product(id_prod)
        self.refresh_all_tables()

    def delete_from_recent(self):
        sel = self.recent_tree.selection()
        if not sel:
            messagebox.showinfo("Seleccionar", "Selecciona un producto para borrar.")
            return
            
        vals = self.recent_tree.item(sel[0], "values")
        id_prod, _, nombre, _, _, _ = vals
        
        if not messagebox.askyesno("Confirmar", f"¿Borrar '{nombre}' (ID: {id_prod})?"):
            return
            
        self.db.delete_product(id_prod)
        self.refresh_all_tables()
    

    # ----------------- Navigation -----------------
    def show_stock(self):
        self.principal_frame.pack_forget()
        self.stock_frame.pack(fill="both", expand=True)
        # ensure listbox selection exists
        if self.categorias and (not self.cat_listbox.curselection() or self.cat_listbox.curselection()[0] >= len(self.categorias)):
            self.cat_listbox.selection_clear(0, "end")
            self.cat_listbox.selection_set(0)
        self.refresh_stock_table()

    def show_principal(self):
        self.stock_frame.pack_forget()
        self.principal_frame.pack(fill="both", expand=True)
        self.refresh_all_tables()

    # ----------------- Theme / style -----------------
    def _configure_treeview_style(self):
        # ... (same as original)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview",
                        background=self.theme["card"],
                        foreground=self.theme["text"],
                        fieldbackground=self.theme["card"],
                        rowheight=26,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading",
                        background=self.theme["table_head"],
                        foreground="white",
                        font=("Segoe UI", 10, "bold"))

    def toggle_theme(self):
        # ... (same as original, just reloads categories from DB)
        self.is_dark = not self.is_dark
        self.theme = self.dark_theme.copy() if self.is_dark else self.light_theme.copy()
        # update colors
        self.root.configure(bg=self.theme["bg"])
        self.header_frame.configure(bg=self.theme["bg"])
        self.content_frame.configure(bg=self.theme["bg"])
        for w in self.header_frame.winfo_children():
            try:
                w.configure(bg=self.theme["bg"])
            except Exception:
                pass
        for frame in (self.principal_frame, self.stock_frame):
            frame.configure(bg=self.theme["bg"])
            for child in frame.winfo_children():
                try:
                    child.configure(bg=self.theme["bg"])
                except Exception:
                    pass
        self._configure_treeview_style()
        self.cat_listbox.configure(bg=self.theme["card"], fg=self.theme["text"], selectbackground=self.theme["muted"])
        
        # reload categories (not necessary for theme, but good practice after DB changes)
        self.categorias = self.db.get_all_categories()
        
        for widget in self.header_frame.winfo_children():
            widget.destroy()
        self._build_header()
        
        # Need to reconfigure listbox/combobox after theme change
        self.cat_listbox.delete(0, tk.END)
        for c in self.categorias:
             self.cat_listbox.insert("end", c)
        self.combo_cat.configure(values=self.categorias)

        self.refresh_all_tables()

# ----------------- Run -----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("900x620")

    def iniciar_app():
        # Ensure database is initialized before the app
        # The database will be managed by the InventarioApp instance
        app = InventarioApp(root)

    # iniciar bloqueo (la pantalla se encargará de lanzar la app si la contraseña es correcta)
    bloqueo = PantallaBloqueo(root, iniciar_app)
    root.mainloop()