
# 🌱 EcoQuest – Gamified Recycling Platform

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat&logo=javascript&logoColor=black)
![Status](https://img.shields.io/badge/Status-In%20Development-green)

## 📖 About the Project

EcoQuest is a web-based application designed to encourage
recycling through gamification, social interaction,
and environmental education.

The platform allows users to record their recycled
packaging, earn experience points, unlock achievements,
participate in challenges with friends, and discover
nearby recycling points in Bucharest, Romania.

The application is inspired by the Romanian
Deposit Return System (SGR).

EcoQuest was developed as an academic project for
Systems Engineering and extended to demonstrate
the Python programming concepts studied in Python101.

## 🎯 Project Objectives

- Encourage responsible recycling habits.
- Increase awareness of environmental sustainability.
- Make recycling more engaging through gamification.
- Promote friendly competition and collaboration.
- Improve access to recycling point information.
- Provide educational resources about recycling.
- Demonstrate practical software and systems
  engineering concepts.

## ✨ Main Features

### 🔐 User Authentication

- User registration and login.
- Secure password hashing.
- Session-based authentication.
- Personal account management.
- Password modification.
- CSRF protection for POST requests.

### 📊 Personal Dashboard

- Overview of personal recycling activity.
- Total recycled packages.
- Experience points and current level.
- Recovered deposit statistics.
- Recent recycling activity.
- Progress tracking.

### ♻️ Recycling System

Users can manually record recycled packaging
from three material categories:

- Plastic
- Glass
- Metal

Each recorded package generates:

- 10 experience points (XP).
- 0.50 RON in recorded recovered deposits.

A recycling session supports between
1 and 1000 packages.

Recycling activity is self-reported.
The application does not independently verify
physical recycling transactions or transfer money.

### 🏆 Gamification

- Experience points (XP).
- Five progression levels.
- Nine unlockable achievements.
- Recycling milestones.
- Challenge rewards.
- Personal progress tracking.

### 📈 Statistics and Analytics

- Weekly recycling activity.
- Material distribution.
- Recycling history.
- Total recorded recovered deposits.
- Personal performance statistics.

### 📍 Interactive Recycling Map

The interactive map contains 968 recycling points
collected from RetuRO in Bucharest, alongside
additional OpenStreetMap entries.

The RetuRO dataset includes:

| Return Type | Number of Points |
|-------------|-----------------:|
| Automatic (RVM) | 800 |
| Manual Return | 166 |
| Unconfirmed | 2 |
| Total | 968 |

Map features:

- Interactive markers using Leaflet.
- Marker clustering.
- Browser geolocation.
- Manual location selection.
- Distance calculation using the Haversine formula.
- Search by recycling point name or address.
- Filtering by Bucharest sector.
- Filtering by return type.
- Distance-based filtering.
- Sorting by name or distance.
- Navigation through Google Maps.

Recycling point availability and location information
may change over time.

### 👥 Friends System

- Search for registered users.
- Send friend requests.
- Accept or decline incoming requests.
- Cancel outgoing requests.
- Manage the personal friends list.
- View friends' recycling progress.

### ⚔️ Recycling Challenges

Users can create private challenges with their friends.

Three challenge types are available:

| Challenge | Description |
|-----------|-------------|
| Race | Reach the recycling target before other participants. |
| Marathon | Recycle the highest number of packages within a given period. |
| Team Challenge | Work together to reach a shared recycling target. |

The challenge system includes:

- Challenge invitations.
- Custom recycling targets.
- Custom duration.
- Automatic progress tracking.
- Winner determination.
- XP rewards.
- Challenge history.

Challenge expiration is evaluated during relevant
application requests rather than by a background scheduler.

### 🥇 Friends Leaderboard

Users can compare their performance with friends
based on:

- Experience points.
- Number of recycled packages.
- Number of challenges won.

The leaderboard supports all-time and weekly rankings.

### 👤 Personal Profile

- Personal account information.
- Current level and experience points.
- Recycling statistics.
- Material distribution.
- Challenge statistics.
- Account information modification.
- Password modification.

### 📚 Recycling Guide

An educational section containing information
collected automatically from Wikipedia using
Python web scraping.

The current dataset contains six educational
articles and 25 extracted section links.

Topics include:

- General recycling.
- Plastic recycling.
- Glass recycling.
- Aluminium recycling.
- Circular economy.
- Deposit refund systems.

The extracted information is stored locally
in JSON format and displayed through Flask
and Jinja2 templates.

## 🛠️ Technologies Used

### Backend

- Python
- Flask
- SQLite
- Werkzeug
- Jinja2

### Frontend

- HTML5
- CSS3
- JavaScript
- Font Awesome

### Mapping and Geographic Data

- Leaflet.js
- Leaflet.markercluster
- OpenStreetMap
- RetuRO data
- Shapely
- GeoJSON
- Haversine formula

### Web Scraping

- Requests
- BeautifulSoup4
- JSON
- CSS selectors
- urllib.robotparser

### Testing and Development

- Python unittest
- Git
- GitHub
- Visual Studio Code
- Python virtual environment





**EcoQuest – Small actions. Big impact. 🌍**
