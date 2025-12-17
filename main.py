"""GoCab Taxi Management System - Main application entry point.

Orchestrates the user interface and manages authentication flow between
admin, driver, and passenger dashboards.
"""
import tkinter as tk
from tkinter import messagebox
import os
import database
import auth
import admin_board
import passenger_board
import driver_board

# Set working directory to the script's directory so relative paths work
# os.chdir(os.path.dirname(os.path.abspath(__file__)))

class GoCabApp:
    """Main application class - manages window, authentication, and dashboard switching."""
    def __init__(self, root):
        self.root = root
        self.root.title("GoCab System")
        self.root.geometry("900x600")
        
        # Initialize database on app startup
        database.init_db()
        
        self.current_user = None
        
        # Create main container for frame switching
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill="both", expand=True)
        
        # Start with login screen
        self.show_auth("login")

    def show_auth(self, mode="login"):
        """Switch to authentication frame (login or signup).
        
        Args:
            mode: "login" or "signup"
        """
        self.clear_frame()
        auth_manager = auth.AuthManager(self.main_container, self.switch_auth_mode, self.on_login_success)
        if mode == "login":
            frame = auth_manager.get_login_frame()
        else:
            frame = auth_manager.get_signup_frame()
        frame.pack(fill="both", expand=True)

    def switch_auth_mode(self, mode):
        """Switch between login and signup screens."""
        self.show_auth(mode)

    def on_login_success(self, user):
        """Handle successful login - route to appropriate dashboard based on user role.
        
        Args:
            user: User dict from database with id, full_name, role, etc.
        """
        self.current_user = user
        role = user['role']
        print(f"Logged in as {user['username']} ({role})")
        
        # Route to appropriate dashboard based on user role
        if role == 'admin':
            self.show_admin_dashboard()
        elif role == 'passenger':
            self.show_passenger_dashboard()
        elif role == 'driver':
            self.show_driver_dashboard()
        else:
            messagebox.showerror("Error", "Unknown role")

    def clear_frame(self):
        """Destroy all child widgets in main container for fresh screen."""
        for widget in self.main_container.winfo_children():
            widget.destroy()

    def logout(self):
        """Return to login screen on logout."""
        self.current_user = None
        self.show_auth("login")

    def show_admin_dashboard(self):
        """Display admin dashboard with management features."""
        self.clear_frame()
        dashboard = admin_board.AdminDashboard(self.main_container, self.logout)
        dashboard.pack(fill="both", expand=True)

    def show_passenger_dashboard(self):
        """Display passenger dashboard for booking rides and viewing history."""
        self.clear_frame()
        dashboard = passenger_board.PassengerDashboard(self.main_container, self.current_user, self.logout)
        dashboard.pack(fill="both", expand=True)

    def show_driver_dashboard(self):
        """Display driver dashboard for viewing and accepting available trips."""
        self.clear_frame()
        dashboard = driver_board.DriverDashboard(self.main_container, self.current_user, self.logout)
        dashboard.pack(fill="both", expand=True)

if __name__ == "__main__":
    root = tk.Tk()
    app = GoCabApp(root)
    root.mainloop()
