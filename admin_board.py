"""Admin dashboard for GoCab - handles driver/passenger management and ride monitoring."""
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import database
import re
import os
from datetime import datetime
from reports import generate_user_report, generate_driver_report

# Import validation functions from auth module
from auth import validate_name, validate_phone, validate_email

SIDEBAR_COLOR = "#808080"
MAIN_BG = "#CFAA46" # Gold
HEADER_COLOR = "#E0E0E0"


# report generation is provided by `reports.py` (generate_user_report / generate_driver_report)

class AdminDashboard(tk.Frame):
    def __init__(self, parent, logout_callback):
        super().__init__(parent, bg=MAIN_BG)
        self.logout_callback = logout_callback
        self.current_view = "dashboard"
        
        # Top Header
        self.create_header()
        
        # Sidebar
        self.create_sidebar()
        
        # Main Content
        self.content_frame = tk.Frame(self, bg=MAIN_BG)
        self.content_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        self.create_filters()
        self.create_user_list()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)
        
        try:
            self.logo_img = Image.open("assets/logo.png")
            self.logo_img = self.logo_img.resize((50, 30), Image.Resampling.LANCZOS) # Smaller for header
            self.logo_photo = ImageTk.PhotoImage(self.logo_img)
            tk.Label(header, image=self.logo_photo, bg="white").pack(side="left", padx=10)
        except:
            pass

        tk.Label(header, text="GoCab", font=("Arial", 20, "bold"), bg="white").pack(side="left")
        
        # Admin Profile/Bell placeholder
        tk.Label(header, text="ADMIN", font=("Arial", 14), bg="white").pack(side="right", padx=20)
        tk.Button(header, text="Logout", command=self.logout_callback, bg="#FFcccc").pack(side="right", padx=10)

    def create_sidebar(self):
        sidebar = tk.Frame(self, bg=SIDEBAR_COLOR, width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        buttons = ["Dashboard", "Bookings", "Passengers", "Manage cars", "Manage Drivers", "Add drivers", "Generate Report"]
        
        for btn_text in buttons:
            cmd = self.make_view_handler(btn_text.lower())
            btn = tk.Button(sidebar, text=btn_text, bg=SIDEBAR_COLOR, fg="white", font=("Arial", 12),
                            bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20,
                            command=cmd)
            btn.pack(fill="x", pady=5)
    
    def make_view_handler(self, view_name):
        """Return a callback function for switching views."""
        def handler():
            self.current_view = view_name
            self.refresh_view()
        return handler
    
    def refresh_view(self):
        """Clear content and display the current view."""
        # Clear existing content
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        if self.current_view == "dashboard":
            self.create_filters()
            self.create_user_list()
        elif self.current_view == "bookings":
            self.show_bookings()
        elif self.current_view == "passengers":
            self.show_passengers()
        elif self.current_view == "manage cars":
            self.show_manage_cars()
        elif self.current_view == "manage drivers":
            self.show_manage_drivers()
        elif self.current_view == "add drivers":
            self.show_add_driver_form()
        elif self.current_view == "generate report":
            self.show_generate_reports()

    def create_filters(self):
        filter_frame = tk.Frame(self.content_frame, bg=MAIN_BG)
        filter_frame.pack(fill="x", pady=(0, 20))
        
        tk.Entry(filter_frame, font=("Arial", 12)).pack(side="left", padx=5)
        # Search icon placeholder could go here
        
        tk.Button(filter_frame, text="Status v", font=("Arial", 10)).pack(side="left", padx=10)
        
        tk.Entry(filter_frame, font=("Arial", 12)).pack(side="left", padx=5) # Date search

    def create_user_list(self):
        list_header = tk.Frame(self.content_frame, bg="#E0E0E0", height=40)
        list_header.pack(fill="x")
        
        headers = ["FULL NAME", "RATINGS", "TRIPS COMPLETED", "ACTIVE STATUS"]
        widths = [30, 20, 20, 20]
        
        for i, text in enumerate(headers):
            tk.Label(list_header, text=text, bg="#E0E0E0", font=("Arial", 10, "bold"), width=widths[i]).pack(side="left")

        # Scrollable list container
        self.list_container = tk.Frame(self.content_frame, bg=MAIN_BG)
        self.list_container.pack(fill="both", expand=True)

        self.refresh_users()

    def refresh_users(self):
        # Clear existing
        for widget in self.list_container.winfo_children():
            widget.destroy()
            
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE role = 'driver' OR role = 'passenger'")
            users = cursor.fetchall()
        finally:
            conn.close()
        
        for user in users:
            row = tk.Frame(self.list_container, bg="white", height=50)
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)
            
            # Avatar placeholder
            tk.Label(row, text="👤", font=("Arial", 20), bg="white").pack(side="left", padx=10)
            
            tk.Label(row, text=user['full_name'], bg="white", font=("Arial", 12), width=25, anchor="w").pack(side="left")
            
            # Mock stars
            tk.Label(row, text="⭐⭐⭐⭐⭐", bg="white", fg="gold", width=20).pack(side="left")
            
            tk.Label(row, text="123", bg="white", width=20).pack(side="left") # Mock trips
            
            # Status icon
            tk.Label(row, text="🟢", bg="white", font=("Arial", 16)).pack(side="left", padx=20)

    def show_manage_drivers(self):
        """Display list of drivers with delete/view options."""
        tk.Label(self.content_frame, text="Manage Drivers", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query all drivers from database
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE role = 'driver'")
            drivers = cursor.fetchall()
            
            if not drivers:
                tk.Label(self.content_frame, text="No drivers found.", bg=MAIN_BG).pack(anchor="w")
            else:
                # Display each driver as a row with delete button
                for driver in drivers:
                    row = tk.Frame(self.content_frame, bg="white", height=60)
                    row.pack(fill="x", pady=5)
                    row.pack_propagate(False)
                    
                    tk.Label(row, text=f"👤 {driver['full_name']} ({driver['username']})", bg="white", font=("Arial", 11)).pack(side="left", padx=10, pady=5, anchor="w")
                    tk.Label(row, text=driver['phone'] or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    tk.Label(row, text=driver['email'] or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    # Car details
                    tk.Label(row, text=driver.get('car_model') or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    tk.Label(row, text=driver.get('car_number') or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    
                    btn_del = tk.Button(row, text="Remove", bg="#ff6b6b", fg="white", font=("Arial", 10),
                                       command=lambda d_id=driver['id']: self.delete_driver(d_id))
                    btn_del.pack(side="right", padx=10, pady=5)
        finally:
            conn.close()

    def delete_driver(self, driver_id):
        """Delete a driver from the system after confirmation."""
        if messagebox.askyesno("Confirm", "Are you sure you want to remove this driver?"):
            conn = database.get_db_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM users WHERE id = ? AND role = 'driver'", (driver_id,))
                conn.commit()
                messagebox.showinfo("Success", "Driver removed successfully.")
                self.refresh_view()
            finally:
                conn.close()

    def show_add_driver_form(self):
        """Display form to add a new driver with hashed password."""
        tk.Label(self.content_frame, text="Add New Driver", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        form_frame = tk.Frame(self.content_frame, bg=MAIN_BG)
        form_frame.pack(fill="x", padx=20, pady=20)
        
        # Create input fields
        tk.Label(form_frame, text="Full Name:", bg=MAIN_BG).pack(anchor="w")
        entry_name = tk.Entry(form_frame, font=("Arial", 11), width=40)
        entry_name.pack(anchor="w", pady=(0, 10))
        
        tk.Label(form_frame, text="Phone:", bg=MAIN_BG).pack(anchor="w")
        entry_phone = tk.Entry(form_frame, font=("Arial", 11), width=40)
        entry_phone.pack(anchor="w", pady=(0, 10))
        
        tk.Label(form_frame, text="Email:", bg=MAIN_BG).pack(anchor="w")
        entry_email = tk.Entry(form_frame, font=("Arial", 11), width=40)
        entry_email.pack(anchor="w", pady=(0, 10))
        
        tk.Label(form_frame, text="Password:", bg=MAIN_BG).pack(anchor="w")
        entry_pass = tk.Entry(form_frame, font=("Arial", 11), width=40, show="*")
        entry_pass.pack(anchor="w", pady=(0, 20))
        
        tk.Label(form_frame, text="Car Model:", bg=MAIN_BG).pack(anchor="w")
        entry_car_model = tk.Entry(form_frame, font=("Arial", 11), width=40)
        entry_car_model.pack(anchor="w", pady=(0, 10))

        tk.Label(form_frame, text="Car Number:", bg=MAIN_BG).pack(anchor="w")
        entry_car_number = tk.Entry(form_frame, font=("Arial", 11), width=40)
        entry_car_number.pack(anchor="w", pady=(0, 20))
        
        def submit_driver():
            """Submit new driver form with validation and bcrypt hashing."""
            name = entry_name.get()
            phone = entry_phone.get()
            email = entry_email.get()
            password = entry_pass.get()
            car_model = entry_car_model.get()
            car_number = entry_car_number.get()
            
            # Validate required fields
            if not name or not phone or not password:
                messagebox.showerror("Error", "Please fill all required fields.")
                return

            # Car details required for drivers
            if not car_model or not car_number:
                messagebox.showerror("Error", "Please provide car model and car number for the driver.")
                return
            
            # Validate name format
            is_valid, error_msg = validate_name(name)
            if not is_valid:
                messagebox.showerror("Invalid Name", error_msg)
                return
            
            # Validate phone number format
            is_valid, error_msg = validate_phone(phone)
            if not is_valid:
                messagebox.showerror("Invalid Phone", error_msg)
                return
            
            # Validate email format (if provided)
            is_valid, error_msg = validate_email(email)
            if not is_valid:
                messagebox.showerror("Invalid Email", error_msg)
                return
            
            try:
                import bcrypt
                # Hash password using bcrypt for security
                hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                conn = database.get_db_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO users (full_name, username, password, email, phone, car_model, car_number, role) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                   (name, name, hashed, email, phone, car_model, car_number, 'driver'))
                    conn.commit()
                    driver_id = cursor.lastrowid
                    messagebox.showinfo("Success", f"Driver '{name}' added successfully!")
                    # Generate admin report for this newly registered driver
                    try:
                        report_path = generate_driver_report(driver_id, name, name, email, phone, car_model, car_number)
                        messagebox.showinfo("Report Generated", f"Driver report saved to:\n{report_path}")
                    except Exception as rep_err:
                        # Non-fatal: notify admin but continue
                        messagebox.showwarning("Report Error", f"Driver added but report generation failed: {rep_err}")
                    # Clear form
                    entry_name.delete(0, tk.END)
                    entry_phone.delete(0, tk.END)
                    entry_email.delete(0, tk.END)
                    entry_pass.delete(0, tk.END)
                    self.refresh_view()
                finally:
                    conn.close()
            except Exception as e:
                messagebox.showerror("Error", str(e))
        
        tk.Button(form_frame, text="Add Driver", bg="orange", font=("Arial", 12), command=submit_driver).pack(anchor="w", pady=10)

    def show_passengers(self):
        """Display list of all passenger accounts."""
        tk.Label(self.content_frame, text="Passengers", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query all passengers from database
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE role = 'passenger'")
            passengers = cursor.fetchall()
        finally:
            conn.close()

    def show_manage_cars(self):
        """Display list of drivers and their car details, with report actions."""
        tk.Label(self.content_frame, text="Manage Cars", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)

        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE role = 'driver'")
            drivers = cursor.fetchall()
        finally:
            conn.close()

        if not drivers:
            tk.Label(self.content_frame, text="No drivers found.", bg=MAIN_BG).pack(anchor="w")
            return

        for driver in drivers:
            row = tk.Frame(self.content_frame, bg="white", height=60)
            row.pack(fill="x", pady=5)
            row.pack_propagate(False)

            car_model = driver['car_model'] if 'car_model' in driver.keys() and driver['car_model'] else 'N/A'
            car_number = driver['car_number'] if 'car_number' in driver.keys() and driver['car_number'] else 'N/A'
            # Show driver name with car details inline
            label_text = f"👤 {driver['full_name']} ({driver['username']}) — {car_model} / {car_number}"
            tk.Label(row, text=label_text, bg="white", font=("Arial", 11)).pack(side="left", padx=10, pady=6, anchor="w")

            # Find latest existing report for this driver
            reports_dir = os.path.join("assets", "reports")
            report_file = None
            if os.path.exists(reports_dir):
                matches = [f for f in os.listdir(reports_dir) if f.startswith(f"driver_{driver['id']}_") and f.lower().endswith('.txt')]
                if matches:
                    # pick most recent
                    matches.sort(key=lambda fn: os.path.getmtime(os.path.join(reports_dir, fn)), reverse=True)
                    report_file = os.path.join(reports_dir, matches[0])

            def make_open(rpath, drv):
                def _open():
                    if rpath and os.path.exists(rpath):
                        try:
                            os.startfile(rpath)
                        except Exception as e:
                            messagebox.showerror("Error", f"Unable to open report: {e}")
                    else:
                        # Generate report then open
                        try:
                            p = generate_driver_report(drv['id'], drv['full_name'], drv['username'], drv['email'] if 'email' in drv.keys() else None, drv['phone'] if 'phone' in drv.keys() else None, drv['car_model'] if 'car_model' in drv.keys() else None, drv['car_number'] if 'car_number' in drv.keys() else None)
                            os.startfile(p)
                        except Exception as e:
                            messagebox.showerror("Error", f"Unable to generate/open report: {e}")
                return _open

            def make_regen(drv):
                def _regen():
                    try:
                        p = generate_driver_report(drv['id'], drv['full_name'], drv['username'], drv['email'] if 'email' in drv.keys() else None, drv['phone'] if 'phone' in drv.keys() else None, drv['car_model'] if 'car_model' in drv.keys() else None, drv['car_number'] if 'car_number' in drv.keys() else None)
                        messagebox.showinfo("Regenerated", f"Report regenerated:\n{p}")
                        self.refresh_view()
                    except Exception as e:
                        messagebox.showerror("Error", str(e))
                return _regen

            tk.Button(row, text="View Report", command=make_open(report_file, driver), bg="#d0f0d0").pack(side="right", padx=6, pady=6)
            tk.Button(row, text="Regenerate", command=make_regen(driver), bg="#d0d0ff").pack(side="right", padx=6, pady=6)
        
        if not passengers:
            tk.Label(self.content_frame, text="No passengers found.", bg=MAIN_BG).pack(anchor="w")
        else:
            # Display each passenger as a row
            for passenger in passengers:
                    row = tk.Frame(self.content_frame, bg="white", height=60)
                    row.pack(fill="x", pady=5)
                    row.pack_propagate(False)
                    
                    tk.Label(row, text=f"👤 {passenger['full_name']} ({passenger['username']})", bg="white", font=("Arial", 11)).pack(side="left", padx=10, pady=5, anchor="w")
                    tk.Label(row, text=passenger['phone'] or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    tk.Label(row, text=passenger['email'] or "N/A", bg="white", font=("Arial", 10)).pack(side="left", padx=10)

    def show_bookings(self):
        """Display list of all bookings (rides) with passenger, driver, and status info."""
        tk.Label(self.content_frame, text="Bookings", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query all rides with passenger and driver info
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.id, r.source, r.destination, r.status, r.cost, 
                       p.full_name as passenger, d.full_name as driver
                FROM rides r
                LEFT JOIN users p ON r.passenger_id = p.id
                LEFT JOIN users d ON r.driver_id = d.id
            """)
            rides = cursor.fetchall()
            
            if not rides:
                tk.Label(self.content_frame, text="No bookings found.", bg=MAIN_BG).pack(anchor="w")
            else:
                # Display each ride with details
                for ride in rides:
                    row = tk.Frame(self.content_frame, bg="white", height=70)
                    row.pack(fill="x", pady=5)
                    row.pack_propagate(False)
                    
                    passenger = ride['passenger'] or "Unknown"
                    driver = ride['driver'] or "Unassigned"
                    status = ride['status']
                    
                    tk.Label(row, text=f"{ride['source']} → {ride['destination']}", bg="white", font=("Arial", 11, "bold")).pack(side="left", padx=10, pady=5, anchor="w")
                    tk.Label(row, text=f"Pass: {passenger} | Driver: {driver}", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    tk.Label(row, text=f"Status: {status} | Cost: ${ride['cost']}", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
        finally:
            conn.close()

    def show_generate_reports(self):
        """List existing registration reports and provide actions to open, delete, or regenerate them."""
        tk.Label(self.content_frame, text="Reports", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)

        reports_dir = os.path.join("assets", "reports")
        if not os.path.exists(reports_dir):
            tk.Label(self.content_frame, text="No reports found.", bg=MAIN_BG).pack(anchor="w")
            return

        files = [f for f in os.listdir(reports_dir) if os.path.isfile(os.path.join(reports_dir, f))]
        if not files:
            tk.Label(self.content_frame, text="No reports found.", bg=MAIN_BG).pack(anchor="w")
            return

        # Sort by modified time desc
        files.sort(key=lambda fn: os.path.getmtime(os.path.join(reports_dir, fn)), reverse=True)

        for fname in files:
            full_path = os.path.join(reports_dir, fname)
            row = tk.Frame(self.content_frame, bg="white", height=50)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)

            # Filename and timestamp
            mtime = os.path.getmtime(full_path)
            tstr = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
            tk.Label(row, text=fname, bg="white", font=("Arial", 10), anchor="w").pack(side="left", padx=10)
            tk.Label(row, text=tstr, bg="white", font=("Arial", 9), width=20).pack(side="left")

            def make_open(p):
                return lambda: os.startfile(p)

            def make_delete(p):
                def _del():
                    if messagebox.askyesno("Delete", f"Delete report {os.path.basename(p)}?"):
                        try:
                            os.remove(p)
                            messagebox.showinfo("Deleted", "Report deleted.")
                            self.refresh_view()
                        except Exception as e:
                            messagebox.showerror("Error", str(e))
                return _del

            def make_regen(pname):
                def _regen():
                    # Parse filename format: <role>_<id>_... .txt
                    parts = pname.split('_')
                    if len(parts) < 2:
                        messagebox.showerror("Cannot Regenerate", "Filename format invalid")
                        return
                    try:
                        role = parts[0]
                        user_id = int(parts[1])
                    except Exception:
                        messagebox.showerror("Cannot Regenerate", "Filename format invalid")
                        return

                    # Lookup user in DB
                    conn = database.get_db_connection()
                    try:
                        cursor = conn.cursor()
                        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                        user = cursor.fetchone()
                    finally:
                        conn.close()

                    if not user:
                        messagebox.showerror("Not Found", "User record not found")
                        return

                    try:
                        report_path = generate_user_report(user['id'], user['full_name'], user['username'], user['email'] if 'email' in user.keys() else None, user['phone'] if 'phone' in user.keys() else None, user['role'], user['car_model'] if 'car_model' in user.keys() else None, user['car_number'] if 'car_number' in user.keys() else None)
                        messagebox.showinfo("Regenerated", f"Report regenerated:\n{report_path}")
                        self.refresh_view()
                    except Exception as e:
                        messagebox.showerror("Error", str(e))

                return _regen

            tk.Button(row, text="Open", command=make_open(full_path), bg="#d0f0d0").pack(side="right", padx=6, pady=6)
            tk.Button(row, text="Delete", command=make_delete(full_path), bg="#ffd0d0").pack(side="right", padx=6, pady=6)
            tk.Button(row, text="Regenerate", command=make_regen(fname), bg="#d0d0ff").pack(side="right", padx=6, pady=6)

