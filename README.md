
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

## 🐍 Python101 Concepts

EcoQuest demonstrates the practical application
of the following Python programming concepts.

### 1. Introduction to Python

The application uses:

- Variables and constants.
- Data types.
- Lists and dictionaries.
- Conditional statements.
- Loops.
- Functions.
- Exception handling.
- File operations.
- String formatting.
- List comprehensions.

These concepts are used throughout the application,
including recycling calculations, authentication,
statistics and data processing.

### 2. Programming Paradigms

The project combines multiple programming paradigms:

- Imperative programming.
- Procedural programming.
- Object-oriented programming.
- Elements of functional programming.

Procedural programming is used in Flask routes
and database operations.

Object-oriented programming is used to represent
recycling sessions and recycling points.

Functional programming elements include
lambda expressions, sorted(), sum(),
and list comprehensions.

### 3. Object-Oriented Programming (OOP)

The models.py module contains custom classes
that are integrated into the application.

#### RecyclingSession

Represents an individual recycling session.

Responsibilities:

- Validate package quantities.
- Calculate the total number of packages.
- Calculate earned experience points.
- Calculate recorded recovered deposits.
- Encapsulate recycling session data.

Example:

```python
from models import RecyclingSession

session = RecyclingSession(10, 5, 5)

print(session.total_packages)
# 20

print(session.calculate_xp())
# 200

print(session.calculate_deposit())
# 10.0
```

#### RecyclingPoint

An abstract base class representing
a recycling return point.

Its subclasses are:

- AutomaticPoint
- ManualPoint
- UnknownPoint

The subclasses implement different versions
of the get_return_label() method.

The project demonstrates:

| OOP Concept | Implementation |
|-------------|----------------|
| Classes | RecyclingSession, RecyclingPoint |
| Objects | Individual recycling sessions and points |
| Constructors | __init__() |
| Encapsulation | Private attributes and properties |
| Inheritance | RecyclingPoint subclasses |
| Polymorphism | get_return_label() |
| Abstraction | ABC and abstractmethod |
| Factory Pattern | create_recycling_point() |

### 4. Modules

The application is divided into multiple
Python modules, each responsible for
a specific part of the system.

This modular architecture improves:

- Code organization.
- Readability.
- Maintainability.
- Reusability.
- Separation of responsibilities.
- Testability.

### 5. Web Scraping

The web_scraper.py module collects educational
resources from Wikipedia.

The scraping process consists of:

1. Sending HTTP requests using Requests.
2. Downloading HTML documents.
3. Parsing HTML using BeautifulSoup.
4. Extracting article titles and section links.
5. Processing the extracted information.
6. Saving the results in eco_articles.json.
7. Displaying the information in the web application.

The scraper checks robots.txt, identifies itself
through a custom User-Agent, and introduces delays
between HTTP requests.

The application reads previously saved data
instead of performing web scraping during every
page request.

## 📂 Project Structure

The main project structure is organized as follows:

```text
EcoQuest/
│
├── app.py
├── database.py
├── models.py
├── test_models.py
├── gamification.py
├── analytics.py
├── stations.py
├── friendships.py
├── challenge_system.py
├── leaderboard_system.py
├── profile_system.py
├── web_scraper.py
├── sector_detector.py
│
├── import_stations.py
├── expand_stations.py
├── import_returo_stations.py
├── migrate_database.py
│
├── eco_articles.json
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   ├── base.html
│   ├── dashboard_base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── recycling.html
│   ├── achievements.html
│   ├── map.html
│   ├── friends.html
│   ├── challenges.html
│   ├── leaderboard.html
│   ├── profile.html
│   └── recycling_guide.html
│
└── static/
    ├── css/
    └── js/
```

Local databases, downloaded recycling datasets,
and backup files are not required to be
included in the public repository.

## 📄 Main File Responsibilities

| File | Responsibility |
|------|----------------|
| app.py | Main Flask application and routes |
| database.py | SQLite connection and initialization |
| models.py | Object-oriented domain models |
| test_models.py | Automated unit tests |
| gamification.py | Achievement and reward logic |
| analytics.py | Recycling statistics and analytics |
| stations.py | Recycling point management |
| friendships.py | Friend requests and relationships |
| challenge_system.py | Challenge management and rewards |
| leaderboard_system.py | Friends rankings |
| profile_system.py | Personal profile management |
| web_scraper.py | HTML data extraction |
| sector_detector.py | Geographic sector detection |
| import_stations.py | Initial OpenStreetMap data import |
| expand_stations.py | Additional recycling point import |
| import_returo_stations.py | RetuRO data processing and import |
| migrate_database.py | Legacy database schema migration |
| eco_articles.json | Extracted educational resources |
| requirements.txt | Python dependencies |
| templates/ | Jinja2 HTML templates |
| static/css/ | Application styling |
| static/js/ | Client-side interactivity |

## 🏗️ System Architecture

EcoQuest uses a modular web application architecture.

```mermaid
flowchart TD
    A[User] <--> B[Web Interface]
    B <--> C[Flask Application]
    C <--> D[Business Logic Modules]
    D <--> E[(SQLite Database)]
    C <--> E
    C --> F[Object-Oriented Models]
    C --> G[Educational JSON Data]
    H[Wikipedia] --> I[Web Scraper]
    I --> G
    J[RetuRO and OSM] --> K[Data Import]
    K --> E
    B <--> L[Leaflet Map]
```

The application separates the presentation layer,
application logic, domain models, and data storage.

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd YOUR_REPOSITORY_FOLDER
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

### 6. Open the application

Open the following address in your browser:

http://127.0.0.1:5000

The application initializes its database tables
on startup.

A fresh installation may have an empty recycling map
until the relevant recycling point datasets
are imported.

## 🌐 Updating Educational Resources

To update the Recycling Guide, configure
valid scraper contact information.

Git Bash, Linux or macOS:

```bash
export ECOQUEST_SCRAPER_CONTACT="your-contact-email"
python web_scraper.py
```

Windows PowerShell:

```powershell
$env:ECOQUEST_SCRAPER_CONTACT = "your-contact-email"
python web_scraper.py
```

After successful execution, the script updates
eco_articles.json.

The updated educational resources become available
in the Recycling Guide on the next page request.

## 🧪 Testing

The project includes automated unit tests
for its object-oriented models.

Run the tests using:

```bash
python -m unittest test_models -v
```

Current unit test results:

```text
Ran 10 tests

OK
```

The tests cover:

- Total package calculation.
- Experience point calculation.
- Deposit calculation.
- Negative quantity validation.
- Empty session validation.
- Maximum package limit.
- Invalid data type validation.
- Automatic recycling point creation.
- Manual recycling point creation.
- Unconfirmed recycling point creation.

## 🔒 Security and Data Integrity

The application implements:

- Password hashing.
- Session-based authentication.
- Protected application routes.
- CSRF protection.
- Input validation.
- Parameterized SQL queries.
- Database foreign key constraints.
- Atomic recycling transactions.
- Challenge reward duplication prevention.

Sensitive information, local databases,
and private configuration files should not
be committed to the public repository.

## 🔮 Future Improvements

- Geographic address search.
- Favorite recycling points.
- Notification system.
- Dark mode.
- Gamification animations.
- CSV recycling history export.
- Additional automated integration tests.
- Improved recycling point data quality.
- SysML system modeling.
- Requirements traceability.
- Application deployment.

## 📚 Data Sources and Attribution

- RetuRO – Romanian Deposit Return System:
  https://returosgr.ro/

- OpenStreetMap:
  https://www.openstreetmap.org/copyright

- Wikipedia:
  https://en.wikipedia.org/

- Leaflet:
  https://leafletjs.com/

Wikipedia contributors are credited in the
Recycling Guide. Wikipedia content is available
under applicable licensing terms, including
CC BY-SA 4.0 where applicable.

External datasets remain subject to their
respective licenses and terms of use.

## 🎓 Academic Context

EcoQuest was developed as an academic project
combining practical software development,
environmental sustainability, gamification,
and systems engineering.

The project also demonstrates the concepts
studied during the Python101 course:

- Introduction to Python
- Programming Paradigms
- Object-Oriented Programming
- Modules
- Web Scraping

## 👩‍💻 Development Team

Developed by the EcoQuest project team.

---

**EcoQuest – Small actions. Big impact. 🌍**
