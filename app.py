from typing import Any
from flask import Flask, jsonify, request
from random import choice

app = Flask(__name__)

about_me = {
    "name": "Людмила",
    "surname": "Носкова",
    "email": "Lyudmila0235689@yandex.ru"
}

quotes = [
   {
       "id": 3,
       "author": "Rick Cook",
       "text": "Программирование сегодня — это гонка разработчиков программ, стремящихся писать программы с большей и лучшей идиотоустойчивостью, и вселенной, которая пытается создать больше отборных идиотов. Пока вселенная побеждает."
   },
   {
       "id": 5,
       "author": "Waldi Ravens",
       "text": "Программирование на С похоже на быстрые танцы на только что отполированном полу людей с острыми бритвами в руках."
   },
   {
       "id": 6,
       "author": "Mosher’s Law of Software Engineering",
       "text": "Не волнуйтесь, если что-то не работает. Если бы всё работало, вас бы уволили."
   },
   {
       "id": 8,
       "author": "Yoggi Berra",
       "text": "В теории, теория и практика неразделимы. На практике это не так."
   },

]


@app.route("/")
def hello_world():
    return jsonify(data="Hello, World!"), 200

@app.route("/about")
def about():
    return jsonify(about_me), 200

@app.route("/quotes")
def get_quotes():
    return quotes

@app.route("/params/<value>")
def param_example(value):
    return jsonify(param=value)

@app.route("/quotes/<int:quote_id>")
def get_quote(quote_id):
    for quote in quotes:
        if quote["id"] == quote_id:
            return jsonify(quote), 200
    return {"error": f"Quote with id={quote_id} not found"}, 404

@app.get("/quotes/count")
def quotes_count():
    return jsonify(count=len(quotes))

@app.route("/quotes/random", methods=["GET"])
def random_quote():
    return jsonify(choice(quotes))

@app.route("/quotes", methods=['POST'])
def create_quote():
    new_quote = request.json
    last_quote = quotes[-1]
    new_id = last_quote["id"] + 1
    new_quote["id"] = new_id
    quotes.append(new_quote)
    return jsonify(new_quote), 201

@app.route("/quotes/<int:quote_id>", methods=["DELETE"])
def delete_quote(quote_id):
    for quote in quotes:
        if quote["id"] == quote_id:
            quotes.remove(quote)
            return jsonify({"message": f"Quote with id={quote_id} has deleted"}), 200
    return {"error": f"Quote with id={quote_id} not found"}, 404

@app.route("/quotes/<int:quote_id>", methods=['PUT'])
def edit_quote(quote_id):
    new_data = request.json
    for quote in quotes:
        if quote["id"] == quote_id:
            if "author" in new_data:
                quote["author"] = new_data["author"]
            if "text" in new_data:
                quote["text"] = new_data["text"]
            return jsonify(quote), 200
    return {"error": f"Quote with id={quote_id} not found"}, 404


if __name__=="__main__":
    app.run(debug=True) 