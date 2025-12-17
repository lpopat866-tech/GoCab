"""Passenger dashboard for GoCab - handles ride booking and history viewing."""
import tkinter as tk
from tkinter import messagebox, simpledialog
from PIL import Image, ImageTk
from datetime import datetime, timedelta
import database

SIDEBAR_COLOR = "#808080"
MAIN_BG = "#CFAA46" # Gold

class PassengerDashboard(tk.Frame):
    def __init__(self, parent, user, logout_callback):
        super().__init__(parent, bg=MAIN_BG)
        self.user = user
        self.logout_callback = logout_callback
        
        # Header
        self.create_header()
        
        # Sidebar
        self.create_sidebar()
        
        # Main Content (Map & Booking)
        self.content_frame = tk.Frame(self, bg=MAIN_BG)
        self.content_frame.pack(side="left", fill="both", expand=True) # No padding to fit map
        
        self.create_map_view()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)
        
        try:
            self.logo_img = Image.open("assets/logo.png").resize((50, 30), Image.Resampling.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(self.logo_img)
            tk.Label(header, image=self.logo_photo, bg="white").pack(side="left", padx=10)
        except:
            pass
        
        tk.Label(header, text="GoCab", font=("Arial", 20, "bold"), bg="white").pack(side="left")
        
        tk.Label(header, text=f"PASSENGER: {self.user['full_name']}", font=("Arial", 12), bg="white").pack(side="right", padx=20)
        tk.Button(header, text="Logout", command=self.logout_callback, bg="#FFcccc").pack(side="right", padx=10)

    def create_sidebar(self):
        sidebar = tk.Frame(self, bg=SIDEBAR_COLOR, width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        # Primary navigation
        tk.Button(sidebar, text="Dashboard", bg=SIDEBAR_COLOR, fg="white", font=("Arial", 14),
                  bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20,
                  command=lambda: self.show_map_view()).pack(fill="x", pady=10)
        tk.Button(sidebar, text="History", bg=SIDEBAR_COLOR, fg="white", font=("Arial", 14),
                  bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20,
                  command=lambda: self.show_history()).pack(fill="x", pady=10)

        # Quick actions moved from map area to sidebar
        tk.Button(sidebar, text="Enable location", bg=SIDEBAR_COLOR, fg="white", font=("Arial", 12),
                  bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20,
                  command=self.dummy_action).pack(fill="x", pady=10)
        tk.Button(sidebar, text="Book a ride", bg=SIDEBAR_COLOR, fg="white", font=("Arial", 12),
                  bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20,
                  command=self.book_ride).pack(fill="x", pady=10)

    def create_map_view(self):
        map_frame = self.content_frame
        try:
            import tkintermapview
            # Create map widget
            self.map_widget = tkintermapview.TkinterMapView(map_frame, corner_radius=10)
            self.map_widget.pack(fill="both", expand=True)

            # Set default location (Kathmandu, Nepal based on user timezone +5:45)
            # Coordinates: 27.7172° N, 85.3240° E
            self.map_widget.set_position(27.7172, 85.3240)
            self.map_widget.set_zoom(15)
            
            # Add functionality: Click to pick location? 
            # For now, just a marker for "Current Location"
            self.marker_1 = self.map_widget.set_marker(27.7172, 85.3240, text="Current Location")
            
        except ImportError as e:
            # Fallback
            canvas = tk.Canvas(map_frame, bg="#f0f0f0")
            canvas.create_text(300, 200, text=f"Import Error: {e}\nTry: pip install tkintermapview", font=("Arial", 14), justify="center", fill="#666")
            canvas.pack(fill="both", expand=True)
        except Exception as e:
            canvas = tk.Canvas(map_frame, bg="#f0f0f0")
            canvas.create_text(300, 200, text=f"Map Error: {e}", font=("Arial", 16), fill="#a00")
            canvas.pack(fill="both", expand=True)

        # Controls moved to sidebar (Dashboard) for consistent navigation

    def show_map_view(self):
        """Clear content frame and recreate the map/booking view."""
        for w in self.content_frame.winfo_children():
            w.destroy()
        self.create_map_view()

    def show_history(self):
        """Display passenger's ride history with details (pickup/dropoff, driver, cost, status)."""
        # Clear content
        for w in self.content_frame.winfo_children():
            w.destroy()

        tk.Label(self.content_frame, text="Your Ride History", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)

        # Query database for this passenger's rides, ordered by most recent first
        conn = database.get_db_connection()
        try:
            cur = conn.cursor()
            cur.execute("SELECT r.id, r.source, r.destination, r.status, r.cost, r.created_at, r.scheduled_time, u.full_name as driver FROM rides r LEFT JOIN users u ON r.driver_id = u.id WHERE r.passenger_id = ? ORDER BY r.created_at DESC", (self.user['id'],))
            rides = cur.fetchall()

            # Display message if no rides found
            if not rides:
                tk.Label(self.content_frame, text="No past rides found.", bg=MAIN_BG).pack(anchor="w")
            else:
                # Display each ride as a row with details
                for ride in rides:
                    row = tk.Frame(self.content_frame, bg="white", height=70)
                    row.pack(fill="x", pady=5, padx=10)
                    row.pack_propagate(False)

                    driver = ride['driver'] or "Unassigned"
                    status = ride['status']
                    created = ride['created_at']
                    scheduled = ride['scheduled_time'] if 'scheduled_time' in ride.keys() else None

                    # Show explicit From and To fields
                    tk.Label(row, text=f"From: {ride['source']}", bg="white", font=("Arial", 11, "bold")).pack(side="left", padx=10, pady=5)
                    tk.Label(row, text=f"To: {ride['destination']}", bg="white", font=("Arial", 11, "bold")).pack(side="left", padx=10, pady=5)
                    tk.Label(row, text=f"Driver: {driver}", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    # Show scheduled pickup time if present
                    if scheduled:
                        tk.Label(row, text=f"Pickup: {scheduled} | Status: {status} | Cost: ${ride['cost']} | {created}", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    else:
                        tk.Label(row, text=f"Status: {status} | Cost: ${ride['cost']} | {created}", bg="white", font=("Arial", 10)).pack(side="left", padx=10)
                    
                    # Show report button for completed rides
                    if status == 'completed':
                        tk.Button(row, text="View Report", bg="green", fg="white", font=("Arial", 9),
                                 command=lambda r=ride: self.show_ride_report(r)).pack(side="right", padx=5)
        finally:
            conn.close()
    
    def show_ride_report(self, ride):
        """Display detailed ride completion report for passenger."""
        scheduled = ride.get('scheduled_time') if isinstance(ride, dict) else None
        report = f"""
RIDE COMPLETION REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TRIP DETAILS:
Ride ID: {ride['id']}
Pickup Location: {ride['source']}
Dropoff Location: {ride['destination']}
Date & Time: {ride['created_at']}
Scheduled Pickup: {scheduled or 'ASAP'}

RIDE INFORMATION:
Driver Name: {ride['driver'] or 'Not assigned'}
Total Cost: ${ride['cost']}
Status: {ride['status'].upper()}

PASSENGER INFORMATION:
Name: {self.user['full_name']}
Passenger ID: {self.user['id']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Thank you for choosing GoCab!
        """
        messagebox.showinfo("Ride Report", report)

    def dummy_action(self):
        messagebox.showinfo("Info", "Location enabled!")

    def book_ride(self):
        """Request a new ride by asking passenger for destination and inserting into rides table."""
        dest = simpledialog.askstring("Book Ride", "Where do you want to go?", parent=self)
        if not dest:
            return

        # Ask for pickup date (YYYY-MM-DD)
        date_str = simpledialog.askstring("Pickup Date", "Enter pickup date (YYYY-MM-DD) or leave blank for today:", parent=self)
        # Ask for pickup time (HH:MM 24-hour) - optional
        time_str = simpledialog.askstring("Pickup Time", "Enter pickup time (HH:MM, 24-hour) or leave blank for ASAP:", parent=self)

        # Determine scheduled_time
        scheduled_time = None
        try:
            if date_str and date_str.strip():
                # parse date
                d = datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
            else:
                d = datetime.now().date()

            if time_str and time_str.strip():
                t = datetime.strptime(time_str.strip(), "%H:%M").time()
            else:
                # default to current time
                t = datetime.now().time()

            scheduled_dt = datetime.combine(d, t)
            # Validate date only: must be today or a future date (no past dates)
            today = datetime.now().date()
            if d < today:
                messagebox.showerror("Invalid Date", "Pickup date cannot be in the past.")
                return

            # Format scheduled_time as ISO-like string
            scheduled_time = scheduled_dt.strftime("%Y-%m-%d %H:%M")
        except ValueError as ve:
            messagebox.showerror("Invalid Date/Time", f"{ve}")
            return

        source = "Current Location" # Mock - could be replaced with real location
        
        # Insert ride request into database with requested status and scheduled_time
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO rides (passenger_id, source, destination, status, cost, scheduled_time) VALUES (?, ?, ?, ?, ?, ?)",
                           (self.user['id'], source, dest, 'requested', 15.0, scheduled_time)) # Mock cost
            conn.commit()
            messagebox.showinfo("Success", f"Ride requested to {dest} at {scheduled_time if scheduled_time else 'ASAP'}!")
            # After booking, show the ride history so the user sees the new booking
            self.show_history()
        finally:
            conn.close()
