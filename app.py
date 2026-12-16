from pathlib import Path
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey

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


# Модель Автора
class AuthorModel(db.Model):
    __tablename__ = 'authors'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), index=True, unique=True)
    surname: Mapped[str] = mapped_column(String(32), nullable=True)  # <-- Новое поле
    quotes: Mapped[list['QuoteModel']] = relationship(
        back_populates='author', lazy='dynamic', cascade="all, delete-orphan"
    )

    def __init__(self, name, surname=None):
        self.name = name
        self.surname = surname

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "surname": self.surname
        }



# Модель Цитаты 
class QuoteModel(db.Model):
    __tablename__ = 'quotes'

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey('authors.id'))
    author: Mapped['AuthorModel'] = relationship(back_populates='quotes')
    text: Mapped[str] = mapped_column(String(255))
    rating: Mapped[int] = mapped_column(Integer, default=1)

    def __init__(self, author, text, rating=1):
        self.author = author
        self.text = text
        self.rating = rating

    def to_dict(self):
        return {
            "id": self.id,
            "author": self.author.to_dict(),
            "text": self.text,
            "rating": self.rating
        }


#  МАРШРУТЫ ДЛЯ АВТОРОВ

@app.route("/authors", methods=["GET"])
def get_authors():
    authors = db.session.scalars(db.select(AuthorModel)).all()
    return jsonify([a.to_dict() for a in authors]), 200


@app.route("/authors/<int:author_id>", methods=["GET"])
def get_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    return jsonify(author.to_dict()), 200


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


@app.route("/authors/<int:author_id>", methods=["PUT"])
def edit_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    data = request.json
    if "name" in data:
        author.name = data["name"]
    if "surname" in data:
        author.surname = data["surname"]
    db.session.commit()
    return jsonify(author.to_dict()), 200


@app.route("/authors/<int:author_id>", methods=["DELETE"])
def delete_author(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    db.session.delete(author)
    db.session.commit()
    return jsonify({"message": f"Author with id={author_id} has deleted"}), 200


#  МАРШРУТЫ ДЛЯ ЦИТАТ 

# Получить все цитаты 
@app.route("/quotes", methods=["GET"])
def get_quotes():
    query = db.select(QuoteModel)
    rating = request.args.get("rating")
    if rating:
        query = query.where(QuoteModel.rating == int(rating))
    quotes = db.session.scalars(query).all()
    return jsonify([q.to_dict() for q in quotes]), 200


# все цитаты конкретного автора
@app.route("/authors/<int:author_id>/quotes", methods=["GET"])
def get_author_quotes(author_id):
    author = db.session.get(AuthorModel, author_id)
    if author is None:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    quotes = author.quotes.all()
    return jsonify([q.to_dict() for q in quotes]), 200


# Получить цитату по id
@app.route("/quotes/<int:quote_id>", methods=["GET"])
def get_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    return jsonify(quote.to_dict()), 200


# Создать цитату для конкретного автора
@app.route("/authors/<int:author_id>/quotes", methods=["POST"])
def create_quote(author_id: int):
    author = db.session.get(AuthorModel, author_id)
    if author is None:
        return jsonify({"error": f"Author with id={author_id} not found"}), 404
    new_quote = request.json
    q = QuoteModel(author, new_quote["text"], new_quote.get("rating", 1))
    db.session.add(q)
    db.session.commit()
    return jsonify(q.to_dict()), 201


# Изменить цитату по id
@app.route("/quotes/<int:quote_id>", methods=["PUT"])
def edit_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    data = request.json
    if "text" in data:
        quote.text = data["text"]
    if "rating" in data:
        quote.rating = data["rating"]
    db.session.commit()
    return jsonify(quote.to_dict()), 200


# Удалить цитату по id
@app.route("/quotes/<int:quote_id>", methods=["DELETE"])
def delete_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    db.session.delete(quote)
    db.session.commit()
    return jsonify({"message": f"Quote with id={quote_id} has deleted"}), 200


if __name__ == "__main__":
    app.run(debug=True)
