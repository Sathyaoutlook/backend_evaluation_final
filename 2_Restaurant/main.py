import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import webbrowser
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# ----------------- Database Setup -----------------
conn = sqlite3.connect("restaurant_pos.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_no TEXT,
    item TEXT,
    qty INTEGER,
    price REAL,
    status TEXT,
    date TEXT
)
""")
conn.commit()

# ----------------- POS App -----------------
class RestaurantPOS:
    def __init__(self, root):
        self.root = root
        self.root.title("🍽 Restaurant POS System")
        self.root.geometry("1000x600")

        # Variables
        self.table_no = tk.StringVar()
        self.item_name = tk.StringVar()
        self.item_price = tk.DoubleVar()
        self.item_qty = tk.IntVar()

        # Cart
        self.cart = []

        # ----------------- UI -----------------
        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True)

        self.frame_pos = ttk.Frame(nb)
        self.frame_kitchen = ttk.Frame(nb)
        self.frame_cashier = ttk.Frame(nb)

        nb.add(self.frame_pos, text="Waiter (POS)")
        nb.add(self.frame_kitchen, text="Kitchen")
        nb.add(self.frame_cashier, text="Cashier")

        self.build_pos_ui()
        self.build_kitchen_ui()
        self.build_cashier_ui()
        self.load_kitchen_orders()
        self.load_cashier_orders()

    # ----------------- POS (Waiter) -----------------
    def build_pos_ui(self):
        f1 = ttk.LabelFrame(self.frame_pos, text="New Order", padding=10)
        f1.pack(fill="x", padx=10, pady=10)

        ttk.Label(f1, text="Table No:").grid(row=0, column=0)
        ttk.Entry(f1, textvariable=self.table_no, width=10).grid(row=0, column=1, padx=5)

        ttk.Label(f1, text="Item:").grid(row=0, column=2)
        ttk.Entry(f1, textvariable=self.item_name, width=20).grid(row=0, column=3, padx=5)

        ttk.Label(f1, text="Price:").grid(row=0, column=4)
        ttk.Entry(f1, textvariable=self.item_price, width=10).grid(row=0, column=5, padx=5)

        ttk.Label(f1, text="Qty:").grid(row=0, column=6)
        ttk.Entry(f1, textvariable=self.item_qty, width=10).grid(row=0, column=7, padx=5)

        ttk.Button(f1, text="➕ Add", command=self.add_to_cart).grid(row=0, column=8, padx=10)

        f2 = ttk.LabelFrame(self.frame_pos, text="Cart", padding=10)
        f2.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree_cart = ttk.Treeview(f2, columns=("Item", "Price", "Qty", "Total"), show="headings")
        for col in ("Item", "Price", "Qty", "Total"):
            self.tree_cart.heading(col, text=col)
            self.tree_cart.column(col, anchor="center")
        self.tree_cart.pack(fill="both", expand=True)

        ttk.Button(self.frame_pos, text="✅ Submit Order", command=self.submit_order).pack(pady=10)

    def add_to_cart(self):
        if not self.item_name.get() or self.item_qty.get() <= 0:
            messagebox.showerror("Error", "Enter item details properly")
            return

        total = self.item_price.get() * self.item_qty.get()
        self.cart.append((self.item_name.get(), self.item_price.get(), self.item_qty.get(), total))

        self.tree_cart.insert("", "end", values=(self.item_name.get(),
                                                 self.item_price.get(),
                                                 self.item_qty.get(),
                                                 total))

        self.item_name.set("")
        self.item_price.set(0.0)
        self.item_qty.set(0)

    def submit_order(self):
        if not self.table_no.get() or not self.cart:
            messagebox.showerror("Error", "Table No and cart required")
            return

        for item in self.cart:
            cur.execute("INSERT INTO orders (table_no, item, qty, price, status, date) VALUES (?, ?, ?, ?, ?, ?)",
                        (self.table_no.get(), item[0], item[2], item[1], "Pending",
                         datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()

        messagebox.showinfo("Success", "Order submitted to kitchen")
        self.cart.clear()
        self.tree_cart.delete(*self.tree_cart.get_children())

        self.load_kitchen_orders()
        self.load_cashier_orders()

    # ----------------- Kitchen Screen -----------------
    def build_kitchen_ui(self):
        self.tree_kitchen = ttk.Treeview(self.frame_kitchen, columns=("ID", "Table", "Item", "Qty", "Status"), show="headings")
        for col in ("ID", "Table", "Item", "Qty", "Status"):
            self.tree_kitchen.heading(col, text=col)
            self.tree_kitchen.column(col, anchor="center")
        self.tree_kitchen.pack(fill="both", expand=True, padx=10, pady=10)

        ttk.Button(self.frame_kitchen, text="✅ Mark as Ready", command=self.mark_ready).pack(pady=10)

    def load_kitchen_orders(self):
        self.tree_kitchen.delete(*self.tree_kitchen.get_children())
        cur.execute("SELECT id, table_no, item, qty, status FROM orders WHERE status='Pending'")
        for row in cur.fetchall():
            self.tree_kitchen.insert("", "end", values=row)

    def mark_ready(self):
        selected = self.tree_kitchen.selection()
        if not selected:
            messagebox.showerror("Error", "Select an order")
            return
        order_id = self.tree_kitchen.item(selected[0])["values"][0]
        cur.execute("UPDATE orders SET status='Ready' WHERE id=?", (order_id,))
        conn.commit()
        self.load_kitchen_orders()
        self.load_cashier_orders()

    # ----------------- Cashier Screen -----------------
    def build_cashier_ui(self):
        self.tree_cashier = ttk.Treeview(self.frame_cashier, columns=("ID", "Table", "Item", "Qty", "Price", "Status"), show="headings")
        for col in ("ID", "Table", "Item", "Qty", "Price", "Status"):
            self.tree_cashier.heading(col, text=col)
            self.tree_cashier.column(col, anchor="center")
        self.tree_cashier.pack(fill="both", expand=True, padx=10, pady=10)

        ttk.Button(self.frame_cashier, text="🧾 Generate Bill", command=self.generate_bill).pack(pady=10)

    def load_cashier_orders(self):
        self.tree_cashier.delete(*self.tree_cashier.get_children())
        cur.execute("SELECT id, table_no, item, qty, price, status FROM orders WHERE status='Ready'")
        for row in cur.fetchall():
            self.tree_cashier.insert("", "end", values=row)

    def generate_bill(self):
        selected = self.tree_cashier.selection()
        if not selected:
            messagebox.showerror("Error", "Select an order")
            return

        order_id, table_no, item, qty, price, status = self.tree_cashier.item(selected[0])["values"]
        total = qty * price
        invoice_no = f"BILL{order_id}"

        filename = f"{invoice_no}.pdf"
        c = canvas.Canvas(filename, pagesize=A4)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(200, 800, "Restaurant Bill")

        c.setFont("Helvetica", 12)
        c.drawString(50, 770, f"Invoice No: {invoice_no}")
        c.drawString(50, 750, f"Table No: {table_no}")
        c.drawString(50, 730, f"Date: {datetime.now().strftime('%d-%m-%Y')}")

        c.drawString(50, 700, "Item")
        c.drawString(200, 700, "Qty")
        c.drawString(300, 700, "Price")
        c.drawString(400, 700, "Total")

        c.drawString(50, 680, str(item))
        c.drawString(200, 680, str(qty))
        c.drawString(300, 680, str(price))
        c.drawString(400, 680, str(total))

        c.drawString(300, 650, "Grand Total:")
        c.drawString(400, 650, str(total))

        c.save()
        messagebox.showinfo("Success", f"Bill saved as {filename}")
        webbrowser.open_new(filename)

        cur.execute("UPDATE orders SET status='Paid' WHERE id=?", (order_id,))
        conn.commit()
        self.load_cashier_orders()


# ----------------- Run App -----------------
root = tk.Tk()
app = RestaurantPOS(root)
root.mainloop()
