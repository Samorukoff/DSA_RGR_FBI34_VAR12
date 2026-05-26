import requests
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import config
import db

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

OPERATION_TYPES = ("доход", "расход")


def go_login_if_guest():
    if "user_id" not in session:
        return redirect(url_for("login_page"))


def add_user(login, password):
    login = login.strip()
    if login == "" or password == "":
        return "Введите логин и пароль"
    if db.find_user_by_name(login):
        return "Такой логин уже есть"
    db.create_user(login, generate_password_hash(password))
    return None


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("operations_page"))
    return redirect(url_for("login_page"))


@app.route("/reg", methods=["POST"])
def register_api():
    data = request.get_json() or {}
    login = data.get("login", "")
    password = data.get("password", "")

    error = add_user(login, password)
    if error:
        return jsonify({"error": error}), 400

    user = db.find_user_by_name(login.strip())
    return jsonify({"message": "OK", "user_id": user["id"]}), 200


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        error = add_user(request.form.get("login", ""), request.form.get("password", ""))
        if error:
            flash(error, "error")
        else:
            flash("Аккаунт создан", "success")
            return redirect(url_for("login_page"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        user = db.find_user_by_name(login)

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("operations_page"))

        flash("Неверный логин или пароль", "error")

    return render_template("login.html")


@app.route("/add_operation", methods=["GET", "POST"])
def add_operation():
    if request.method == "POST" and request.is_json:
        return add_operation_json()

    check = go_login_if_guest()
    if check:
        return check

    user_id = session["user_id"]
    categories = db.get_categories_by_user(user_id)

    if request.method == "POST":
        type_op = request.form.get("type_operation")
        sum_text = request.form.get("sum", "")
        date = request.form.get("date")
        category_id = int(request.form.get("category_id", 0))

        error = save_operation(user_id, type_op, sum_text, date, category_id)
        if error:
            flash(error, "error")
        else:
            flash("Операция добавлена", "success")
            return redirect(url_for("operations_page"))

    return render_template("add_operation.html", categories=categories)


def save_operation(user_id, type_op, sum_text, date, category_id):
    if type_op not in OPERATION_TYPES:
        return "Выберите доход или расход"
    if date == "" or category_id == 0:
        return "Заполните все поля"
    if not db.category_belongs_to_user(category_id, user_id):
        return "Нет такой категории"
    try:
        sum_rub = float(sum_text.replace(",", "."))
    except ValueError:
        return "Неверная сумма"

    db.create_operation(date, sum_rub, user_id, type_op, category_id)
    return None


def add_operation_json():
    data = request.get_json() or {}
    user_id = data.get("user_id")
    type_op = data.get("type_operation")
    sum_text = str(data.get("sum", ""))
    date = data.get("date")
    category_id = int(data.get("category_id") or 0)

    if not db.find_user_by_id(user_id):
        return jsonify({"error": "Нет пользователя"}), 400

    error = save_operation(user_id, type_op, sum_text, date, category_id)
    if error:
        return jsonify({"error": error}), 400

    return jsonify({"message": "OK"}), 200


@app.route("/operations")
def operations_page():
    check = go_login_if_guest()
    if check:
        return check

    currency = request.args.get("currency", "RUB").upper()
    if currency not in ("RUB", "EUR", "USD"):
        currency = "RUB"

    try:
        rows = db.get_operations_by_user(session["user_id"])
        table = make_operations_table(rows, currency)
    except Exception:
        return "Internal Server Error", 500

    return render_template("operations.html", operations=table, currency=currency)


def make_operations_table(rows, currency):
    rate = 1
    if currency == "EUR" or currency == "USD":
        response = requests.get(
            config.RATE_SERVICE_URL + "/rate",
            params={"currency": currency},
            timeout=5,
        )
        response.raise_for_status()
        rate = float(response.json()["rate"])

    table = []
    for row in rows:
        sum_rub = float(row["sum"])
        if currency == "RUB":
            sum_show = sum_rub
        else:
            sum_show = round(sum_rub / rate, 2)

        table.append({
            "date": row["date"],
            "type_operation": row["type_operation"],
            "sum": sum_show,
        })

    return table


@app.route("/add_category", methods=["GET", "POST"])
def add_category_page():
    check = go_login_if_guest()
    if check:
        return check

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name == "":
            flash("Введите название", "error")
        else:
            db.create_category(name, session["user_id"])
            flash("Категория сохранена", "success")

    return render_template("add_category.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
