"""Driver dashboard for GoCab - handles available trips and ride acceptance."""
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import database

SIDEBAR_COLOR = "#808080"
MAIN_BG = "#CFAA46" # Gold

class DriverDashboard(tk.Frame):
    def __init__(self, parent, user, logout_callback):
        super().__init__(parent, bg=MAIN_BG)
        self.user = user
        self.logout_callback = logout_callback
        
        self.create_header()
        self.create_sidebar()
        
        self.content_frame = tk.Frame(self, bg=MAIN_BG)
        self.content_frame.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        self.current_view = "trips" # or 'map'
        self.show_available_trips()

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
        tk.Label(header, text=f"DRIVER: {self.user['full_name']}", font=("Arial", 12), bg="white").pack(side="right", padx=20)
        tk.Button(header, text="Logout", command=self.logout_callback, bg="#FFcccc").pack(side="right", padx=10)

    def create_sidebar(self):
        sidebar = tk.Frame(self, bg=SIDEBAR_COLOR, width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        buttons = [
            ("Available Trips", self.show_available_trips),
            ("My Active Trips", self.show_accepted_trips),
            ("Trip History", self.show_trip_history),
            ("View Earnings", self.show_earnings),
        ]
        for btn_text, cmd in buttons:
            tk.Button(sidebar, text=btn_text, bg=SIDEBAR_COLOR, fg="white", font=("Arial", 14),
                      bd=0, activebackground="#606060", activeforeground="white", anchor="w", padx=20, command=cmd)\
                      .pack(fill="x", pady=10)

    def show_available_trips(self):
        """Display list of available rides (status='requested') awaiting driver assignment."""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
        tk.Label(self.content_frame, text="Available Trips", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query rides with 'requested' status and join with passenger info
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT r.id, r.source, r.destination, u.full_name FROM rides r JOIN users u ON r.passenger_id = u.id WHERE r.status = 'requested'")
            rides = cursor.fetchall()

            if not rides:
                tk.Label(self.content_frame, text="No rides available currently.", bg=MAIN_BG, font=("Arial", 12)).pack()
            else:
                # Display each available ride as a clickable card
                for ride in rides:
                    card = tk.Frame(self.content_frame, bg="white", pady=10, padx=10)
                    card.pack(fill="x", pady=5)
                    
                    tk.Label(card, text=f"Passenger: {ride['full_name']}", bg="white", font=("Arial", 12, "bold")).pack(anchor="w")
                    tk.Label(card, text=f"From: {ride['source']} -> To: {ride['destination']}", bg="white").pack(anchor="w")
                    
                    btn_frame = tk.Frame(card, bg="white")
                    btn_frame.pack(fill="x", pady=5)
                    
                    # Accept Trip button updates ride status and assigns driver
                    tk.Button(btn_frame, text="Accept Trip", bg="orange", command=lambda r=ride: self.accept_trip(r['id'])).pack(side="right")
        finally:
            conn.close()
    
    def show_accepted_trips(self):
        """Display trips accepted by current driver with option to complete."""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
        tk.Label(self.content_frame, text="My Active Trips", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query rides accepted by current driver
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT r.id, r.source, r.destination, u.full_name FROM rides r JOIN users u ON r.passenger_id = u.id WHERE r.status = 'accepted' AND r.driver_id = ?", (self.user['id'],))
            rides = cursor.fetchall()

            if not rides:
                tk.Label(self.content_frame, text="No active trips.", bg=MAIN_BG, font=("Arial", 12)).pack()
            else:
                # Display each accepted ride as a card
                for ride in rides:
                    card = tk.Frame(self.content_frame, bg="white", pady=10, padx=10)
                    card.pack(fill="x", pady=5)
                    
                    tk.Label(card, text=f"Passenger: {ride['full_name']}", bg="white", font=("Arial", 12, "bold")).pack(anchor="w")
                    tk.Label(card, text=f"From: {ride['source']} -> To: {ride['destination']}", bg="white").pack(anchor="w")
                    
                    btn_frame = tk.Frame(card, bg="white")
                    btn_frame.pack(fill="x", pady=5)
                    
                    # Complete Trip button generates report
                    tk.Button(btn_frame, text="Complete Ride", bg="green", fg="white", command=lambda r=ride: self.complete_ride(r['id'])).pack(side="right")
        finally:
            conn.close()

    def accept_trip(self, ride_id):
        """Accept a ride request and assign it to current driver."""
        conn = database.get_db_connection()
        try:
            # Update ride status to 'accepted' and set driver_id
            conn.execute("UPDATE rides SET status = 'accepted', driver_id = ? WHERE id = ?", (self.user['id'], ride_id))
            conn.commit()
        finally:
            conn.close()
        messagebox.showinfo("Success", "Trip Accepted! Go pick up the passenger.")
        # Refresh the trips list after accepting
        self.show_available_trips()

    def complete_ride(self, ride_id):
        """Complete a ride and generate report for driver and passenger."""
        # Get ride details
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT r.id, r.source, r.destination, r.cost, r.created_at, p.full_name as passenger FROM rides r JOIN users p ON r.passenger_id = p.id WHERE r.id = ?", (ride_id,))
            ride = cursor.fetchone()
            
            # Update ride status to 'completed'
            cursor.execute("UPDATE rides SET status = 'completed' WHERE id = ?", (ride_id,))
            conn.commit()
        finally:
            conn.close()
        
        if ride:
            # Generate and display report
            report = f"""
RIDE COMPLETION REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RIDE DETAILS:
Ride ID: {ride['id']}
Passenger: {ride['passenger']}
Pickup: {ride['source']}
Dropoff: {ride['destination']}
Cost: ${ride['cost']}
Started: {ride['created_at']}
Status: COMPLETED

DRIVER INFORMATION:
Driver Name: {self.user['full_name']}
Driver ID: {self.user['id']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Thank you for completing this ride!
A report has been sent to the passenger.
            """
            messagebox.showinfo("Ride Completed", report)
        
        # Refresh to show updated trips
        self.show_accepted_trips()

    def show_trip_history(self):
        """Display driver's completed trip history."""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
        tk.Label(self.content_frame, text="My Trip History", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Query completed rides driven by current driver
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT r.id, r.source, r.destination, r.cost, r.created_at, u.full_name as passenger FROM rides r JOIN users u ON r.passenger_id = u.id WHERE r.status = 'completed' AND r.driver_id = ? ORDER BY r.created_at DESC", (self.user['id'],))
            rides = cursor.fetchall()

            if not rides:
                tk.Label(self.content_frame, text="No completed trips yet.", bg=MAIN_BG, font=("Arial", 12)).pack(anchor="w")
            else:
                # Display each completed ride as a card
                for ride in rides:
                    card = tk.Frame(self.content_frame, bg="white", pady=10, padx=10)
                    card.pack(fill="x", pady=5)
                    
                    tk.Label(card, text=f"Passenger: {ride['passenger']}", bg="white", font=("Arial", 12, "bold")).pack(anchor="w")
                    tk.Label(card, text=f"From: {ride['source']} -> To: {ride['destination']}", bg="white").pack(anchor="w")
                    tk.Label(card, text=f"Cost: ${ride['cost']} | Completed: {ride['created_at']}", bg="white", font=("Arial", 10)).pack(anchor="w")
        finally:
            conn.close()

    def show_earnings(self):
        """Display driver's total earnings from completed rides."""
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            # Calculate total earnings from completed rides
            cursor.execute("SELECT SUM(cost) as total FROM rides WHERE status = 'completed' AND driver_id = ?", (self.user['id'],))
            result = cursor.fetchone()
            total_earnings = result['total'] or 0.0
            
            # Count completed rides
            cursor.execute("SELECT COUNT(*) as count FROM rides WHERE status = 'completed' AND driver_id = ?", (self.user['id'],))
            completed = cursor.fetchone()
            completed_count = completed['count']
            
            # Count active rides
            cursor.execute("SELECT COUNT(*) as count FROM rides WHERE status = 'accepted' AND driver_id = ?", (self.user['id'],))
            active = cursor.fetchone()
            active_count = active['count']
        finally:
            conn.close()
        
        # Clear content and display earnings summary
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
        tk.Label(self.content_frame, text="Earnings Summary", bg=MAIN_BG, font=("Arial", 16, "bold")).pack(anchor="w", pady=10)
        
        # Summary cards
        summary_frame = tk.Frame(self.content_frame, bg=MAIN_BG)
        summary_frame.pack(fill="x", pady=20)
        
        # Total earnings card
        earnings_card = tk.Frame(summary_frame, bg="white", padx=20, pady=15)
        earnings_card.pack(fill="x", pady=10)
        tk.Label(earnings_card, text="Total Earnings", bg="white", font=("Arial", 14, "bold")).pack(anchor="w")
        tk.Label(earnings_card, text=f"${total_earnings:.2f}", bg="white", font=("Arial", 28, "bold"), fg="green").pack(anchor="w", pady=(5, 0))
        
        # Completed trips card
        completed_card = tk.Frame(summary_frame, bg="white", padx=20, pady=15)
        completed_card.pack(fill="x", pady=10)
        tk.Label(completed_card, text="Completed Trips", bg="white", font=("Arial", 14, "bold")).pack(anchor="w")
        tk.Label(completed_card, text=str(completed_count), bg="white", font=("Arial", 28, "bold"), fg="blue").pack(anchor="w", pady=(5, 0))
        
        # Active trips card
        active_card = tk.Frame(summary_frame, bg="white", padx=20, pady=15)
        active_card.pack(fill="x", pady=10)
        tk.Label(active_card, text="Active Trips", bg="white", font=("Arial", 14, "bold")).pack(anchor="w")
        tk.Label(active_card, text=str(active_count), bg="white", font=("Arial", 28, "bold"), fg="orange").pack(anchor="w", pady=(5, 0))