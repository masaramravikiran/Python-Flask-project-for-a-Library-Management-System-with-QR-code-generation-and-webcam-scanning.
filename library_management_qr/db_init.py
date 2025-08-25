from app import create_app
from models import db, Book, Member
import qrcode, os

app = create_app()

def gen_qr(filename: str, payload: dict):
    qrd = os.path.join(app.static_folder, 'qrcodes')
    os.makedirs(qrd, exist_ok=True)
    img = qrcode.make(payload)
    img.save(os.path.join(qrd, filename))
    return filename

with app.app_context():
    db.drop_all()
    db.create_all()

    books = [
        Book(title='Clean Code', author='Robert C. Martin', isbn='9780132350884', copies=3),
        Book(title='Introduction to Algorithms', author='Cormen et al.', isbn='9780262046305', copies=2),
        Book(title='Fluent Python', author='Luciano Ramalho', isbn='9781492056355', copies=2),
    ]
    members = [
        Member(name='Alice Johnson', email='alice@example.com'),
        Member(name='Bob Singh', email='bob@example.com'),
        Member(name='Chandni Rao', email='chandni@example.com'),
    ]
    db.session.add_all(books + members)
    db.session.commit()

    # Generate QR codes
    for b in Book.query.all():
        b.qr_path = gen_qr(f"book_{b.id}.png", {'type':'book','id':b.id,'isbn':b.isbn,'title':b.title})
    for m in Member.query.all():
        m.qr_path = gen_qr(f"member_{m.id}.png", {'type':'member','id':m.id,'name':m.name})
    db.session.commit()

    print("Database initialized. Seeded sample data and QR codes.")
