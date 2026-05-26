from flask import Flask, jsonify, request

app = Flask(__name__)

RATES = {"USD": 100.01, "EUR": 110.50}


@app.get("/rate")
def rate():
    currency = request.args.get("currency", "").upper()

    if currency not in RATES:
        return jsonify({"message": "UNKNOWN CURRENCY"}), 400

    return jsonify({"rate": RATES[currency]}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5051)
