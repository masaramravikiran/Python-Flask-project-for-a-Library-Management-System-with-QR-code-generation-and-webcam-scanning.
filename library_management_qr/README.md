# Library Management System with QR Code Integration (Python/Flask)

A complete, production-ready starter project for managing books, members, and borrowing/return transactions with QR codes for both books and members.

## Features

- Add/list/search books and members
- Auto-generate QR codes for each Book and Member
- Borrow / Return workflows with validation
- RESTful JSON APIs for core entities & transactions
- Web UI (Flask + Jinja2) with clean, minimal styling
- SQLite database via SQLAlchemy models & migrations (simple init script)
- CLI scanner (`scanner.py`) using your webcam (OpenCV + pyzbar) to scan Book/Member QR codes and drive Borrow/Return via APIs
- Role-less demo auth (no login) to keep setup minimal; easily extendable
- Ready-to-run on Windows/Mac/Linux

## Tech stack

- Python 3.9+
- Flask, Flask_SQLAlchemy
- SQLite (development) – swapable for Postgres/MySQL
- qrcode, Pillow for QR generation
- OpenCV & pyzbar for scanning (`scanner.py`)
- requests for scanner → server API calls

## Quickstart

1) Create and activate a virtual environment (recommended):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate
```

2) Install dependencies:

```bash
pip install -r requirements.txt
```

3) Initialize the database and seed demo data:

```bash
python db_init.py
```

4) Run the web app:

```bash
python app.py
```
- The app listens at http://127.0.0.1:5000
- Admin UI: list/add/search Books, Members, Transactions
- Generated QR codes are stored under `static/qrcodes/`

5) (Optional) Use the scanner (webcam required):

In a new terminal (with the same venv activated):

```bash
python scanner.py
```
- Press `b` to scan a Book QR
- Press `m` to scan a Member QR
- Press `Enter` to confirm a Borrow or Return
- Press `q` to quit

> The scanner guides you through scanning Book then Member for **Borrow**, or scanning Book only to **Return**. It calls the Flask API endpoints to execute the transaction, and shows server responses in the terminal.

## Project structure

```
library_management_qr/
├── app.py                  # Flask app (routes, APIs, pages)
├── db_init.py              # DB creation + sample seed + QR generation
├── models.py               # SQLAlchemy models
├── scanner.py              # Webcam QR scanner that calls API
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── books.html
│   ├── members.html
│   ├── transactions.html
│   └── _flash.html
├── static/
│   ├── css/style.css
│   └── qrcodes/            # generated QR images
└── api_docs/
    └── openapi.json        # basic API documentation
```

## API quick reference

- `GET /api/books` – list books
- `POST /api/books` – create book (json: title, author, isbn, copies)
- `GET /api/books/<id>` – book details
- `POST /api/members` – create member (json: name, email)
- `GET /api/members` – list members
- `POST /api/borrow` – borrow book (json: book_id, member_id)
- `POST /api/return` – return book (json: book_id)
- `GET /api/transactions` – list transactions

See `api_docs/openapi.json` for schemas.

## Notes

- This starter is deliberately simple. Add auth/roles, pagination, and more robust validation as needed.
- For production, run behind a WSGI server (gunicorn/uvicorn) and put static files behind a CDN.
- Replace SQLite with a managed DB and configure `SQLALCHEMY_DATABASE_URI` via environment variable.
- If pyzbar has install issues on your OS, consult platform-specific notes for zbar shared library.
