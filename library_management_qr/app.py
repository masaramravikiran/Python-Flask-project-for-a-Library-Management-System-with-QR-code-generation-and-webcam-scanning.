import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from models import db, Book, Member, Transaction
from datetime import datetime
import qrcode

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-key'
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///library.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)

    # -------- Helpers --------
    def ensure_qr_dir():
        qrd = os.path.join(app.static_folder, 'qrcodes')
        os.makedirs(qrd, exist_ok=True)
        return qrd

    def generate_qr(entity_type: str, entity_id: int, payload: dict, filename: str):
        qrd = ensure_qr_dir()
        img = qrcode.make(payload)
        path = os.path.join(qrd, filename)
        img.save(path)
        return filename  # stored relative to qrcodes/

    # -------- Pages --------
    @app.route('/')
    def index():
        stats = {
            'books': Book.query.count(),
            'members': Member.query.count(),
            'active_borrows': Transaction.query.filter_by(returned_at=None).count()
        }
        return render_template('index.html', stats=stats)

    @app.route('/books', methods=['GET', 'POST'])
    def books_page():
        if request.method == 'POST':
            title = request.form['title'].strip()
            author = request.form['author'].strip()
            isbn = request.form['isbn'].strip()
            copies = int(request.form['copies'])
            b = Book(title=title, author=author, isbn=isbn, copies=copies)
            db.session.add(b)
            db.session.commit()

            # generate QR with payload
            payload = {'type': 'book', 'id': b.id, 'isbn': b.isbn, 'title': b.title}
            filename = f"book_{b.id}.png"
            b.qr_path = generate_qr('book', b.id, payload, filename)
            db.session.commit()
            flash('Book added and QR generated.', 'success')
            return redirect(url_for('books_page'))

        q = request.args.get('q', '').strip().lower()
        query = Book.query
        if q:
            like = f"%{q}%"
            query = query.filter(
                (Book.title.ilike(like)) | (Book.author.ilike(like)) | (Book.isbn.ilike(like))
            )
        books = query.order_by(Book.id.desc()).all()
        return render_template('books.html', books=books)

    @app.route('/members', methods=['GET', 'POST'])
    def members_page():
        if request.method == 'POST':
            name = request.form['name'].strip()
            email = request.form['email'].strip()
            m = Member(name=name, email=email)
            db.session.add(m)
            db.session.commit()

            payload = {'type': 'member', 'id': m.id, 'name': m.name}
            filename = f"member_{m.id}.png"
            m.qr_path = generate_qr('member', m.id, payload, filename)
            db.session.commit()
            flash('Member added and QR generated.', 'success')
            return redirect(url_for('members_page'))

        members = Member.query.order_by(Member.id.desc()).all()
        return render_template('members.html', members=members)

    @app.route('/transactions', methods=['GET'])
    def transactions_page():
        tx = Transaction.query.order_by(Transaction.id.desc()).all()
        return render_template('transactions.html', transactions=tx)

    # HTML forms -> actions
    @app.post('/borrow')
    def borrow_action():
        book_id = int(request.form['book_id'])
        member_id = int(request.form['member_id'])
        return _borrow(book_id, member_id)

    @app.post('/return')
    def return_action():
        book_id = int(request.form['book_id'])
        return _return(book_id)

    # -------- JSON APIs --------
    @app.get('/api/books')
    def api_books():
        books = Book.query.order_by(Book.id).all()
        return jsonify([{'id': b.id, 'title': b.title, 'author': b.author, 'isbn': b.isbn, 'copies': b.copies, 'qr_path': b.qr_path} for b in books])

    @app.post('/api/books')
    def api_books_create():
        data = request.get_json(force=True)
        b = Book(title=data['title'], author=data['author'], isbn=data['isbn'], copies=int(data.get('copies', 1)))
        db.session.add(b)
        db.session.commit()
        payload = {'type': 'book', 'id': b.id, 'isbn': b.isbn, 'title': b.title}
        filename = f"book_{b.id}.png"
        b.qr_path = _generate_qr(filename, payload)
        db.session.commit()
        return jsonify({'status': 'ok', 'id': b.id}), 201

    @app.get('/api/members')
    def api_members():
        members = Member.query.order_by(Member.id).all()
        return jsonify([{'id': m.id, 'name': m.name, 'email': m.email, 'qr_path': m.qr_path} for m in members])

    @app.post('/api/members')
    def api_members_create():
        data = request.get_json(force=True)
        m = Member(name=data['name'], email=data['email'])
        db.session.add(m)
        db.session.commit()
        payload = {'type': 'member', 'id': m.id, 'name': m.name}
        filename = f"member_{m.id}.png"
        m.qr_path = _generate_qr(filename, payload)
        db.session.commit()
        return jsonify({'status': 'ok', 'id': m.id}), 201

    @app.get('/api/transactions')
    def api_transactions():
        tx = Transaction.query.order_by(Transaction.id.desc()).all()
        def row(t: Transaction):
            return {
                'id': t.id,
                'book_id': t.book_id,
                'member_id': t.member_id,
                'borrowed_at': t.borrowed_at.isoformat(),
                'returned_at': t.returned_at.isoformat() if t.returned_at else None
            }
        return jsonify([row(t) for t in tx])

    @app.post('/api/borrow')
    def api_borrow():
        data = request.get_json(force=True)
        return _borrow(int(data['book_id']), int(data['member_id']))

    @app.post('/api/return')
    def api_return():
        data = request.get_json(force=True)
        return _return(int(data['book_id']))

    # ---- Internal ops shared by HTML+API ----
    def _generate_qr(filename: str, payload: dict):
        qrd = os.path.join(app.static_folder, 'qrcodes')
        os.makedirs(qrd, exist_ok=True)
        img = qrcode.make(payload)
        path = os.path.join(qrd, filename)
        img.save(path)
        return filename

    def _borrow(book_id: int, member_id: int):
        book = Book.query.get(book_id)
        member = Member.query.get(member_id)
        if not book or not member:
            return jsonify({'status': 'error', 'message': 'Invalid book or member ID'}), 400

        # available copies (copies - active borrows)
        active = Transaction.query.filter_by(book_id=book_id, returned_at=None).count()
        if active >= book.copies:
            return jsonify({'status': 'error', 'message': 'No copies available'}), 400

        t = Transaction(book_id=book_id, member_id=member_id)
        db.session.add(t)
        db.session.commit()
        flash('Borrow successful', 'success')
        return jsonify({'status': 'ok', 'transaction_id': t.id, 'borrowed_at': t.borrowed_at.isoformat()})

    def _return(book_id: int):
        # find latest active borrow for this book
        t = Transaction.query.filter_by(book_id=book_id, returned_at=None).order_by(Transaction.id.desc()).first()
        if not t:
            return jsonify({'status': 'error', 'message': 'No active borrow for this book'}), 400
        t.returned_at = datetime.utcnow()
        db.session.commit()
        flash('Return successful', 'success')
        return jsonify({'status': 'ok', 'transaction_id': t.id, 'returned_at': t.returned_at.isoformat()})

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)
