from flask import Flask

app = Flask(__name__)

about_me = {
    "name": "Людмила",
    "surname": "Носкова",
    "email": "Lyudmila0235689@yandex.ru"
}

@app.route("/")
def hello_world():
    return "Hello, World!"

@app.route("/about")
def about():
    return about_me

if __name__=="__main__":
    app.run(debug=True) 