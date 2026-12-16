import datetime
from pathlib import Path
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, joinedload
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, func

BASE_DIR = Path(__file__).parent

app = Flask(__name__)
app.json.ensure_ascii = False
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{BASE_DIR / 'main.db'}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
db.init_app(app)
migrate = Migrate(app, db)

#  Модельи

class AuthorModel(db.Model):
    __tablename__ = 'authors'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), index=True, unique=True)
    surname: Mapped[str] = mapped_column(String(32), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False
    )
    quotes: Mapped[list['QuoteModel']] = relationship(
        back_populates='author', lazy='dynamic', cascade="all, delete-orphan"
    )

    def __init__(self, name, surname=None):
        self.name = name
        self.surname = surname
        self.is_deleted = False

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "surname": self.surname
        }


class QuoteModel(db.Model):
    __tablename__ = 'quotes'

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey('authors.id'))
    author: Mapped['AuthorModel'] = relationship(back_populates='quotes')
    text: Mapped[str] = mapped_column(String(255))
    rating: Mapped[int] = mapped_column(
        Integer, default=1, server_default="1", nullable=False
    )
    created: Mapped[datetime.datetime] = mapped_column(
        DateTime(), server_default=func.now()
    )

    def __init__(self, author, text, rating=1):
        self.author = author
        self.text = text
        self.rating = rating

    def to_dict(self):
        return {
            "id": self.id,
            "author": self.author.to_dict(),
            "text": self.text,
            "rating": self.rating,
            "created": self.created.strftime("%d.%m.%Y") if self.created else None
        }

# МАРШРУТЫ ДЛЯ АВТОРОВ 

# получаем список авторов и сорт.
@app.route("/authors", methods=["GET"])
def get_authors():
    query = db.select(AuthorModel).where(AuthorModel.is_deleted == False)
    
    sort_param = request.args.get("sort")
    if sort_param:
        for field in sort_param.split(","):
            field = field.strip()
            if field == "name":
                query = query.order_by(AuthorModel.name)
            elif field == "surname":
                query = query.order_by(AuthorModel.surname)
                
    authors = db.session.scalars(query).all()
    return jsonify([a.to_dict() for a in authors]), 200

# получаем всех удаленных авторов
@app.route("/authors/deleted", methods=["GET"])
def get_deleted_authors():
    query = db.select(AuthorModel).where(AuthorModel.is_deleted == True)
    authors = db.session.scalars(query).all()
    return jsonify([a.to_dict() for a in authors]), 200

# получаем автора по id
@app.route("/authors/<int:author_id>", methods=["GET"])
def get_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None or author.is_deleted:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    return jsonify(author.to_dict()), 200

# создаем автора
@app.route("/authors", methods=["POST"])
def create_author():
    author_data = request.json
    author = AuthorModel(
        name=author_data["name"],
        surname=author_data.get("surname")
    )
    db.session.add(author)
    db.session.commit()
    return jsonify(author.to_dict()), 201

# меняем автора
@app.route("/authors/<int:author_id>", methods=["PUT"])
def edit_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None or author.is_deleted:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    data = request.json
    if "name" in data:
        author.name = data["name"]
    if "surname" in data:
        author.surname = data["surname"]
    db.session.commit()
    return jsonify(author.to_dict()), 200

# Мягкое удаление автора c подписью "Удален"
@app.route("/authors/<int:author_id>", methods=["DELETE"])
def delete_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None or author.is_deleted:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    author.is_deleted = True
    db.session.commit()
    return jsonify({"message": f"Author with id={author_id} marked as deleted"}), 200

# Восстановление удаленного автора
@app.route("/authors/<int:author_id>/restore", methods=["PUT"])
def restore_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None or not author.is_deleted:
        return jsonify({"error": f"Deleted author with id={author_id} not found"}), 404
    author.is_deleted = False
    db.session.commit()
    return jsonify(author.to_dict()), 200

#  МАРШРУТЫ ДЛЯ ЦИТАТ

# Получить все цитаты
@app.route("/quotes", methods=["GET"])
def get_quotes():
    query = db.select(QuoteModel).options(joinedload(QuoteModel.author)).join(AuthorModel).where(AuthorModel.is_deleted == False)
    rating = request.args.get("rating")
    if rating:
        query = query.where(QuoteModel.rating == int(rating))
    quotes = db.session.scalars(query).all()
    return jsonify([q.to_dict() for q in quotes]), 200

# Получить цитаты конкретног автора
@app.route("/authors/<int:author_id>/quotes", methods=["GET"])
def get_author_quotes(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None or author.is_deleted:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    quotes = author.quotes.all()
    return jsonify([q.to_dict() for q in quotes]), 200

# Получить цитату по id 
@app.route("/quotes/<int:quote_id>", methods=["GET"])
def get_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None or quote.author.is_deleted:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    return jsonify(quote.to_dict()), 200

# Создать цитату с проверкой
@app.route("/authors/<int:author_id>/quotes", methods=["POST"])
def create_quote(author_id: int):
    author = db.session.get(AuthorModel, author_id)
    if author is None or author.is_deleted:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    
    new_quote = request.json
    rating = new_quote.get("rating", 1)
    if not isinstance(rating, int) or not (1 <= rating <= 5):
        return jsonify({"error": "Rating must be an integer between 1 and 5"}), 400

    q = QuoteModel(author, new_quote["text"], rating)
    db.session.add(q)
    db.session.commit()
    return jsonify(q.to_dict()), 201

# Изменить цитату по id
@app.route("/quotes/<int:quote_id>", methods=["PUT"])
def edit_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None or quote.author.is_deleted:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    
    data = request.json
    if "text" in data:
        quote.text = data["text"]
    if "rating" in data:
        rating = data["rating"]
        if not isinstance(rating, int) or not (1 <= rating <= 5):
            return jsonify({"error": "Rating must be an integer between 1 and 5"}), 400
        quote.rating = rating
        
    db.session.commit()
    return jsonify(quote.to_dict()), 200

# Увеличить рейтинг цитаты на +1 
@app.route("/quotes/<int:quote_id>/rate_up", methods=["PUT"])
def rate_up_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None or quote.author.is_deleted:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    if quote.rating < 5:
        quote.rating += 1
        db.session.commit()
    return jsonify(quote.to_dict()), 200

# Уменьшить рейтинг цитаты на -1 
@app.route("/quotes/<int:quote_id>/rate_down", methods=["PUT"])
def rate_down_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None or quote.author.is_deleted:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    if quote.rating > 1:
        quote.rating -= 1
        db.session.commit()
    return jsonify(quote.to_dict()), 200

# Удалить цитату по id
@app.route("/quotes/<int:quote_id>", methods=["DELETE"])
def delete_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None or quote.author.is_deleted:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    db.session.delete(quote)
    db.session.commit()
    return jsonify({"message": f"Quote with id={quote_id} has deleted"}), 200

if __name__ == "__main__":
    app.run(debug=True)
