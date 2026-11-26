from flask import Flask, render_template, request, redirect, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from pathlib import Path
from math import radians, sin, cos, asin, sqrt
from functools import wraps
import sqlite3
import random
import secrets
import os
import re

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

DB = Path(__file__).parent / "flight_booking_pro.db"

CITIES = {
    "Bangalore": (13.1986, 77.7066, "BLR"),
    "Hyderabad": (17.2403, 78.4294, "HYD"),
    "Delhi": (28.5562, 77.1000, "DEL"),
    "Mumbai": (19.0896, 72.8656, "BOM"),
    "Chennai": (12.9941, 80.1709, "MAA"),
    "Kolkata": (22.6547, 88.4467, "CCU"),
    "Goa": (15.3808, 73.8314, "GOI"),
    "Pune": (18.5822, 73.9197, "PNQ"),
    "Ahmedabad": (23.0772, 72.6347, "AMD"),
    "Jaipur": (26.8242, 75.8122, "JAI"),
    "Lucknow": (26.7606, 80.8893, "LKO"),
    "Kochi": (10.1520, 76.4019, "COK"),
    "Visakhapatnam": (17.7212, 83.2245, "VTZ"),
    "Vijayawada": (16.5304, 80.7968, "VGA"),
    "Tirupati": (13.6325, 79.5433, "TIR"),
    "Patna": (25.5913, 85.0880, "PAT"),
    "Bhopal": (23.2875, 77.3374, "BHO"),
    "Indore": (22.7218, 75.8011, "IDR"),
    "Nagpur": (21.0922, 79.0472, "NAG"),
    "Guwahati": (26.1061, 91.5859, "GAU")
}

AIRLINES = [
    ("IndiGo", "6E"),
    ("Air India", "AI"),
    ("Air India Express", "IX"),
    ("Akasa Air", "QP"),
    ("SpiceJet", "SG")
]


def get_db():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def calculate_distance(source, destination):
    lat1, lon1, _ = CITIES[source]
    lat2, lon2, _ = CITIES[destination]

    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    a = sin((lat2 - lat1) / 2) ** 2 + (
        cos(lat1) * cos(lat2) *
        sin((lon2 - lon1) / 2) ** 2
    )

    return round(6371 * 2 * asin(sqrt(min(1, a))))


def duration_text(minutes):
    return f"{minutes // 60}h {minutes % 60}m"


app.jinja_env.globals.update(duration_text=duration_text)


def initialize_database():
    db = get_db()

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS flights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            flight_number TEXT UNIQUE NOT NULL,
            airline TEXT NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            departure TEXT NOT NULL,
            arrival TEXT NOT NULL,
            distance INTEGER NOT NULL,
            duration INTEGER NOT NULL,
            price INTEGER NOT NULL,
            seats INTEGER NOT NULL CHECK(seats >= 0)
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pnr TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            flight_id INTEGER NOT NULL,
            passenger TEXT NOT NULL,
            travel_date TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total INTEGER NOT NULL,
            status TEXT DEFAULT 'Confirmed',
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(flight_id) REFERENCES flights(id)
        );

        CREATE TABLE IF NOT EXISTS inventory (
            flight_id INTEGER NOT NULL,
            travel_date TEXT NOT NULL,
            seats INTEGER NOT NULL CHECK(seats >= 0),
            PRIMARY KEY(flight_id, travel_date),
            FOREIGN KEY(flight_id) REFERENCES flights(id)
        );
    """)

    if db.execute("SELECT COUNT(*) FROM flights").fetchone()[0] == 0:
        rng = random.Random(42)
        records = []
        number = 100

        for source in CITIES:
            for destination in CITIES:
                if source == destination:
                    continue

                distance = calculate_distance(source, destination)
                duration = max(45, round(distance / 720 * 60 + 35))

                for hour in [6, 13, 19]:
                    airline, code = rng.choice(AIRLINES)
                    departure = datetime(2026, 1, 1, hour, rng.choice([0, 15, 30, 45]))
                    arrival = departure + timedelta(minutes=duration)

                    price = round(
                        (1800 + distance * 2.5 + rng.randint(200, 1500)) / 50
                    ) * 50

                    records.append((
                        f"{code}-{number}",
                        airline,
                        source,
                        destination,
                        departure.strftime("%H:%M"),
                        arrival.strftime("%H:%M"),
                        distance,
                        duration,
                        price,
                        rng.randint(40, 180)
                    ))

                    number += 1

        db.executemany("""
            INSERT INTO flights (
                flight_number, airline, source, destination,
                departure, arrival, distance, duration,
                price, seats
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)

    db.commit()
    db.close()


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.")
            return redirect("/")
        return function(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    if "user_id" not in session:
        return render_template("login.html")
    source = request.args.get("source", "")
    destination = request.args.get("destination", "")
    travel_date = request.args.get(
        "date", datetime.now().date().isoformat()
    )
    sort = request.args.get("sort", "price")

    sort_options = {
        "price": "f.price",
        "duration": "f.duration",
        "departure": "f.departure"
    }

    db = get_db()

    query = """
        SELECT f.*, COALESCE(i.seats, f.seats) AS available
        FROM flights f
        LEFT JOIN inventory i
        ON f.id = i.flight_id AND i.travel_date = ?
        WHERE 1=1
    """

    params = [travel_date]

    if source:
        query += " AND f.source = ?"
        params.append(source)

    if destination:
        query += " AND f.destination = ?"
        params.append(destination)

    query += " ORDER BY " + sort_options.get(sort, "f.price")

    if not source and not destination:
        query += " LIMIT 9"

    flights = db.execute(query, params).fetchall()

    count = db.execute(
        "SELECT COUNT(*) FROM flights"
    ).fetchone()[0]

    bookings = []

    if "user_id" in session:
        bookings = db.execute("""
            SELECT b.*, f.airline, f.source, f.destination,
                   f.flight_number, f.departure, f.arrival
            FROM bookings b
            JOIN flights f ON b.flight_id = f.id
            WHERE b.user_id = ?
            ORDER BY b.id DESC
        """, (session["user_id"],)).fetchall()

    db.close()

    return render_template(
        "index.html",
        cities=CITIES,
        flights=flights,
        bookings=bookings,
        count=count,
        source=source,
        destination=destination,
        travel_date=travel_date,
        today=datetime.now().date().isoformat(),
        sort=sort
    )


@app.route("/register", methods=["POST"])
def register():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not username or "@" not in email or len(password) < 6:
        flash("Enter valid details and a password of at least 6 characters.")
        return redirect("/")

    db = get_db()

    try:
        db.execute("""
            INSERT INTO users(username, email, password)
            VALUES (?, ?, ?)
        """, (username, email, generate_password_hash(password)))

        db.commit()
        flash("Registration successful. Please log in.")

    except sqlite3.IntegrityError:
        flash("Username or email already exists.")

    finally:
        db.close()

    return redirect("/")


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()
    db.close()

    if user and check_password_hash(user["password"], password):
        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash("Welcome, " + user["username"] + "!")
    else:
        flash("Invalid email or password.")

    return redirect("/")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")


@app.route("/book/<int:flight_id>", methods=["POST"])
@login_required
def book(flight_id):
    passenger = request.form.get("passenger", "").strip()
    travel_date = request.form.get("date", "")

    try:
        quantity = int(request.form.get("quantity", 1))
        date = datetime.strptime(travel_date, "%Y-%m-%d").date()

        if date < datetime.now().date():
            raise ValueError()

        if not passenger or not 1 <= quantity <= 6:
            raise ValueError()

    except ValueError:
        flash("Enter valid passenger details and travel date.")
        return redirect("/")

    db = get_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        flight = db.execute(
            "SELECT * FROM flights WHERE id = ?", (flight_id,)
        ).fetchone()

        if not flight:
            raise ValueError("Flight not found.")

        db.execute("""
            INSERT OR IGNORE INTO inventory
            VALUES (?, ?, ?)
        """, (flight_id, travel_date, flight["seats"]))

        result = db.execute("""
            UPDATE inventory SET seats = seats - ?
            WHERE flight_id = ? AND travel_date = ?
            AND seats >= ?
        """, (quantity, flight_id, travel_date, quantity))

        if result.rowcount != 1:
            raise ValueError("Not enough seats available.")

        pnr = secrets.token_hex(4).upper()
        total = flight["price"] * quantity

        db.execute("""
            INSERT INTO bookings
            (pnr, user_id, flight_id, passenger,
             travel_date, quantity, total)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            pnr, session["user_id"], flight_id,
            passenger, travel_date, quantity, total
        ))

        db.commit()
        flash(f"Booking confirmed! PNR: {pnr}")

    except Exception as error:
        db.rollback()
        flash(str(error) if isinstance(error, ValueError)
              else "Booking failed. Please try again.")

    finally:
        db.close()

    return redirect("/#bookings")


@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    db = get_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        booking = db.execute("""
            SELECT * FROM bookings
            WHERE id = ? AND user_id = ?
            AND status = 'Confirmed'
        """, (booking_id, session["user_id"])).fetchone()

        if booking:
            db.execute("""
                UPDATE bookings SET status = 'Cancelled'
                WHERE id = ?
            """, (booking_id,))

            db.execute("""
                UPDATE inventory SET seats = seats + ?
                WHERE flight_id = ? AND travel_date = ?
            """, (
                booking["quantity"],
                booking["flight_id"],
                booking["travel_date"]
            ))

            flash("Booking cancelled successfully.")

        db.commit()

    finally:
        db.close()

    return redirect("/#bookings")


@app.route("/chat", methods=["POST"])
def chatbot():
    if "user_id" not in session:
        return jsonify({"reply": "Please log in to continue."}), 401
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", ""))[:1000].lower()

    aliases = {
        "bengaluru": "Bangalore",
        "bangalore": "Bangalore",
        "bombay": "Mumbai",
        "new delhi": "Delhi",
        "vizag": "Visakhapatnam",
        "calcutta": "Kolkata",
        "madras": "Chennai",
        "cochin": "Kochi"
    }

    for city in CITIES:
        aliases[city.lower()] = city
        aliases[CITIES[city][2].lower()] = city

    matches = []

    for alias, city in aliases.items():
        match = re.search(r"\b" + re.escape(alias) + r"\b", message)
        if match:
            matches.append((match.start(), city))

    matches.sort()
    cities = list(dict.fromkeys(city for _, city in matches))

    previous = session.get("chat_route", [])

    if len(cities) >= 2:
        session["chat_route"] = cities[:2]

    elif not cities and len(previous) == 2 and any(
        word in message for word in [
            "price", "cost", "fare", "distance", "time",
            "hour", "cheapest", "passenger", "fastest", "flight"
        ]
    ):
        cities = previous

    if len(cities) >= 2:
        source, destination = cities[:2]

        passenger_match = re.search(
            r"(\d+)\s*(passengers?|people|persons?|tickets?|adults?)",
            message
        )

        quantity = min(6, max(1, int(passenger_match.group(1)))) if passenger_match else 1

        if "two passengers" in message or "two people" in message:
            quantity = 2

        if "three passengers" in message:
            quantity = 3

        db = get_db()

        order = "duration" if "fastest" in message else "price"

        flights = db.execute(
            f"""SELECT * FROM flights
                WHERE source = ? AND destination = ?
                ORDER BY {order} LIMIT 3""",
            (source, destination)
        ).fetchall()

        db.close()

        if flights:
            first = flights[0]

            reply = (
                f"✈ {source} to {destination}\n\n"
                f"📍 Approximate distance: {first['distance']} km\n"
                f"⏱ Estimated duration: {duration_text(first['duration'])}\n"
                f"💰 Starting fare: ₹{first['price']:,} per passenger\n\n"
                "Sample flight options:\n"
            )

            for flight in flights:
                reply += (
                    f"\n{flight['airline']} ({flight['flight_number']})\n"
                    f"{flight['departure']} → {flight['arrival']}\n"
                    f"Fare: ₹{flight['price']:,}\n"
                )

            reply += (
                f"\nLowest displayed total for {quantity} passenger(s): "
                f"₹{min(f['price'] for f in flights) * quantity:,}.\n\n"
                "To book, select these cities and your travel date "
                "in the search form, then click Book Now.\n\n"
                "These are demonstration schedules and fares, not live airline data."
            )

        else:
            reply = "No sample flights found for this route."

    elif "cancel" in message or "refund" in message:
        reply = (
            "To cancel your ticket:\n"
            "1. Log in to your account.\n"
            "2. Open My Bookings.\n"
            "3. Select your reservation.\n"
            "4. Click Cancel Booking.\n\n"
            "This demo restores seat availability. "
            "No real payment or refund is processed."
        )

    elif "register" in message or "account" in message or "login" in message:
        reply = (
            "On the welcome page, choose Register and enter your username, "
            "email and password, and click Register. "
            "Then log in using your email and password."
        )

    elif "pnr" in message or "ticket download" in message or "my ticket" in message:
        reply = (
            "Your PNR is a unique booking reference. "
            "Log in and open My Bookings to view your ticket. "
            "Use Print Ticket to print or save the page as PDF."
        )

    elif "baggage" in message or "luggage" in message:
        reply = (
            "Baggage allowance depends on the airline, route "
            "and fare type. Check your airline's official "
            "baggage policy before travelling."
        )

    elif "boarding pass" in message or "check-in" in message:
        reply = (
            "A boarding pass allows you to board your flight. "
            "For a real flight, complete check-in through the "
            "airline website or airport counter. "
            "This application generates demo reservations only."
        )

    elif "payment" in message or "pay" in message:
        reply = (
            "The displayed fare is the sample total per passenger. "
            "Multiply it by the number of passengers. "
            "This application does not charge real money."
        )

    elif "miss" in message and "flight" in message:
        reply = (
            "Contact your airline immediately if you miss a flight. "
            "Rebooking and refund options depend on its fare rules."
        )

    elif "connecting" in message:
        reply = (
            "A connecting flight requires changing aircraft at "
            "an intermediate airport. This demo lists direct routes."
        )

    elif "economy" in message or "business class" in message:
        reply = (
            "Economy is generally the standard, lower-cost cabin. "
            "Business class typically provides additional comfort "
            "and services. This demo uses economy-style fares."
        )

    elif "book" in message or "how" in message or "use" in message or "guide" in message:
        reply = (
            "Here is how to book your flight:\n\n"
            "1. Register or log in.\n"
            "2. Select your departure city.\n"
            "3. Select your destination.\n"
            "4. Choose your travel date.\n"
            "5. Click Search Flights.\n"
            "6. Compare flights and prices.\n"
            "7. Enter passenger details.\n"
            "8. Click Book Now.\n"
            "9. View your PNR in My Bookings."
        )

    elif len(cities) == 1:
        reply = (
            f"You mentioned {cities[0]}. "
            "Please provide both your departure city and destination."
        )

    elif "destination" in message or "cities" in message:
        reply = "Supported destinations:\n\n" + ", ".join(CITIES.keys())

    else:
        reply = (
            "Hello! I'm your SkyWay travel assistant.\n\n"
            "I can help you with:\n"
            "✈ Flight searches\n"
            "📍 Travel distances\n"
            "⏱ Journey durations\n"
            "💰 Ticket prices\n"
            "🎫 Booking and cancellation\n"
            "👤 Account guidance\n"
            "🧳 Common travel questions\n\n"
            "Try asking: Flights from Bangalore to Delhi for 2 passengers."
        )

    return jsonify({"reply": reply})


initialize_database()

if __name__ == "__main__":
    app.run(debug=False)
