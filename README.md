# CarePoint Hospital Management System

CarePoint is a web-based Hospital Management System developed with Python and Flask. It provides a central platform for managing hospital operations, including patient records, doctors, appointments, prescriptions, invoices, payments and reports.

## Live Application

https://carepoint-hospital-managemen-git-780f1d-joels-projects-e80b25e4.vercel.app/

## GitHub Repository

https://github.com/Joelmartins00/CarePoint-Hospital-Management-System

## Features

- **Dashboard:** Overview of hospital activities and important statistics.
- **Patient Management:** Register, view, update and delete patient records.
- **Doctor Management:** Maintain doctor information and specializations.
- **Appointment Management:** Schedule, view, update, complete and cancel appointments.
- **Prescription Management:** Create and manage prescriptions linked to completed appointments.
- **Billing Management:** Generate invoices, record payments and monitor outstanding balances.
- **Reports:** View hospital statistics and financial summaries.
- **CSV Export:** Export report information for external use.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML | Web page structure |
| CSS | User interface styling |
| SQLAlchemy | Database management and ORM |
| SQLite | Local development database |
| PostgreSQL | Hosted production database |
| Neon | Cloud PostgreSQL database hosting |
| Vercel | Application deployment |
| Git and GitHub | Version control and source code hosting |
| unittest | Automated application testing |

## Project Structure

```text
Hospital_Management_System/
│
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── routes.py
│   ├── wsgi.py
│   │
│   ├── static/
│   │   └── css/
│   │       └── style.css
│   │
│   └── templates/
│
├── instance/
├── tests/
│   └── test_app.py
│
├── config.py
├── requirements.txt
├── run.py
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Joelmartins00/CarePoint-Hospital-Management-System.git
```

### 2. Navigate into the Project Directory

```bash
cd CarePoint-Hospital-Management-System
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python run.py
```

Open the following address in your browser:

http://127.0.0.1:5000

## Database Configuration

The application supports SQLite for local development and PostgreSQL for hosted deployment.

The database connection is configured through the `DATABASE_URL` environment variable.

When no database URL is supplied, the application uses its default SQLite database.

For production deployment, a PostgreSQL connection string is configured through the hosting platform's environment variables.

A secret key is also configured using the `SECRET_KEY` environment variable.

## Testing

The project includes automated tests written using Python's `unittest` framework.

To execute the tests:

```bash
python -m unittest discover -s tests -v
```

The test suite contains eight tests covering:

- Dashboard page loading.
- Patient page loading.
- Doctor page loading.
- Appointment page loading.
- Prescription page loading.
- Billing page loading.
- Reports page loading.
- CSV report export.

All eight tests passed during development.

## Deployment

The application is deployed using Vercel, with Neon PostgreSQL providing the hosted database.

Live application:

https://carepoint-hospital-management-system-anq7pz74b.vercel.app/

## Project Purpose

CarePoint was developed as an academic software development project to demonstrate the application of Python programming, object-oriented concepts, database management, CRUD operations, input validation, exception handling, automated testing and web application development.

## Author

Developed as an academic project.