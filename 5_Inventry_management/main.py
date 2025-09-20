import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import openpyxl

# ----------------- Database Setup -----------------
conn = sqlite3.connect("inventory.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    qty INTEGER,
    price REAL,
    supplier_id INTEGER,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    contact TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS purchase_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    qty INTEGER,
    date TEXT,
    FOREIGN KEY(product_id) REFERENCES products(id)
)
""")
conn.commit()

# ----------------- Main App -----------------
class InventoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📦 Inventory Management System")
        self.root.geometry("1000x600")

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True)

        self.frame_products = ttk.Frame(nb)
        self.frame_suppliers = ttk.Frame(nb)
        self.frame_orders = ttk.Frame(nb)
        self.frame_reports = ttk.Frame(nb)

        nb.add(self.frame_products, text="Products")
        nb.add(self.frame_suppliers, text="Suppliers")
        nb.add(self.frame_orders, text="Purchase Orders")
        nb.add(self.frame_reports, text="Reports")

        self.build_products_ui()
        self.build_suppliers_ui()
        self.build_orders_ui()
        self.build_reports_ui()

        self.load_products()
        self.load_suppliers()
        self.load_orders()

    # ----------------- Products -----------------
    def build_products_ui(self):
        f = ttk.LabelFrame(self.frame_products, text="Manage Products", padding=10)
        f.pack(fill="x", padx=10, pady=10)

        self.p_name = tk.StringVar()
        self.p_qty = tk.IntVar()
        self.p_price = tk.DoubleVar()
        self.p_supplier = tk.IntVar()

        ttk.Label(f, text="Name:").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(f, textvariable=self.p_name).grid(row=0, column=1, padx=5)

        ttk.Label(f, text="Qty:").grid(row=0, column=2)
        ttk.Entry(f, textvariable=self.p_qty, width=10).grid(row=0, column=3, padx=5)

        ttk.Label(f, text="Price:").grid(row=0, column=4)
        ttk.Entry(f, textvariable=self.p_price, width=10).grid(row=0, column=5, padx=5)

        ttk.Label(f, text="Supplier ID:").grid(row=0, column=6)
        ttk.Entry(f, textvariable=self.p_supplier, width=10).grid(row=0, column=7, padx=5)

        ttk.Button(f, text="➕ Add Product", command=self.add_product).grid(row=0, column=8, padx=10)

        self.tree_products = ttk.Treeview(self.frame_products, columns=("ID", "Name", "Qty", "Price", "Supplier"), show="headings")
        for col in ("ID", "Name", "Qty", "Price", "Supplier"):
            self.tree_products.heading(col, text=col)
            self.tree_products.column(col, anchor="center")
        self.tree_products.pack(fill="both", expand=True, padx=10, pady=10)

    def add_product(self):
        if not self.p_name.get():
            messagebox.showerror("Error", "Enter product name")
            return
        cur.execute("INSERT INTO products (name, qty, price, supplier_id) VALUES (?, ?, ?, ?)",
                    (self.p_name.get(), self.p_qty.get(), self.p_price.get(), self.p_supplier.get() or None))
        conn.commit()
        self.load_products()
        self.p_name.set("")
        self.p_qty.set(0)
        self.p_price.set(0.0)
        self.p_supplier.set(0)

    def load_products(self):
        self.tree_products.delete(*self.tree_products.get_children())
        cur.execute("SELECT * FROM products")
        for row in cur.fetchall():
            self.tree_products.insert("", "end", values=row)

    # ----------------- Suppliers -----------------
    def build_suppliers_ui(self):
        f = ttk.LabelFrame(self.frame_suppliers, text="Manage Suppliers", padding=10)
        f.pack(fill="x", padx=10, pady=10)

        self.s_name = tk.StringVar()
        self.s_contact = tk.StringVar()

        ttk.Label(f, text="Name:").grid(row=0, column=0)
        ttk.Entry(f, textvariable=self.s_name).grid(row=0, column=1, padx=5)

        ttk.Label(f, text="Contact:").grid(row=0, column=2)
        ttk.Entry(f, textvariable=self.s_contact).grid(row=0, column=3, padx=5)

        ttk.Button(f, text="➕ Add Supplier", command=self.add_supplier).grid(row=0, column=4, padx=10)

        self.tree_suppliers = ttk.Treeview(self.frame_suppliers, columns=("ID", "Name", "Contact"), show="headings")
        for col in ("ID", "Name", "Contact"):
            self.tree_suppliers.heading(col, text=col)
            self.tree_suppliers.column(col, anchor="center")
        self.tree_suppliers.pack(fill="both", expand=True, padx=10, pady=10)

    def add_supplier(self):
        if not self.s_name.get():
            messagebox.showerror("Error", "Enter supplier name")
            return
        cur.execute("INSERT INTO suppliers (name, contact) VALUES (?, ?)", (self.s_name.get(), self.s_contact.get()))
        conn.commit()
        self.load_suppliers()
        self.s_name.set("")
        self.s_contact.set("")

    def load_suppliers(self):
        self.tree_suppliers.delete(*self.tree_suppliers.get_children())
        cur.execute("SELECT * FROM suppliers")
        for row in cur.fetchall():
            self.tree_suppliers.insert("", "end", values=row)

    # ----------------- Purchase Orders -----------------
    def build_orders_ui(self):
        f = ttk.LabelFrame(self.frame_orders, text="New Purchase Order", padding=10)
        f.pack(fill="x", padx=10, pady=10)

        self.o_product = tk.IntVar()
        self.o_qty = tk.IntVar()

        ttk.Label(f, text="Product ID:").grid(row=0, column=0)
        ttk.Entry(f, textvariable=self.o_product, width=10).grid(row=0, column=1, padx=5)

        ttk.Label(f, text="Qty:").grid(row=0, column=2)
        ttk.Entry(f, textvariable=self.o_qty, width=10).grid(row=0, column=3, padx=5)

        ttk.Button(f, text="➕ Add Order", command=self.add_order).grid(row=0, column=4, padx=10)

        self.tree_orders = ttk.Treeview(self.frame_orders, columns=("ID", "Product", "Qty", "Date"), show="headings")
        for col in ("ID", "Product", "Qty", "Date"):
            self.tree_orders.heading(col, text=col)
            self.tree_orders.column(col, anchor="center")
        self.tree_orders.pack(fill="both", expand=True, padx=10, pady=10)

    def add_order(self):
        if self.o_product.get() <= 0 or self.o_qty.get() <= 0:
            messagebox.showerror("Error", "Enter valid product ID and quantity")
            return

        cur.execute("INSERT INTO purchase_orders (product_id, qty, date) VALUES (?, ?, ?)",
                    (self.o_product.get(), self.o_qty.get(), datetime.now().strftime("%Y-%m-%d")))
        cur.execute("UPDATE products SET qty = qty + ? WHERE id=?", (self.o_qty.get(), self.o_product.get()))
        conn.commit()
        self.load_orders()
        self.load_products()
        self.o_product.set(0)
        self.o_qty.set(0)

    def load_orders(self):
        self.tree_orders.delete(*self.tree_orders.get_children())
        cur.execute("SELECT * FROM purchase_orders")
        for row in cur.fetchall():
            self.tree_orders.insert("", "end", values=row)

    # ----------------- Reports -----------------
    def build_reports_ui(self):
        ttk.Button(self.frame_reports, text="⚠️ Low Stock Alert", command=self.low_stock_report).pack(pady=10)
        ttk.Button(self.frame_reports, text="📊 Export Products to Excel", command=self.export_products).pack(pady=10)

    def low_stock_report(self):
        cur.execute("SELECT * FROM products WHERE qty < 5")
        rows = cur.fetchall()
        if not rows:
            messagebox.showinfo("Stock Status", "All products have sufficient stock ✅")
        else:
            alert = "\n".join([f"{r[1]} - {r[2]} left" for r in rows])
            messagebox.showwarning("Low Stock Alert", alert)

    def export_products(self):
        filename = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel Files", "*.xlsx")])
        if not filename:
            return

        cur.execute("SELECT * FROM products")
        rows = cur.fetchall()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Products"
        ws.append(["ID", "Name", "Qty", "Price", "Supplier ID"])
        for row in rows:
            ws.append(row)

        wb.save(filename)
        messagebox.showinfo("Success", f"Products exported to {filename}")


# ----------------- Run App -----------------
root = tk.Tk()
app = InventoryApp(root)
root.mainloop()
