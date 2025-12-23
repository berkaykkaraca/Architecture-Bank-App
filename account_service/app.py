from flask import Flask, request, jsonify
from flask_cors import CORS  # UPDATE: For UI communication

app = Flask(__name__)
CORS(app)  # UPDATE: CORS Active

# Virtual state of service (Initially healthy)
IS_HEALTHY = True

# Our simple database
ACCOUNTS = {
    "1": {"name": "Berkay Kaan Karaca", "balance": 5000},
    "2": {"name": "Kıvanç Terzioğlu", "balance": 12000},
}

# --- UPDATED PARTS (FOR CONTROL PANEL) ---


@app.route("/health", methods=["GET"])
def health_check():
    """Where UI checks if service is up"""
    if IS_HEALTHY:
        return jsonify({"status": "UP"}), 200
    else:
        return jsonify({"status": "DOWN"}), 503


@app.route("/toggle-crash", methods=["POST"])
def toggle_crash():
    """Triggered when KILL button is pressed in UI"""
    global IS_HEALTHY
    IS_HEALTHY = not IS_HEALTHY
    state = "RUNNING" if IS_HEALTHY else "CRASHED (Simulated)"
    print(f"[Account Service] STATE CHANGED: {state}")
    return jsonify({"status": "Changed", "is_healthy": IS_HEALTHY}), 200


# ----------------------------------------------------


@app.route("/account/<user_id>", methods=["GET"])
def get_balance(user_id):
    if not IS_HEALTHY:
        return jsonify({"error": "Service Down"}), 503  # Crash Simulation

    account = ACCOUNTS.get(user_id)
    if account:
        return jsonify(account), 200
    return jsonify({"error": "User not found"}), 404


@app.route("/withdraw", methods=["POST"])
def withdraw():
    # HEALTH CHECK FIRST
    if not IS_HEALTHY:
        print("[Account Service] REQUEST REJECTED: Service is down.")
        return jsonify({"error": "Service Down"}), 503

    data = request.json
    user_id = data.get("user_id")
    amount = data.get("amount")

    print(
        f"[Account Service] Attempting to withdraw {amount} from account {user_id}..."
    )

    if user_id not in ACCOUNTS:
        return jsonify({"success": False, "message": "User not found"}), 404

    if ACCOUNTS[user_id]["balance"] >= amount:
        ACCOUNTS[user_id]["balance"] -= amount
        new_balance = ACCOUNTS[user_id]["balance"]
        print(f"[Account Service] Success! New balance: {new_balance}")
        return jsonify({"success": True, "new_balance": new_balance}), 200
    else:
        print("[Account Service] Insufficient funds!")
        return jsonify({"success": False, "message": "Insufficient funds"}), 400


if __name__ == "__main__":
    app.run(port=5002, debug=True)
