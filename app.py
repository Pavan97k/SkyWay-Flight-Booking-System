
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SkyWay | Smart Flight Booking</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>

<nav class="navbar">
    <a href="/" class="logo">✈ Sky<span>Way</span></a>

    <div class="nav-links">
        <a href="/">Home</a>
        <a href="#flights">Flights</a>
        <a href="#bookings">My Bookings</a>
        <a href="#about">About</a>

        {% if session.get('user_id') %}
            <span>Hello, {{ session.get('username') }}</span>
            <form action="/logout" method="POST">
                <button class="nav-btn">Logout</button>
            </form>
        {% else %}
            <a class="nav-btn" href="#account">Login / Register</a>
        {% endif %}
    </div>
</nav>

{% with messages = get_flashed_messages() %}
    {% for message in messages %}
        <div class="notification">{{ message }}</div>
    {% endfor %}
{% endwith %}

<section class="hero">
    <div class="hero-content">
        <span class="eyebrow">YOUR JOURNEY STARTS HERE</span>
        <h1>Explore the world.<br>Fly smarter.</h1>
        <p>Discover affordable flights, effortless reservations
           and intelligent travel assistance.</p>
        <a href="#search" class="primary-btn">Explore Flights →</a>
    </div>

    <div class="hero-plane">✈</div>
</section>

<main class="container">

    <section class="search-panel" id="search">
        <h2>Find your next flight</h2>
        <p>Choose your route and travel date.</p>

        <form method="GET" action="/#flights" class="search-grid">
            <div>
                <label>Flying from</label>
                <select name="source" required>
                    <option value="">Departure city</option>
                    {% for city in cities %}
                    <option value="{{ city }}"
                        {% if source == city %}selected{% endif %}>
                        {{ city }} ({{ cities[city][2] }})
                    </option>
                    {% endfor %}
                </select>
            </div>

            <div>
                <label>Flying to</label>
                <select name="destination" required>
                    <option value="">Destination city</option>
                    {% for city in cities %}
                    <option value="{{ city }}"
                        {% if destination == city %}selected{% endif %}>
                        {{ city }} ({{ cities[city][2] }})
                    </option>
                    {% endfor %}
                </select>
            </div>

            <div>
                <label>Departure date</label>
                <input type="date" name="date"
                       value="{{ travel_date }}" min="{{ today }}" required>
            </div>

            <div>
                <label>Sort by</label>
                <select name="sort">
                    <option value="price" {% if sort == 'price' %}selected{% endif %}>
                        Lowest price
                    </option>
                    <option value="duration" {% if sort == 'duration' %}selected{% endif %}>
                        Shortest duration
                    </option>
                    <option value="departure" {% if sort == 'departure' %}selected{% endif %}>
                        Departure time
                    </option>
                </select>
            </div>

            <button class="primary-btn">Search Flights</button>
        </form>
    </section>

    <section class="stats">
        <div><strong>{{ count }}+</strong><span>Sample Flights</span></div>
        <div><strong>{{ cities|length }}</strong><span>Destinations</span></div>
        <div><strong>5</strong><span>Airlines</span></div>
        <div><strong>24/7</strong><span>Smart Assistance</span></div>
    </section>

    <section id="flights" class="section">
        <div class="section-heading">
            <span class="eyebrow">DISCOVER YOUR NEXT DESTINATION</span>
            <h2>
                {% if source and destination %}
                    {{ source }} to {{ destination }}
                {% else %}
                    Explore available flights
                {% endif %}
            </h2>
            <p>Compare schedules, distances and affordable fares.</p>
        </div>

        <div class="flight-grid">
            {% for flight in flights %}
            <article class="flight-card">

                <div class="flight-header">
                    <div class="airline-icon">✈</div>
                    <div>
                        <h3>{{ flight.airline }}</h3>
                        <small>{{ flight.flight_number }}</small>
                    </div>
                    <span class="tag">Economy</span>
                </div>

                <div class="route">
                    <div>
                        <h2>{{ flight.departure }}</h2>
                        <strong>{{ cities[flight.source][2] }}</strong>
                        <small>{{ flight.source }}</small>
                    </div>

                    <div class="route-middle">
                        <small>{{ duration_text(flight.duration) }}</small>
                        <div class="flight-line">✈</div>
                        <small>Direct</small>
                    </div>

                    <div>
                        <h2>{{ flight.arrival }}</h2>
                        <strong>{{ cities[flight.destination][2] }}</strong>
                        <small>{{ flight.destination }}</small>
                    </div>
                </div>

                <div class="flight-info">
                    <span>📍 {{ flight.distance }} km</span>
                    <span>💺 {{ flight.available }} seats</span>
                </div>

                <div class="price-row">
                    <div>
                        <small>Fare per passenger</small>
                        <h2>₹{{ "{:,}".format(flight.price) }}</h2>
                    </div>
                    <button class="primary-btn"
                        onclick="document.getElementById('booking-{{ flight.id }}').showModal()">
                        Book Now
                    </button>
                </div>

                <dialog id="booking-{{ flight.id }}">
                    <button class="close-btn"
                        onclick="this.closest('dialog').close()">×</button>

                    <h2>Complete your booking</h2>
                    <p>{{ flight.source }} → {{ flight.destination }}</p>
                    <p>{{ flight.airline }} | {{ flight.flight_number }}</p>

                    {% if session.get('user_id') %}
                    <form action="/book/{{ flight.id }}" method="POST">
                        <label>Lead passenger name</label>
                        <input name="passenger" required>

                        <label>Travel date</label>
                        <input type="date" name="date"
                            value="{{ travel_date }}" min="{{ today }}" required>

                        <label>Number of passengers</label>
                        <input type="number" name="quantity"
                            value="1" min="1" max="6"
                            oninput="this.form.querySelector('.total').textContent =
                            'Total: ₹' + (this.value * {{ flight.price }}).toLocaleString('en-IN')"
                            required>

                        <h3 class="total">Total: ₹{{ flight.price }}</h3>
                        <p class="muted">Demo reservation. No real payment.</p>
                        <button class="primary-btn">Confirm Booking</button>
                    </form>
                    {% else %}
                        <p>Please log in before booking.</p>
                        <a href="#account" class="primary-btn"
                           onclick="this.closest('dialog').close()">Login</a>
                    {% endif %}
                </dialog>
            </article>

            {% else %}
            <div class="empty">
                No flights found. Please choose different cities.
            </div>
            {% endfor %}
        </div>
    </section>

    <section id="bookings" class="section">
        <div class="section-heading">
            <h2>My Bookings</h2>
            <p>Manage your reservations and travel details.</p>
        </div>

        {% if session.get('user_id') %}
            {% for booking in bookings %}
            <div class="ticket">
                <div>
                    <span class="eyebrow">BOOKING REFERENCE</span>
                    <h2>{{ booking.pnr }}</h2>
                    <h3>{{ booking.source }} → {{ booking.destination }}</h3>
                    <p>{{ booking.airline }} | {{ booking.flight_number }}</p>
                    <p>Passenger: {{ booking.passenger }}</p>
                    <p>Date: {{ booking.travel_date }}</p>
                    <p>Departure: {{ booking.departure }} |
                       Arrival: {{ booking.arrival }}</p>
                    <p>Passengers: {{ booking.quantity }}</p>
                </div>

                <div>
                    <span class="tag">{{ booking.status }}</span>
                    <h2>₹{{ "{:,}".format(booking.total) }}</h2>

                    {% if booking.status == 'Confirmed' %}
                    <button class="primary-btn"
                        onclick="window.print()">Print Ticket</button>

                    <form action="/cancel/{{ booking.id }}" method="POST"
                        onsubmit="return confirm('Cancel this booking?')">
                        <button class="danger-btn">Cancel Booking</button>
                    </form>
                    {% endif %}
                </div>
            </div>

            {% else %}
                <div class="empty">You have no bookings yet.</div>
            {% endfor %}
        {% else %}
            <div class="empty">Log in to view your bookings.</div>
        {% endif %}
    </section>

    {% if not session.get('user_id') %}
    <section id="account" class="section">
        <div class="section-heading">
            <h2>Your SkyWay Account</h2>
        </div>

        <div class="account-grid">
            <form action="/login" method="POST" class="form-card">
                <h2>Welcome back</h2>
                <p>Log in to manage your journey.</p>

                <label>Email address</label>
                <input type="email" name="email" required>

                <label>Password</label>
                <input type="password" name="password" required>

                <button class="primary-btn">Login</button>
            </form>

            <form action="/register" method="POST" class="form-card">
                <h2>Create an account</h2>
                <p>Start your travel journey today.</p>

                <label>Username</label>
                <input name="username" required>

                <label>Email address</label>
                <input type="email" name="email" required>

                <label>Password</label>
                <input type="password" name="password" minlength="6" required>

                <button class="primary-btn">Register</button>
            </form>
        </div>
    </section>
    {% endif %}

    <section id="about" class="section">
        <div class="section-heading">
            <h2>Why choose SkyWay?</h2>
        </div>

        <div class="feature-grid">
            <div class="form-card">
                <h2>✈</h2>
                <h3>Multiple destinations</h3>
                <p>Explore hundreds of sample flight schedules.</p>
            </div>

            <div class="form-card">
                <h2>💳</h2>
                <h3>Transparent pricing</h3>
                <p>Compare fares and calculate your total booking cost.</p>
            </div>

            <div class="form-card">
                <h2>🤖</h2>
                <h3>Smart travel assistant</h3>
                <p>Get route information and instant booking guidance.</p>
            </div>
        </div>
    </section>
</main>

<footer>
    <h2>✈ SkyWay</h2>
    <p>Smart Flight Reservation System</p>
    <p>Academic demonstration. All schedules and fares are simulated.</p>
</footer>

<!-- CHATBOT -->

<button class="chat-toggle" onclick="toggleChat()">
    💬 Travel Assistant
</button>

<div class="chat-window" id="chatWindow">
    <div class="chat-header">
        <div>
            <strong>✈ SkyWay Assistant</strong>
            <small>● Online · Travel Support</small>
        </div>
        <button onclick="toggleChat()">×</button>
    </div>

    <div class="chat-messages" id="chatMessages">
        <div class="bot-message">
            Hello! 👋 Welcome to SkyWay.

            I can help you find flights, compare prices,
            calculate travel distance and guide you through booking.
        </div>
    </div>

    <div class="quick-questions">
        <button onclick="quickAsk('How to book a ticket?')">
            How to book?
        </button>
        <button onclick="quickAsk('Flights from Bangalore to Delhi')">
            Find flights
        </button>
        <button onclick="quickAsk('How to cancel my ticket?')">
            Cancellation
        </button>
    </div>

    <form class="chat-input" onsubmit="sendMessage(event)">
        <input id="messageInput" placeholder="Ask me anything..." autocomplete="off">
        <button type="submit">➤</button>
    </form>
</div>

<script>
    function toggleChat() {
        document.getElementById("chatWindow").classList.toggle("open");
    }

    function addMessage(text, type) {
        const messages = document.getElementById("chatMessages");
        const bubble = document.createElement("div");
        bubble.className = type + "-message";
        bubble.textContent = text;
        messages.appendChild(bubble);
        messages.scrollTop = messages.scrollHeight;
        return bubble;
    }

    function quickAsk(text) {
        document.getElementById("messageInput").value = text;
        sendMessage();
    }

    let busy = false;

    async function sendMessage(event) {
        if (event) event.preventDefault();
        if (busy) return;

        const input = document.getElementById("messageInput");
        const message = input.value.trim();

        if (!message) return;

        busy = true;
        addMessage(message, "user");
        input.value = "";

        const loading = addMessage("Thinking...", "bot");

        try {
            const response = await fetch("/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({message: message})
            });

            if (!response.ok) throw new Error("Request failed");

            const data = await response.json();
            loading.textContent = data.reply;

        } catch (error) {
            loading.textContent = "Unable to connect. Please try again.";
        } finally {
            busy = false;
            const messages = document.getElementById("chatMessages");
            messages.scrollTop = messages.scrollHeight;
        }
    }
</script>

</body>
</html>
