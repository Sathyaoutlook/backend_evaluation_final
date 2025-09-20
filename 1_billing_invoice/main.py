import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import os
import webbrowser
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

conn = sqlite3.connect("billing.db")
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no TEXT,
    customer_name TEXT,
    product TEXT,
    qty INTEGER,
    price REAL,
    gst REAL,
    total REAL,
    date TEXT
)
""")
conn.commit()

class BillingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🧾 Billing & Invoice Management System")
        self.root.geometry("950x650")
        self.root.configure(bg="#f0f4f7")

        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", font=("Arial", 11), background="#f0f4f7")
        style.configure("TButton", font=("Arial", 11, "bold"), padding=6)
        style.configure("Treeview.Heading", font=("Arial", 11, "bold"))
        style.map("TButton", background=[("active", "#4caf50")], foreground=[("active", "white")])

        
        self.customer_name = tk.StringVar()
        self.product_name = tk.StringVar()
        self.product_price = tk.DoubleVar()
        self.product_qty = tk.IntVar()
        self.gst_percent = tk.DoubleVar(value=18.0)
        self.invoice_no = f"INV{datetime.now().strftime('%Y%m%d%H%M%S')}"

        self.cart = []

        
        header = tk.Label(root, text="🧾 Billing & Invoice Management", font=("Arial", 18, "bold"), bg="#283593", fg="white", pady=10)
        header.pack(fill="x")

        frame1 = ttk.LabelFrame(root, text="Customer Details", padding=10)
        frame1.pack(fill="x", padx=15, pady=10)

        ttk.Label(frame1, text="Customer Name:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ttk.Entry(frame1, textvariable=self.customer_name, width=30).grid(row=0, column=1, padx=5, pady=5)

        frame2 = ttk.LabelFrame(root, text="Add Product", padding=10)
        frame2.pack(fill="x", padx=15, pady=10)

        ttk.Label(frame2, text="Product:").grid(row=0, column=0, padx=5, pady=5)
        ttk.Entry(frame2, textvariable=self.product_name, width=20).grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame2, text="Price:").grid(row=0, column=2, padx=5, pady=5)
        ttk.Entry(frame2, textvariable=self.product_price, width=10).grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(frame2, text="Quantity:").grid(row=0, column=4, padx=5, pady=5)
        ttk.Entry(frame2, textvariable=self.product_qty, width=10).grid(row=0, column=5, padx=5, pady=5)

        ttk.Label(frame2, text="GST %:").grid(row=0, column=6, padx=5, pady=5)
        ttk.Entry(frame2, textvariable=self.gst_percent, width=10).grid(row=0, column=7, padx=5, pady=5)

        ttk.Button(frame2, text="➕ Add to Cart", command=self.add_to_cart).grid(row=0, column=8, padx=15)

        frame3 = ttk.LabelFrame(root, text="Invoice Items", padding=10)
        frame3.pack(fill="both", expand=True, padx=15, pady=10)

        self.tree = ttk.Treeview(frame3, columns=("Product", "Price", "Qty", "GST", "Total"), show="headings", height=12)
        for col in ("Product", "Price", "Qty", "GST", "Total"):
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=120)
        self.tree.pack(fill="both", expand=True)

        
        self.tree.tag_configure("odd", background="#e3f2fd")
        self.tree.tag_configure("even", background="#ffffff")

        frame4 = tk.Frame(root, bg="#f0f4f7")
        frame4.pack(fill="x", pady=15)

        ttk.Button(frame4, text="📝 Generate Invoice", command=self.generate_invoice).pack(side="left", padx=20)
        ttk.Button(frame4, text="📅 Daily Report", command=self.daily_report).pack(side="left", padx=20)
        ttk.Button(frame4, text="📊 Monthly Report", command=self.monthly_report).pack(side="left", padx=20)

    
    def add_to_cart(self):
        if not self.product_name.get() or self.product_qty.get() <= 0:
            messagebox.showerror("Error", "Enter product details properly")
            return

        total = (self.product_price.get() * self.product_qty.get())
        gst_amount = total * (self.gst_percent.get() / 100)
        grand_total = total + gst_amount

        self.cart.append((self.product_name.get(), self.product_price.get(),
                          self.product_qty.get(), gst_amount, grand_total))

        
        row_tag = "even" if len(self.cart) % 2 == 0 else "odd"

        self.tree.insert("", "end", values=(self.product_name.get(),
                                            self.product_price.get(),
                                            self.product_qty.get(),
                                            f"{gst_amount:.2f}", f"{grand_total:.2f}"), tags=(row_tag,))

        cur.execute("INSERT INTO sales (invoice_no, customer_name, product, qty, price, gst, total, date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (self.invoice_no, self.customer_name.get(), self.product_name.get(),
                     self.product_qty.get(), self.product_price.get(),
                     gst_amount, grand_total, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()

        self.product_name.set("")
        self.product_price.set(0.0)
        self.product_qty.set(0)

    
    def generate_invoice(self):
        if not self.cart:
            messagebox.showerror("Error", "Cart is empty!")
            return

        filename = f"{self.invoice_no}.pdf"
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4

        c.setFont("Helvetica-Bold", 16)
        c.drawString(200, 800, "INVOICE")

        c.setFont("Helvetica", 12)
        c.drawString(50, 770, f"Invoice No: {self.invoice_no}")
        c.drawString(50, 750, f"Customer: {self.customer_name.get()}")
        c.drawString(50, 730, f"Date: {datetime.now().strftime('%d-%m-%Y')}")

        c.drawString(50, 700, "Product")
        c.drawString(200, 700, "Price")
        c.drawString(300, 700, "Qty")
        c.drawString(400, 700, "GST")
        c.drawString(500, 700, "Total")

        y = 680
        for item in self.cart:
            c.drawString(50, y, str(item[0]))
            c.drawString(200, y, str(item[1]))
            c.drawString(300, y, str(item[2]))
            c.drawString(400, y, f"{item[3]:.2f}")
            c.drawString(500, y, f"{item[4]:.2f}")
            y -= 20

        total_amount = sum(i[4] for i in self.cart)
        c.drawString(400, y - 20, "Grand Total:")
        c.drawString(500, y - 20, f"{total_amount:.2f}")

        c.save()
        messagebox.showinfo("Success", f"Invoice saved as {filename}")
        webbrowser.open_new(filename)

    
    def daily_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        cur.execute("SELECT SUM(total) FROM sales WHERE date=?", (today,))
        total = cur.fetchone()[0] or 0
        messagebox.showinfo("Daily Report", f"Total Sales Today ({today}): {total:.2f}")

    def monthly_report(self):
        month = datetime.now().strftime("%Y-%m")
        cur.execute("SELECT SUM(total) FROM sales WHERE date LIKE ?", (f"{month}%",))
        total = cur.fetchone()[0] or 0
        messagebox.showinfo("Monthly Report", f"Total Sales in {month}: {total:.2f}")


    
root = tk.Tk()
app = BillingApp(root)
root.mainloop()
