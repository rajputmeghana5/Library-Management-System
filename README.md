# Library Management System

A beginner-friendly full-stack internship project built with Python, Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Responsive dashboard with book and issue statistics
- Book CRUD: add, view, search, edit and delete
- Search by title, author or category
- Issue books to students and record returns
- Form validation and protection against issuing unavailable copies
- SQLite database created automatically on first run

## Requirements
- Python 3.9 or newer
- VS Code or another code editor
- A modern web browser

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted `Library_Management_System` folder in VS Code.
3. Open Terminal > New Terminal.
4. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
6. Start the application:
   ```bash
   python app.py
   ```
7. Open http://127.0.0.1:5000 in your browser.

On first run, `library.db` is created automatically in the project folder.

## Main routes
- `/` Portfolio landing page (About, Skills, Projects and Contact)
- `/dashboard` Library dashboard
- `/books` Manage and search books
- `/books/add` Add a book
- `/issues` Issue and return books
- `/about` Project information

## Before public deployment
This is an educational starter project. Before deploying publicly, replace the development secret key, turn off Flask debug mode, use a production WSGI server, and configure persistent database storage.


## Portfolio customization
Open `templates/portfolio.html` and replace the sample email, LinkedIn and GitHub links in the Contact section with the details you want to publish. The portfolio landing page is available at `/` and the library dashboard is available at `/dashboard`.
