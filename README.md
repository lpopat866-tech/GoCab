# GoCab - Taxi Management System

A desktop-based taxi management application built with Python and Tkinter, featuring role-based access control for admins, drivers, and passengers.

## Features

### Admin Dashboard
- **Manage Drivers**: View, add, and remove drivers from the system
- **Add Drivers**: Create new driver accounts with secure password hashing
- **Passengers**: View all registered passengers and their details
- **Bookings**: Monitor all ride requests, assignments, and completion status
- **Dashboard**: Overview of users and system activity

### Driver Dashboard
- **View Available Trips**: See all requested rides awaiting a driver
- **Accept Trips**: Accept and manage ride requests
- **Trip History**: View completed trips and earnings

### Passenger Dashboard
- **Book a Ride**: Request a taxi ride by entering destination
- **Ride History**: View all past and current rides with driver info, cost, and status

## System Requirements

- **Python**: 3.13+
- **OS**: Windows (PowerShell 5.1+)
- **Storage**: SQLite database (auto-created on first run)

## Installation

### 1. Set Up Virtual Environment

```powershell
# Navigate to the workspace
cd "d:\taxi system"

# Create a Python virtual environment
python -m venv .venv

# Activate the virtual environment
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

Or manually install:

```powershell
pip install Pillow bcrypt
```

## Running the Application

```powershell
& "D:/taxi system/.venv/Scripts/python.exe" "d:/taxi system/GoCab/main.py"
```

## Default Credentials

### Admin Account
- **Username**: `admin`
- **Password**: `admin123`

*Note: Change the admin password after first login for security.*

## Database Schema

### Users Table
- `id` (INTEGER PRIMARY KEY)
- `full_name` (TEXT)
- `username` (TEXT UNIQUE)
- `password` (TEXT - bcrypt hashed)
- `role` (TEXT: 'admin', 'driver', 'passenger')
- `email` (TEXT)
- `phone` (TEXT)
- `created_at` (TIMESTAMP)

### Rides Table
- `id` (INTEGER PRIMARY KEY)
- `passenger_id` (INTEGER FOREIGN KEY)
- `driver_id` (INTEGER FOREIGN KEY)
- `source` (TEXT)
- `destination` (TEXT)
- `status` (TEXT: 'requested', 'accepted', 'in_progress', 'completed')
- `cost` (REAL)
- `created_at` (TIMESTAMP)

## Security Features

- **Password Hashing**: All passwords are securely hashed using bcrypt
- **Role-Based Access Control**: Separate dashboards and permissions for admins, drivers, and passengers
- **Database Locking Prevention**: Proper connection management with try/finally blocks

## Project Structure

```
GoCab/
├── main.py                 # Application entry point
├── auth.py                 # Login/signup frames with bcrypt integration
├── database.py             # Database initialization and utilities
├── admin_board.py          # Admin dashboard with CRUD operations
├── driver_board.py         # Driver dashboard and trip management
├── passenger_board.py      # Passenger booking and history
├── assets/
│   ├── logo.png           # GoCab logo (auto-generated placeholder)
│   └── map.png            # Map image (optional)
├── gocab.db               # SQLite database (auto-created)
└── .venv/                 # Virtual environment
```

## Key Functions

### Authentication (auth.py)
- `LoginFrame.login()` - Authenticate user with bcrypt verification
- `SignupFrame.signup()` - Register new passenger account

### Database (database.py)
- `init_db()` - Initialize database and create default admin
- `get_db_connection()` - Get SQLite connection with row factory
- `clear_all_data()` - Wipe all user and ride data
- `hash_existing_passwords()` - Migrate plaintext passwords to bcrypt

### Admin (admin_board.py)
- `show_manage_drivers()` - List and delete drivers
- `show_add_driver_form()` - Add new driver with hashed password
- `show_passengers()` - View all passenger accounts
- `show_bookings()` - Monitor all rides and their status

### Passenger (passenger_board.py)
- `book_ride()` - Request a new ride
- `show_history()` - Display passenger's ride history
- `show_map_view()` - Show booking interface

### Driver (driver_board.py)
- `show_available_trips()` - List open ride requests
- `accept_trip()` - Accept and assign ride to driver

## Usage Workflows

### Admin Workflow
1. Log in with admin credentials
2. Use sidebar to navigate between:
   - **Dashboard** - View all users
   - **Manage Drivers** - Remove drivers
   - **Add Drivers** - Create new driver accounts
   - **Passengers** - See passenger details
   - **Bookings** - Monitor all rides
   - **Generate Report** - (Future feature)

### Passenger Workflow
1. Sign up or log in
2. Click **"Book a ride"** and enter destination
3. View newly created booking in **"History"**
4. Wait for driver to accept

### Driver Workflow
1. Log in with driver account
2. View **"Available Trips"** to see ride requests
3. Click **"Accept Trip"** to take a ride
4. Check **"Trip History"** to view completed trips

## Troubleshooting

### Database Locked Error
- **Cause**: Database connection not properly closed
- **Solution**: Ensure all DB operations use try/finally blocks (already implemented)

### Logo Image Missing
- **Cause**: `assets/logo.png` not found
- **Solution**: App auto-creates a placeholder logo on first run

### Import Error (PIL, bcrypt)
- **Cause**: Dependencies not installed
- **Solution**: Run `pip install -r requirements.txt` in activated venv

### Cannot Log In After Fresh Install
- **Cause**: Database not initialized
- **Solution**: App auto-initializes on first run; clear `gocab.db` if corrupted

## Development Notes

- **UI Framework**: Tkinter (built-in with Python)
- **Database**: SQLite (file-based, no server needed)
- **Password Security**: bcrypt with salt (v5.0.0)
- **Image Handling**: Pillow v12.0.0

## Future Enhancements

- [ ] Real map integration (Google Maps API)
- [ ] Payment gateway integration
- [ ] SMS/Email notifications
- [ ] Real-time location tracking
- [ ] Driver ratings and reviews
- [ ] Advanced reporting and analytics
- [ ] Multi-language support
- [ ] Mobile app companion

## License

Internal Use Only

## Support

For issues or feature requests, contact the development team.

---

**Last Updated**: December 10, 2025  
**Version**: 1.0.0
