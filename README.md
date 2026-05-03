# NBA Player Comparison App
**CSE 412 - Database Management - Phase 03 - Group 26**

A web application for comparing NBA player career statistics, built with Flask and PostgreSQL (Neon).

## Tech Stack
- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python (Flask)
- **Database:** PostgreSQL (Neon)

## Setup Instructions

### 1. Install Dependencies
```bash
pip install flask psycopg2-binary
```

### 2. Configure Database Connection
Open `app.py` and replace the `DATABASE_URL` with your Neon connection string:
```python
DATABASE_URL = "postgresql://neondb_owner:YOUR_PASSWORD@YOUR_HOST.neon.tech/neondb?sslmode=require"
```
You can find this in your Neon dashboard under **Connection Details**.

Alternatively, set it as an environment variable:
```bash
set DATABASE_URL=postgresql://neondb_owner:YOUR_PASSWORD@YOUR_HOST.neon.tech/neondb?sslmode=require
```

### 3. Run the Application
```bash
python app.py
```

### 4. Open in Browser
Navigate to: **http://localhost:5000**

## Features

### Compare Players
Search for two NBA players and view their career stats side-by-side with visual indicators showing who leads in each category.

### Browse Players
View all players in the database with their career averages. Filter by name. Edit or delete players directly from the table.

### Add Player (Create)
Insert new players into the database with personal info and optional career stats.

### Manage Teams
Add new teams or remove existing ones. The team dropdown is auto-populated throughout the app.

## CRUD Operations
| Operation | Description |
|-----------|-------------|
| **Create** | Add new players and teams via forms |
| **Read**   | Search, browse, compare, and filter players |
| **Update** | Edit player info and career stats via modal |
| **Delete** | Remove players (with cascading stat deletion) and teams |

## Team Members
- Logan Reny
- Shawn Peng
- Tushar Singh Pawaiya
- Kush Patel
