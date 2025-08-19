import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import sqlite3
import os
import sys

class OrderTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("Order Tracking System")
        self.root.geometry("1200x700")
        self.root.configure(bg="#f0f2f5")
        
        # Configure application icon
        try:
            self.root.iconbitmap("order_icon.ico")
        except:
            pass  # Continue without icon if file not found
        
        # Database setup
        self.db_connection = sqlite3.connect("orders.db")
        self.create_table()
        
        # Setup UI
        self.setup_ui()
        
        # Load initial data
        self.load_orders()
        
        # Check deadlines on startup
        self.check_deadlines()
        
        # Schedule periodic deadline checks
        self.root.after(60000, self.periodic_check)  # Check every minute
        
    def create_table(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number TEXT NOT NULL,
                description TEXT NOT NULL,
                customer TEXT NOT NULL,
                deadline DATE NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.db_connection.commit()
    
    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=80)
        header_frame.pack(fill="x", padx=0, pady=0)
        
        title_label = tk.Label(header_frame, text="ORDER TRACKING SYSTEM", 
                              font=("Arial", 20, "bold"), fg="white", bg="#2c3e50")
        title_label.pack(pady=20)
        
        # Stats bar
        stats_frame = tk.Frame(self.root, bg="white", height=80)
        stats_frame.pack(fill="x", padx=20, pady=(10, 5))
        
        stats = [
            ("Total Orders", "total", "#3498db"),
            ("Pending", "pending", "#3498db"),
            ("Completed", "completed", "#27ae60"),
            ("Approaching", "approaching", "#f39c12"),
            ("Due Today", "due_today", "#e67e22"),
            ("Overdue", "overdue", "#e74c3c")
        ]
        
        self.stats_vars = {}
        for i, (title, key, color) in enumerate(stats):
            stat_frame = tk.Frame(stats_frame, bg=color, bd=0, highlightthickness=0)
            stat_frame.grid(row=0, column=i, padx=5, pady=10, sticky="nsew")
            stats_frame.columnconfigure(i, weight=1)
            
            title_label = tk.Label(stat_frame, text=title, font=("Arial", 10, "bold"), 
                                  fg="white", bg=color)
            title_label.pack(pady=(5, 0))
            
            value_label = tk.Label(stat_frame, text="0", font=("Arial", 14, "bold"), 
                                  fg="white", bg=color)
            value_label.pack(pady=(0, 5))
            
            self.stats_vars[key] = value_label
        
        # Search and filter area
        control_frame = tk.Frame(self.root, bg="#f0f2f5")
        control_frame.pack(fill="x", padx=20, pady=10)
        
        # Search
        search_frame = tk.Frame(control_frame, bg="#f0f2f5")
        search_frame.pack(side="left", fill="x", expand=True)
        
        tk.Label(search_frame, text="Search:", bg="#f0f2f5", font=("Arial", 10)).pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.load_orders())
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        
        # Filter
        filter_frame = tk.Frame(control_frame, bg="#f0f2f5")
        filter_frame.pack(side="left", fill="x", expand=True)
        
        tk.Label(filter_frame, text="Filter:", bg="#f0f2f5", font=("Arial", 10)).pack(side="left", padx=(0, 5))
        self.filter_var = tk.StringVar()
        self.filter_var.set("All Orders")
        filter_combo = ttk.Combobox(filter_frame, textvariable=self.filter_var, width=15, state="readonly")
        filter_combo["values"] = ("All Orders", "Pending", "Approaching", "Due Today", "Overdue", "Completed")
        filter_combo.bind("<<ComboboxSelected>>", lambda event: self.load_orders())
        filter_combo.pack(side="left", padx=5)
        
        # Add button
        add_button = tk.Button(control_frame, text="+ Add New Order", command=self.add_order_dialog,
                              bg="#27ae60", fg="white", font=("Arial", 10, "bold"), padx=10)
        add_button.pack(side="right", padx=10)
        
        # Orders table
        table_frame = tk.Frame(self.root, bg="#f0f2f5")
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Create Treeview with scrollbars
        tree_scroll_y = ttk.Scrollbar(table_frame, orient="vertical")
        tree_scroll_x = ttk.Scrollbar(table_frame, orient="horizontal")
        
        self.tree = ttk.Treeview(
            table_frame,
            columns=("id", "order_number", "description", "customer", "deadline", "status", "days_remaining"),
            show="headings",
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            selectmode="browse"
        )
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        # Configure columns
        columns = [
            ("id", "ID", 50),
            ("order_number", "Order #", 150),
            ("description", "Description", 250),
            ("customer", "Customer", 150),
            ("deadline", "Deadline", 120),
            ("status", "Status", 150),
            ("days_remaining", "Days Remaining", 120)
        ]
        
        for col_id, heading, width in columns:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor="center")
        
        # Hide the ID column
        self.tree.column("id", width=0, stretch=tk.NO)
        self.tree.heading("id", text="")
        
        # Set up tags for row coloring
        self.tree.tag_configure("completed", background="#d4f8d4")
        self.tree.tag_configure("pending", background="#d6eaff")
        self.tree.tag_configure("approaching", background="#fff9d7")
        self.tree.tag_configure("due_today", background="#ffe6cc")
        self.tree.tag_configure("overdue", background="#ffd6d6")
        
        # Place tree and scrollbars
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll_y.grid(row=0, column=1, sticky="ns")
        tree_scroll_x.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Action buttons frame
        action_frame = tk.Frame(table_frame, bg="#f0f2f5")
        action_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        
        self.complete_button = tk.Button(
            action_frame, text="Mark as Completed", command=self.mark_completed,
            bg="#27ae60", fg="white", font=("Arial", 10), state=tk.DISABLED
        )
        self.complete_button.pack(side="left", padx=5)
        
        self.edit_button = tk.Button(
            action_frame, text="Edit Order", command=self.edit_order,
            bg="#3498db", fg="white", font=("Arial", 10), state=tk.DISABLED
        )
        self.edit_button.pack(side="left", padx=5)
        
        self.delete_button = tk.Button(
            action_frame, text="Delete Order", command=self.delete_order,
            bg="#e74c3c", fg="white", font=("Arial", 10), state=tk.DISABLED
        )
        self.delete_button.pack(side="left", padx=5)
        
        # Bind tree selection
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, 
                            anchor=tk.W, bg="#2c3e50", fg="white", font=("Arial", 10))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def calculate_stats(self):
        stats = {
            "total": 0,
            "pending": 0,
            "completed": 0,
            "approaching": 0,
            "due_today": 0,
            "overdue": 0
        }
        
        today = datetime.now().date()
        
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT deadline, status FROM orders")
        orders = cursor.fetchall()
        
        for deadline_str, status in orders:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()
            days_remaining = (deadline - today).days
            
            stats["total"] += 1
            if status == "Completed":
                stats["completed"] += 1
            else:
                stats["pending"] += 1
                if days_remaining < 0:
                    stats["overdue"] += 1
                elif days_remaining == 0:
                    stats["due_today"] += 1
                elif days_remaining <= 3:  # Approaching deadline (within 3 days)
                    stats["approaching"] += 1
        
        # Update stats display
        for key, value in stats.items():
            self.stats_vars[key].config(text=str(value))
        
        # Update status bar
        if stats["overdue"] > 0:
            self.status_var.set(f"Warning: {stats['overdue']} overdue orders!")
        elif stats["due_today"] > 0:
            self.status_var.set(f"Alert: {stats['due_today']} orders due today!")
        elif stats["approaching"] > 0:
            self.status_var.set(f"Notice: {stats['approaching']} orders approaching deadline")
        else:
            self.status_var.set(f"All orders are on track. Total orders: {stats['total']}")
    
    def load_orders(self):
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get search and filter values
        search_term = self.search_var.get().lower()
        filter_value = self.filter_var.get()
        
        # Build query
        query = "SELECT id, order_number, description, customer, deadline, status FROM orders"
        conditions = []
        params = []
        
        if filter_value != "All Orders":
            if filter_value == "Pending":
                conditions.append("status = 'Pending'")
            elif filter_value == "Completed":
                conditions.append("status = 'Completed'")
            elif filter_value == "Approaching":
                # Orders that are not completed and due in 1-3 days
                conditions.append("status = 'Pending' AND deadline BETWEEN date('now') AND date('now', '+3 days')")
            elif filter_value == "Due Today":
                conditions.append("status = 'Pending' AND deadline = date('now')")
            elif filter_value == "Overdue":
                conditions.append("status = 'Pending' AND deadline < date('now')")
        
        if search_term:
            conditions.append("(LOWER(order_number) LIKE ? OR LOWER(description) LIKE ? OR LOWER(customer) LIKE ?)")
            params.extend([f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"])
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY deadline"
        
        cursor = self.db_connection.cursor()
        cursor.execute(query, params)
        orders = cursor.fetchall()
        
        today = datetime.now().date()
        
        for order in orders:
            order_id, order_number, description, customer, deadline, status = order
            deadline_date = datetime.strptime(deadline, "%Y-%m-%d").date()
            days_remaining = (deadline_date - today).days
            
            # Determine status tag
            tag = "pending"
            if status == "Completed":
                tag = "completed"
            else:
                if days_remaining < 0:
                    status = "Overdue"
                    tag = "overdue"
                elif days_remaining == 0:
                    status = "Due Today"
                    tag = "due_today"
                elif days_remaining <= 3:
                    status = "Approaching"
                    tag = "approaching"
            
            # Insert into treeview
            self.tree.insert("", "end", values=(
                order_id,
                order_number,
                description,
                customer,
                deadline,
                status,
                days_remaining if status != "Completed" else "N/A"
            ), tags=(tag,))
        
        # Update statistics
        self.calculate_stats()
    
    def on_tree_select(self, event):
        selected = self.tree.selection()
        if selected:
            self.complete_button.config(state=tk.NORMAL)
            self.edit_button.config(state=tk.NORMAL)
            self.delete_button.config(state=tk.NORMAL)
        else:
            self.complete_button.config(state=tk.DISABLED)
            self.edit_button.config(state=tk.DISABLED)
            self.delete_button.config(state=tk.DISABLED)
    
    def add_order_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Order")
        dialog.geometry("400x300")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg="#f0f2f5")
        
        # Center the dialog
        self.center_window(dialog)
        
        # Form elements
        tk.Label(dialog, text="Order Number:", bg="#f0f2f5", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        order_num_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        order_num_entry.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        order_num_entry.focus_set()
        
        tk.Label(dialog, text="Description:", bg="#f0f2f5", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        desc_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        desc_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(dialog, text="Customer:", bg="#f0f2f5", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        customer_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        customer_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(dialog, text="Deadline:", bg="#f0f2f5", font=("Arial", 10)).grid(row=3, column=0, padx=10, pady=10, sticky="e")
        deadline_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        deadline_entry.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        deadline_entry.insert(0, (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"))
        
        # Button frame
        button_frame = tk.Frame(dialog, bg="#f0f2f5")
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        def save_order():
            order_data = {
                "order_number": order_num_entry.get().strip(),
                "description": desc_entry.get().strip(),
                "customer": customer_entry.get().strip(),
                "deadline": deadline_entry.get().strip()
            }
            
            if not all(order_data.values()):
                messagebox.showwarning("Warning", "Please fill in all fields", parent=dialog)
                return
            
            # Validate date format
            try:
                datetime.strptime(order_data["deadline"], "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Warning", "Invalid date format. Please use YYYY-MM-DD", parent=dialog)
                return
            
            cursor = self.db_connection.cursor()
            cursor.execute("""
                INSERT INTO orders (order_number, description, customer, deadline)
                VALUES (?, ?, ?, ?)
            """, (order_data["order_number"], order_data["description"], 
                  order_data["customer"], order_data["deadline"]))
            self.db_connection.commit()
            
            dialog.destroy()
            self.load_orders()
            messagebox.showinfo("Success", "Order added successfully!")
        
        save_button = tk.Button(button_frame, text="Save Order", command=save_order,
                              bg="#27ae60", fg="white", font=("Arial", 10, "bold"), padx=10)
        save_button.pack(side="left", padx=10)
        
        cancel_button = tk.Button(button_frame, text="Cancel", command=dialog.destroy,
                                bg="#e74c3c", fg="white", font=("Arial", 10), padx=10)
        cancel_button.pack(side="left", padx=10)
    
    def mark_completed(self):
        selected = self.tree.selection()
        if not selected:
            return
        
        order_id = self.tree.item(selected[0], "values")[0]
        
        cursor = self.db_connection.cursor()
        cursor.execute("UPDATE orders SET status = 'Completed' WHERE id = ?", (order_id,))
        self.db_connection.commit()
        
        self.load_orders()
        messagebox.showinfo("Success", "Order marked as completed!")
    
    def edit_order(self):
        selected = self.tree.selection()
        if not selected:
            return
        
        order_id = self.tree.item(selected[0], "values")[0]
        
        # Fetch current order details
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        order = cursor.fetchone()
        
        if not order:
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Order")
        dialog.geometry("400x300")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg="#f0f2f5")
        
        # Center the dialog
        self.center_window(dialog)
        
        # Form elements
        tk.Label(dialog, text="Order Number:", bg="#f0f2f5", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        order_num_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        order_num_entry.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        order_num_entry.insert(0, order[1])
        order_num_entry.focus_set()
        
        tk.Label(dialog, text="Description:", bg="#f0f2f5", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        desc_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        desc_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        desc_entry.insert(0, order[2])
        
        tk.Label(dialog, text="Customer:", bg="#f0f2f5", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        customer_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        customer_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        customer_entry.insert(0, order[3])
        
        tk.Label(dialog, text="Deadline:", bg="#f0f2f5", font=("Arial", 10)).grid(row=3, column=0, padx=10, pady=10, sticky="e")
        deadline_entry = tk.Entry(dialog, width=30, font=("Arial", 10))
        deadline_entry.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        deadline_entry.insert(0, order[4])
        
        # Button frame
        button_frame = tk.Frame(dialog, bg="#f0f2f5")
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        def update_order():
            order_data = {
                "order_number": order_num_entry.get().strip(),
                "description": desc_entry.get().strip(),
                "customer": customer_entry.get().strip(),
                "deadline": deadline_entry.get().strip()
            }
            
            if not all(order_data.values()):
                messagebox.showwarning("Warning", "Please fill in all fields", parent=dialog)
                return
            
            # Validate date format
            try:
                datetime.strptime(order_data["deadline"], "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Warning", "Invalid date format. Please use YYYY-MM-DD", parent=dialog)
                return
            
            cursor.execute("""
                UPDATE orders 
                SET order_number = ?, description = ?, customer = ?, deadline = ?
                WHERE id = ?
            """, (order_data["order_number"], order_data["description"], 
                  order_data["customer"], order_data["deadline"], order_id))
            self.db_connection.commit()
            
            dialog.destroy()
            self.load_orders()
            messagebox.showinfo("Success", "Order updated successfully!")
        
        save_button = tk.Button(button_frame, text="Update Order", command=update_order,
                              bg="#3498db", fg="white", font=("Arial", 10, "bold"), padx=10)
        save_button.pack(side="left", padx=10)
        
        cancel_button = tk.Button(button_frame, text="Cancel", command=dialog.destroy,
                                bg="#e74c3c", fg="white", font=("Arial", 10), padx=10)
        cancel_button.pack(side="left", padx=10)
    
    def delete_order(self):
        selected = self.tree.selection()
        if not selected:
            return
        
        order_id = self.tree.item(selected[0], "values")[0]
        order_number = self.tree.item(selected[0], "values")[1]
        
        if messagebox.askyesno("Confirm Delete", 
                              f"Are you sure you want to delete order {order_number}?",
                              parent=self.root):
            cursor = self.db_connection.cursor()
            cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            self.db_connection.commit()
            
            self.load_orders()
            messagebox.showinfo("Success", "Order deleted successfully!")
    
    def check_deadlines(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT id, order_number, deadline 
            FROM orders 
            WHERE status = 'Pending' AND deadline <= date('now', '+1 day')
        """)
        urgent_orders = cursor.fetchall()
        
        if urgent_orders:
            today = datetime.now().date()
            messages = []
            
            for order_id, order_number, deadline_str in urgent_orders:
                deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()
                days_remaining = (deadline - today).days
                
                if days_remaining < 0:
                    messages.append(f"Order {order_number} is OVERDUE by {-days_remaining} days!")
                elif days_remaining == 0:
                    messages.append(f"Order {order_number} is DUE TODAY!")
                else:  # days_remaining == 1
                    messages.append(f"Order {order_number} is due tomorrow!")
            
            if messages:
                alert_msg = "\n".join(messages)
                messagebox.showwarning(
                    "Deadline Alert", 
                    f"Urgent deadlines approaching:\n\n{alert_msg}",
                    parent=self.root
                )
    
    def periodic_check(self):
        self.check_deadlines()
        self.root.after(60000, self.periodic_check)  # Schedule next check
    
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f"{width}x{height}+{x}+{y}")

if __name__ == "__main__":
    root = tk.Tk()
    app = OrderTracker(root)
    root.mainloop()