import os
import hmac

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timezone

from database import get_connection, initialize_database


app = Flask(__name__)

# CORS configuration
allowed_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173"
).split(",")

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [origin.strip() for origin in allowed_origins]
        }
    }
)

CATEGORIES = [
    "Battery", "Cable", "Keyboard",
    "Laptop", "Mobile", "Mouse", "PCB"
]

# Optional API key for hardware-agent requests
DEVICE_API_KEY = os.getenv("DEVICE_API_KEY")

initialize_database()


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "project": "E-Waste Intelligence",
        "status": "running"
    })


@app.route("/api/status", methods=["GET"])
def status():
    return jsonify({
        "server": "online",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


@app.route("/api/inventory", methods=["GET"])
def inventory():
    connection = get_connection()

    try:
        rows = connection.execute(
            "SELECT * FROM inventory ORDER BY category"
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        connection.close()


@app.route("/api/sort", methods=["POST"])
def sort_item():

    # Verify hardware-agent API key when configured
    if DEVICE_API_KEY:
        provided_key = request.headers.get("X-API-Key", "")

        if not hmac.compare_digest(provided_key, DEVICE_API_KEY):
            return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    category = data.get("category")
    confidence = data.get("confidence")

    if category not in CATEGORIES:
        return jsonify({"error": "Invalid category"}), 400

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid confidence"}), 400

    if not 0 <= confidence <= 100:
        return jsonify({"error": "Invalid confidence"}), 400

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO inventory (category, quantity)
            VALUES (?, 1)
            ON CONFLICT(category)
            DO UPDATE SET
                quantity = quantity + 1,
                updated_at = CURRENT_TIMESTAMP
        """, (category,))

        connection.execute("""
            INSERT INTO sorting_history (category, confidence)
            VALUES (?, ?)
        """, (category, confidence))

        connection.commit()

    finally:
        connection.close()

    return jsonify({
        "message": "Sorting event recorded",
        "category": category,
        "confidence": confidence
    }), 201


@app.route("/api/history", methods=["GET"])
def history():
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT * FROM sorting_history
            ORDER BY sorted_at DESC
        """).fetchall()

        return jsonify([dict(row) for row in rows])

    finally:
        connection.close()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5001,
        debug=True
    )