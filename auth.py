"""Authentication module for GoCab - handles login and signup frames."""
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import database
import sqlite3
import bcrypt
import re
from reports import generate_user_report

BG_COLOR = "#CFAA46" # Mustard/Gold color
INPUT_BG = "#E0E0E0" # Light grey for inputs
BTN_COLOR = "#D0D0D0" # Greyish button

def validate_name(name):
    """Validate that name is not empty and contains only letters, spaces, and hyphens.
    
    Args:
        name: User's full name string
    
    Returns:
        Tuple (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Name cannot be empty."
    
    # Check length (2-20 chars max)
    if len(name) < 2:
        return False, "Name must be at least 2 characters long."
    
    if len(name) > 20:
        return False, "Name must be no more than 20 characters."
    
    # Check for invalid characters (allow letters and spaces only)
    if not re.match(r"^[a-zA-Z\s]+$", name):
        return False, "Name can only contain letters and spaces."
    
    return True, ""

def validate_phone(phone):
    """Validate that phone number contains only digits.
    
    Args:
        phone: Phone number string
    
    Returns:
        Tuple (is_valid, error_message)
    """
    if not phone or not phone.strip():
        return False, "Phone number cannot be empty."
    
    # Check if only digits (no spaces, dashes, or special characters)
    if not phone.isdigit():
        return False, "Phone number can only contain digits."
    
    # Check length (exactly 10 digits)
    if len(phone) != 10:
        return False, "Phone number must be exactly 10 digits."
    
    return True, ""

def validate_email(email):
    """Validate email format using regex pattern.
    
    Args:
        email: Email address string
    
    Returns:
        Tuple (is_valid, error_message)
    """
    # Email is optional; if empty, consider valid (caller decides if required)
    if not email or not email.strip():
        return True, ""

    email = email.strip()

    # Basic reject: no spaces allowed
    if " " in email:
        return False, "Email cannot contain spaces."

    # Use stdlib parsing to handle many valid email forms (including quoted/local forms).
    try:
        from email.utils import parseaddr
    except Exception:
        parseaddr = None

    parsed = parseaddr(email)[1] if parseaddr else email

    # Ensure an '@' exists and both local and domain parts are present
    if not parsed or "@" not in parsed:
        return False, "Invalid email format. Please enter a valid email address."

    local, domain = parsed.rsplit("@", 1)
    if not local or not domain:
        return False, "Invalid email format. Please enter a valid email address."

    # Enforce reasonable length limits per RFC-ish guidance
    if len(local) > 64 or len(domain) > 255 or len(parsed) > 254:
        return False, "Email address is too long."

    # Basic domain label sanity checks (allow single-label domains too)
    labels = domain.split('.')
    for label in labels:
        if not label:
            return False, "Invalid email domain."
        if label.startswith('-') or label.endswith('-'):
            return False, "Invalid email domain label."

    # If we reach here, accept a wide range of valid-looking emails
    return True, ""

class AuthManager:
    """Manages authentication frame switching between login and signup."""
    def __init__(self, root, switch_frame_callback, on_login_success):
        self.root = root
        self.switch_frame_callback = switch_frame_callback
        self.on_login_success = on_login_success

    def get_login_frame(self):
        """Return a LoginFrame instance."""
        return LoginFrame(self.root, self.switch_frame_callback, self.on_login_success)

    def get_signup_frame(self):
        """Return a SignupFrame instance."""
        return SignupFrame(self.root, self.switch_frame_callback)

class LoginFrame(tk.Frame):
    def __init__(self, parent, switch_callback, login_success_callback):
        super().__init__(parent, bg=BG_COLOR)
        self.switch_callback = switch_callback
        self.login_success_callback = login_success_callback
        
        # Centering container
        self.center_frame = tk.Frame(self, bg=BG_COLOR)
        self.center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # GoCab Title
        try:
            title_cont = tk.Frame(self.center_frame, bg=BG_COLOR)
            title_cont.pack(pady=(0, 40))
            
            lbl_title = tk.Label(title_cont, text="GoCab", font=("Arial", 32), bg=BG_COLOR, fg="black")
            lbl_title.pack(side="left", padx=10)
        except Exception as e:
            print(f"Error loading title: {e}")
            tk.Label(self.center_frame, text="GoCab", font=("Arial", 32), bg=BG_COLOR).pack(pady=(0, 40))

        # Form
        tk.Label(self.center_frame, text="Username/Phone:", bg=BG_COLOR, font=("Arial", 14)).pack(anchor="w")
        self.entry_user = tk.Entry(self.center_frame, bg=INPUT_BG, font=("Arial", 12), width=30)
        self.entry_user.pack(pady=(5, 20))

        tk.Label(self.center_frame, text="Password:", bg=BG_COLOR, font=("Arial", 14)).pack(anchor="w")
        self.entry_pass = tk.Entry(self.center_frame, bg=INPUT_BG, font=("Arial", 12), width=30, show="*")
        self.entry_pass.pack(pady=(5, 30))

        btn_login = tk.Button(self.center_frame, text="Login", bg=BTN_COLOR, font=("Arial", 12), width=10, command=self.login)
        btn_login.pack()

        links_frame = tk.Frame(self.center_frame, bg=BG_COLOR)
        links_frame.pack(pady=20)
        
        tk.Button(links_frame, text="Forgot Password?", bg=BG_COLOR, bd=0, font=("Arial", 10, "underline"), activebackground=BG_COLOR).pack(side="left", padx=5)
        tk.Button(links_frame, text="SignUp", bg=BG_COLOR, bd=0, font=("Arial", 10, "underline"), activebackground=BG_COLOR, command=lambda: switch_callback("signup")).pack(side="left", padx=5)

    def login(self):
        """Authenticate user by checking username/phone and verifying bcrypt password hash."""
        identifier = self.entry_user.get()
        password = self.entry_pass.get()

        # Open database connection
        conn = database.get_db_connection()
        try:
            cursor = conn.cursor()
            # Query user by username or phone number
            cursor.execute("SELECT * FROM users WHERE username = ? OR phone = ?", (identifier, identifier))
            user = cursor.fetchone()
        finally:
            conn.close()

        # Check if user account exists
        if not user:
            messagebox.showerror("Error", "User not found")
            return

        # Retrieve stored bcrypt hash from database
        stored_password = user['password']

        # Verify password using bcrypt (secure password comparison)
        try:
            stored_bytes = stored_password.encode('utf-8') if isinstance(stored_password, str) else stored_password
            if bcrypt.checkpw(password.encode('utf-8'), stored_bytes):
                # Password match - call success callback with user data
                self.login_success_callback(user)
                return
            else:
                messagebox.showerror("Error", "Incorrect password")
                return
        except Exception:
            # Fallback for plaintext passwords (backwards compatibility)
            if stored_password == password:
                self.login_success_callback(user)
            else:
                messagebox.showerror("Error", "Incorrect password")

class SignupFrame(tk.Frame):
    def __init__(self, parent, switch_callback):
        super().__init__(parent, bg=BG_COLOR)
        self.switch_callback = switch_callback
        
        # Split layout for Image on right (desktop style) or just centered for simplicity? 
        # Requirement says "exact UI". Screenshot 2 shows form on left, car on right.
        
        container = tk.Frame(self, bg=BG_COLOR)
        container.place(relx=0.5, rely=0.5, anchor="center")
        
        # Left side: Form
        form_frame = tk.Frame(container, bg=BG_COLOR)
        form_frame.pack(side="left", padx=40)

        tk.Label(form_frame, text="GoCab", font=("Arial", 28, "bold"), bg=BG_COLOR).pack(pady=(0, 20), anchor="w")

        # Role selection
        tk.Label(form_frame, text="Register as:", bg=BG_COLOR, font=("Arial", 12)).pack(anchor="w", pady=(10, 5))
        
        role_frame = tk.Frame(form_frame, bg=BG_COLOR)
        role_frame.pack(anchor="w", pady=(0, 15))
        
        self.role_var = tk.StringVar(value="passenger")
        tk.Radiobutton(role_frame, text="Passenger", variable=self.role_var, value="passenger", bg=BG_COLOR, font=("Arial", 11)).pack(side="left", padx=10)
        tk.Radiobutton(role_frame, text="Driver", variable=self.role_var, value="driver", bg=BG_COLOR, font=("Arial", 11)).pack(side="left", padx=10)

        self.create_field(form_frame, "Name:")
        self.entry_name = self.last_entry
        
        self.create_field(form_frame, "Number:")
        self.entry_phone = self.last_entry
        
        self.create_field(form_frame, "Email:")
        self.entry_email = self.last_entry
        
        self.create_field(form_frame, "Password:", is_pass=True)
        self.entry_pass = self.last_entry
        
        self.create_field(form_frame, "Confirm Password:", is_pass=True)
        self.entry_confirm = self.last_entry

        # Optional car fields (used when registering as driver)
        self.create_field(form_frame, "Car Model:")
        self.entry_car_model = self.last_entry

        self.create_field(form_frame, "Car Number:")
        self.entry_car_number = self.last_entry

        btn_signup = tk.Button(form_frame, text="Sign Up", bg="white", font=("Arial", 12), command=self.signup)
        btn_signup.pack(pady=20)
        
        tk.Button(form_frame, text="Back to Login", bg=BG_COLOR, bd=0, font=("Arial", 10, "underline"), command=lambda: switch_callback("login")).pack()

    def create_field(self, parent, label_text, is_pass=False):
        tk.Label(parent, text=label_text, bg=BG_COLOR, font=("Arial", 12)).pack(anchor="w", pady=(10, 0))
        entry = tk.Entry(parent, width=30, font=("Arial", 12), show="*" if is_pass else "")
        entry.pack(pady=(0, 5))
        self.last_entry = entry

    def signup(self):
        """Register a new passenger account with bcrypt-hashed password."""
        name = self.entry_name.get()
        phone = self.entry_phone.get()
        email = self.entry_email.get()
        password = self.entry_pass.get()
        confirm = self.entry_confirm.get()
        
        # Validate password confirmation
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match")
            return
        
        # Validate required fields
        if not name or not phone or not password:
            messagebox.showerror("Error", "Please fill all required fields")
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
            
        car_model = self.entry_car_model.get()
        car_number = self.entry_car_number.get()

        try:
            # Open database and insert new user with bcrypt-hashed password
            conn = database.get_db_connection()
            try:
                cursor = conn.cursor()
                # Hash password securely using bcrypt; store Name as both full_name and username
                hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                # Get selected role from radio buttons
                selected_role = self.role_var.get()
                # If driver, include car fields
                if selected_role == 'driver':
                    # Require car info for drivers
                    if not car_model or not car_number:
                        messagebox.showerror("Error", "Please provide car model and car number for drivers.")
                        return
                    cursor.execute("INSERT INTO users (full_name, username, password, email, phone, car_model, car_number, role) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                   (name, name, hashed, email, phone, car_model, car_number, selected_role))
                else:
                    cursor.execute("INSERT INTO users (full_name, username, password, email, phone, role) VALUES (?, ?, ?, ?, ?, ?)",
                                   (name, name, hashed, email, phone, selected_role))
                conn.commit()
                user_id = cursor.lastrowid
                messagebox.showinfo("Success", "Account created! Please login.")
                # Attempt to generate registration report (non-fatal)
                try:
                    generate_user_report(user_id, name, name, email, phone, selected_role, car_model, car_number)
                except Exception:
                    pass
                # Switch back to login frame
                self.switch_callback("login")
            finally:
                conn.close()
        except sqlite3.IntegrityError:
            # Handle duplicate username/phone/email
            messagebox.showerror("Error", "Username/Email/Phone already exists")
        except Exception as e:
            messagebox.showerror("Error", str(e))
