import sqlite3
from pathlib import Path

from flask import Flask, request, jsonify, render_template
import util

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "predictions.db"

# Load model
util.load_saved_artifacts()


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location TEXT NOT NULL,
                total_sqft REAL NOT NULL,
                bhk INTEGER NOT NULL,
                bath INTEGER NOT NULL,
                estimated_price REAL NOT NULL,
                price_per_sqft REAL NOT NULL,
                monthly_emi REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


def parse_prediction_payload():
    payload = request.get_json(silent=True) or request.form
    errors = {}

    def read_float(name, label, minimum=None, maximum=None):
        raw_value = payload.get(name)
        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            errors[name] = f"{label} must be a valid number."
            return None
        if minimum is not None and value < minimum:
            errors[name] = f"{label} must be at least {minimum}."
        if maximum is not None and value > maximum:
            errors[name] = f"{label} must be no more than {maximum}."
        return value

    def read_int(name, label, minimum=None, maximum=None):
        value = read_float(name, label, minimum, maximum)
        return None if value is None else int(value)

    total_sqft = read_float("total_sqft", "Area", 300, 10000)
    bhk = read_int("bhk", "BHK", 1, 10)
    bath = read_int("bath", "Bathrooms", 1, 10)
    location = (payload.get("location") or "").strip().lower()

    if not location:
        errors["location"] = "Location is required."
    elif location not in util.get_location_names():
        errors["location"] = "Choose a supported Bangalore location."

    if errors:
        return None, errors

    return {
        "total_sqft": total_sqft,
        "bhk": bhk,
        "bath": bath,
        "location": location
    }, None


def save_prediction(features, breakdown):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO predictions (
                location, total_sqft, bhk, bath, estimated_price, price_per_sqft, monthly_emi
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            features["location"],
            features["total_sqft"],
            features["bhk"],
            features["bath"],
            breakdown["estimated_price"],
            breakdown["price_per_sqft"],
            breakdown["monthly_emi"]
        ))


@app.route('/')
def home():
    return render_template("index.html")


@app.route('/api/health')
def health():
    return jsonify({
        "status": "ok",
        "locations_loaded": len(util.get_location_names())
    })


@app.route('/api/get_location_names')
def get_location_names():
    response = jsonify({
        'locations': util.get_location_names(),
        'count': len(util.get_location_names())
    })

    response.headers.add('Access-Control-Allow-Origin', '*')

    return response


@app.route('/api/location_insights')
def location_insights():
    return jsonify(util.get_location_insights())


@app.route('/api/predict_home_price', methods=['POST'])
def predict_home_price():
    features, errors = parse_prediction_payload()
    if errors:
        return jsonify({
            "message": "Please fix the highlighted fields.",
            "errors": errors
        }), 400

    breakdown = util.get_price_breakdown(**features)
    save_prediction(features, breakdown)

    response = jsonify({
        **breakdown,
        "input": features
    })

    response.headers.add('Access-Control-Allow-Origin', '*')

    return response


@app.route('/api/recent_estimates')
def recent_estimates():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT id, location, total_sqft, bhk, bath, estimated_price, price_per_sqft, monthly_emi, created_at
            FROM predictions
            ORDER BY id DESC
            LIMIT 8
        """).fetchall()

    return jsonify({
        "items": [dict(row) for row in rows]
    })


@app.route('/api/recent_estimates', methods=['DELETE'])
def clear_recent_estimates():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM predictions")

    return jsonify({
        "message": "Prediction history cleared."
    })


init_db()


if __name__ == "__main__":
    print("Starting Python Flask Server...")
    app.run(debug=True)
