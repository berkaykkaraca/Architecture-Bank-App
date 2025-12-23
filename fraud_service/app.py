from flask import Flask, request, jsonify
from flask_cors import CORS  # Add to allow UI access

app = Flask(__name__)
CORS(app)  # UPDATE: CORS added

LIMIT = 10000
IS_HEALTHY = True  # UPDATE: Service status


# UPDATE: Health check
@app.route("/health", methods=["GET"])
def health_check():
    if IS_HEALTHY:
        return jsonify({"status": "UP"}), 200
    else:
        return jsonify({"status": "DOWN"}), 503


# UPDATE: Chaos mode (Simulate service crash/recover)
@app.route("/toggle-crash", methods=["POST"])
def toggle_crash():
    global IS_HEALTHY
    IS_HEALTHY = not IS_HEALTHY
    state = "RUNNING" if IS_HEALTHY else "CRASHED"
    print(f"[Fraud Service] State changed: {state}")
    return jsonify({"status": "Changed", "is_healthy": IS_HEALTHY}), 200


@app.route("/check", methods=["POST"])
def check_fraud():
    # UPDATE: If service is "crashed", do not respond
    if not IS_HEALTHY:
        return jsonify({"error": "Service Unavailable"}), 503

    data = request.json
    amount = data.get("amount")
    print(f"[Fraud Service] Checking. Amount: {amount}")

    if amount > LIMIT:
        return jsonify({"is_fraud": True, "reason": "Amount is over limit!"}), 200
    else:
        return jsonify({"is_fraud": False, "reason": "Transaction safe."}), 200


if __name__ == "__main__":
    app.run(port=5001, debug=True)
