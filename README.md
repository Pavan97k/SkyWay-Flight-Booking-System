# SkyBook – Flight Booking Management System

A beginner-friendly Python Flask project with HTML, CSS, Bootstrap and SQLite.

## Features
- User registration and login (passwords are hashed)
- Search sample flights by source and destination
- Book tickets for multiple passengers
- View booking history
- Cancel bookings and restore available seats
- SQLite database is created and seeded automatically

## Requirements
- Python 3.9+
- VS Code (recommended)

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted `Flight_Booking_System` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

5. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

6. Start the app:

   ```powershell
   python app.py
   ```

7. Open http://127.0.0.1:5000 in your browser.

## Run on macOS/Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Try it
- Register a new account on the website.
- Search Bengaluru → Hyderabad.
- Log in, book one or more seats, then open My Bookings.
- Cancel a confirmed booking to see the seats restored.

## Database
`flight_booking.db` is generated automatically the first time `app.py` runs. It contains `users`, `flights`, and `bookings` tables with sample flight inventory.

## Notes
This is an academic demonstration using fictional sample flight schedules and prices. It does not connect to airline systems, issue real tickets, or process payments. Before public deployment, set a strong secret key, disable Flask debug mode, add CSRF protection, and review production security.
