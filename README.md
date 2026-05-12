# 🏫 Campus Maintenance Tracker

> Crowdsourced campus maintenance reporting with geolocation — built in a weekend for a hackathon, solving a real problem.

## 🚀 Overview

I built this because I got tired of seeing broken water fountains and flickering lights go unreported for weeks. Students notice issues first, but there's no easy way to report them — so this app turns every student into a sensor. The facilities team gets a unified backlog they can actually query, and students get to see their reports resolved in real time.

## 📦 Installation

```bash
git clone https://github.com/YOUR_USERNAME/campus-maintenance-tracker.git
cd campus-maintenance-tracker

python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

pip install -r requirements.txt

# Copy environment config
cp .env.example .env
# Now edit .env with your values (see below)

# Initialize the database
flask db upgrade
# OR if you prefer raw SQLite:
python -c "from app import db; db.create_all()"

# Run it!
flask run
# Open http://127.0.0.1:5000
```

### Google OAuth Setup (5-10 minutes)

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project (or select existing)
3. Navigate to **APIs & Services > Credentials**
4. Click **Create Credentials > OAuth 2.0 Client IDs**
5. Set Application type to **Web application**
6. Add `http://localhost:5000` to **Authorized JavaScript origins**
7. Add `http://localhost:5000/auth/callback` to **Authorized redirect URIs**
8. Copy the **Client ID** and **Client Secret** into your `.env` file
9. Enable the **Google+ API** (or People API if prompted)

> Note: the OAuth flow doesn't work in incognito mode for some reason, idk. Tested on macOS Sonoma + Python 3.11. YMMV on Windows.

## 🛠️ Tech Stack

- **Python** + **Flask** (lightweight web framework)
- **Jinja2** templates (server-side rendering)
- **SQLAlchemy** + **sqlite3** (database ORM)
- **Flask-Login** (session management)
- **authlib** (Google OAuth integration)
- **Pillow** (image resizing for photo uploads)
- **geopy** (reverse geocoding for location tags)

## 📊 Features

- 📸 **Photo uploads** — snap a pic of the broken thing, upload it right from your phone
- 📍 **Geolocation tagging** — auto-detect your location (with manual override for privacy)
- 🏷️ **Severity levels** — label issues as Low, Medium, High, or Critical
- 🗂️ **Queryable backlog** — filter by building, severity, or age (facilities team's dream)
- 🔄 **Real-time status updates** — see "Reported → In Progress → Resolved" timelines
- 🔐 **Google OAuth login** — no password headaches, just click and go
- 📊 **Dashboard view** — facilities team sees everything in one place

## 🔮 Future Work

- [ ] Push notifications when your report gets resolved ("Your leak is fixed!")
- [ ] Dark mode (because every app needs it)
- [ ] Campus map view with heatmap of reported issues
- [ ] Anonymous reporting mode (for reporting sketchy stuff)
- [ ] Automated severity classification using computer vision on uploaded photos
- [ ] Integration with campus work order systems (if they ever open their APIs)
- [ ] Leaderboard for most reports submitted (gamification!)
- [ ] Multi-language support (English + Spanish + Mandarin)
- [ ] Offline mode — cache reports locally, upload when back on WiFi
- [ ] Blockchain-based immutable audit trail for maintenance records (because why not?)
- [ ] Actually finish the dark mode toggle I started three hours ago

## 🤝 Contributing

Pull requests are welcome — if you spot a bug or want to add a feature, fork it, branch it, and send a PR.

## 📝 License

MIT

---

## About the developer

Hi! I'm a passionate full-stack developer who loves building tools that make everyday life better. I have experience with Python, Flask, and modern web frameworks, and I'm always looking for projects that demonstrate strong technical fundamentals while solving real-world problems. This project was built during a weekend hackathon and reflects my commitment to clean code, user-centered design, and rapid prototyping. When I'm not coding, I enjoy hiking, reading about emerging technologies, and contributing to open-source communities. I believe that the best software is built with empathy for the end user, and I strive to bring that perspective to every project I work on.