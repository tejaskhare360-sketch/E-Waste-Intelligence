from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime

from sorting import sort_item as simulate_sort
from database import get_connection, initialize_database

app = Flask(__name__)
CORS(app)

CATEGORIES = [
    "Battery", "Cable", "Keyboard",
    "Laptop", "Mobile", "Mouse", "PCB"
]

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
        "timestamp": datetime.now().isoformat()
    })


@app.route("/api/inventory", methods=["GET"])
def inventory():
    connection = get_connection()

    rows = connection.execute(
        "SELECT * FROM inventory ORDER BY category"
    ).fetchall()

    connection.close()

    return jsonify([dict(row) for row in rows])


@app.route("/api/sort", methods=["POST"])
def sort_item():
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

    sorting_result = simulate_sort(category)

    if not sorting_result["success"]:
        return jsonify(sorting_result), 400

    connection = get_connection()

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
    connection.close()

    return jsonify({
        "message": "Sorting event recorded",
        "category": category,
        "confidence": confidence,
        "sorting": sorting_result
    }), 201


@app.route("/api/history", methods=["GET"])
def history():
    connection = get_connection()

    rows = connection.execute("""
        SELECT * FROM sorting_history
        ORDER BY sorted_at DESC
    """).fetchall()

    connection.close()

    return jsonify([dict(row) for row in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)