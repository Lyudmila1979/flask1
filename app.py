from flask_migrate import Migrate
from pathlib import Path
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer

BASE_DIR = Path(__file__).parent

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{BASE_DIR / 'main.db'}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
db.init_app(app)
migrate = Migrate(app, db)


# Модель цитаты 
class QuoteModel(db.Model):
    __tablename__ = 'quotes'

    id: Mapped[int] = mapped_column(primary_key=True)
    author: Mapped[str] = mapped_column(String(32))
    text: Mapped[str] = mapped_column(String(255))
    rating: Mapped[int] = mapped_column(Integer, default=1)

    def __init__(self, author, text, rating=1):
        self.author = author
        self.text = text
        self.rating = rating

    def to_dict(self):
        return {
            "id": self.id,
            "author": self.author,
            "text": self.text,
            "rating": self.rating
        }

# GET 
@app.route("/quotes/", methods=["GET"])
def get_quotes():
    query = db.select(QuoteModel)
    
    author = request.args.get("author")
    rating = request.args.get("rating")
    
    if author:
        query = query.where(QuoteModel.author == author)
    if rating:
        query = query.where(QuoteModel.rating == int(rating))
        
    quotes = db.session.scalars(query).all()
    return jsonify([q.to_dict() for q in quotes]), 200

# GET 
@app.route("/quotes/<int:quote_id>", methods=["GET"])
def get_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404
    return jsonify(quote.to_dict()), 200

# POST
@app.route("/quotes/", methods=["POST"])
def create_quote():
    data = request.json
    new_quote = QuoteModel(
        author=data["author"],
        text=data["text"],
        rating=data.get("rating", 1)
    )
    db.session.add(new_quote)
    db.session.commit()
    return jsonify(new_quote.to_dict()), 201

# PUT 
@app.route("/quotes/<int:quote_id>", methods=["PUT"])
def edit_quote(quote_id):
    quote = db.session.get(QuoteModel, quote_id)
    if quote is None:
        return jsonify({"error": f"Quote with id={quote_id} not found"}), 404

    data = request.json
    if "author" in data:
        quote.author = data["author"]
    if "text" in data:
        quote.text = data["text"]
    if "rating" in data:
        quote.rating = data["rating"]

    db.session.commit()
    return jsonify(quote.to_dict()), 200

# DELETE 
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
