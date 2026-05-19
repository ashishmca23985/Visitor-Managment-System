# Visitor Management System (VMS)

A robust FastAPI-based system to manage visitor entries, exits, and logs with a clean web interface.

## Features
- **Visitor Check-in/Check-out**: Track visitor entry and exit times.
- **Real-time Logs**: View a history of all visitors.
- **Responsive UI**: Modern dashboard built with HTML/JS.
- **SQLite Database**: Lightweight and portable storage.

## How to Run the Project

### 1. Prerequisites
- Python 3.8 or higher installed on your system.

### 2. Setup
Clone the repository and navigate into the project folder:
```bash
git clone https://github.com/codewthpio/Visitor-Managment-System.git
cd Visitor-Managment-System
```

### 3. Install Dependencies
Create a virtual environment and install the required packages:
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Run the Application
You can use the provided batch script (Windows) or run the server directly:

**On Windows:**
Double-click `run_vms.bat` or run:
```bash
.\run_vms.bat
```

**Directly via Uvicorn:**
```bash
uvicorn main:app --reload
```

The application will be available at: `http://127.0.0.1:8000`

## Project Structure
- `main.py`: FastAPI application entry point.
- `database.py`: Database connection and session management.
- `models.py`: SQLAlchemy database models.
- `static/`: Frontend assets (HTML, CSS, JS).
- `requirements.txt`: List of Python dependencies.
