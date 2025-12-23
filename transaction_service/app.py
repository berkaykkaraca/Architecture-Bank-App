from flask import Flask, request, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

# Addresses of other services
FRAUD_SERVICE_URL = "http://localhost:5001/check"
ACCOUNT_SERVICE_URL = "http://localhost:5002/withdraw"

# Virtual state of the service
IS_HEALTHY = True

# --- UPDATED PARTS ---


@app.route("/health", methods=["GET"])
def health_check():
    if IS_HEALTHY:
        return jsonify({"status": "UP"}), 200
    else:
        return jsonify({"status": "DOWN"}), 503


@app.route("/toggle-crash", methods=["POST"])
def toggle_crash():
    global IS_HEALTHY
    IS_HEALTHY = not IS_HEALTHY
    state = "RUNNING" if IS_HEALTHY else "CRASHED (Simulated)"
    print(f"[Transaction Service] STATE CHANGED: {state}")
    return jsonify({"status": "Changed", "is_healthy": IS_HEALTHY}), 200


# -----------------------------


@app.route("/transfer", methods=["POST"])
def process_transaction():
    # If Transaction service is down, it can't do anything
    if not IS_HEALTHY:
        return (
            jsonify({"status": "error", "reason": "Transaction Service is DOWN"}),
            503,
        )

    data = request.json
    user_id = data.get("user_id")
    amount = float(data.get("amount"))

    print(f"\n[Transaction] Request: user={user_id}, amount={amount}")

    # 1️⃣ FRAUD CHECK
    try:
        # Added timeout: Don't wait forever if service is truly down
        fraud_response = requests.post(
            FRAUD_SERVICE_URL, json={"amount": amount}, timeout=2
        )

        # If Fraud service returns 503 (Service Unavailable) (Our Kill Switch)
        if fraud_response.status_code == 503:
            print("[Transaction] ERROR: Fraud service returned 'Service Down'.")
            return (
                jsonify(
                    {
                        "status": "error",
                        "reason": "Fraud Service is currently DOWN (Simulated)",
                        "error_service": "fraud",
                    }
                ),
                503,
            )

        fraud_data = fraud_response.json()

        if fraud_data.get("is_fraud"):
            return (
                jsonify(
                    {
                        "status": "error",
                        "reason": "Security Block: " + fraud_data["reason"],
                    }
                ),
                403,
            )

    except requests.exceptions.RequestException:
        print("[Transaction] ERROR: Fraud service unreachable!")
        return (
            jsonify(
                {
                    "status": "error",
                    "reason": "Fraud Connection Failed",
                    "error_service": "fraud",
                }
            ),
            503,
        )

    # 2️⃣ WITHDRAW FROM ACCOUNT
    try:
        account_response = requests.post(
            ACCOUNT_SERVICE_URL, json={"user_id": user_id, "amount": amount}, timeout=2
        )

        # If Account service returns 503
        if account_response.status_code == 503:
            print("[Transaction] ERROR: Account service returned 'Service Down'.")
            return (
                jsonify(
                    {
                        "status": "error",
                        "reason": "Account Service is currently DOWN (Simulated)",
                        "error_service": "account",
                    }
                ),
                503,
            )

        account_data = account_response.json()

        if account_response.status_code == 200:
            return (
                jsonify(
                    {"status": "success", "new_balance": account_data["new_balance"]}
                ),
                200,
            )

        elif account_response.status_code == 400:
            return (
                jsonify(
                    {
                        "status": "error",
                        "reason": account_data.get("message", "Transaction rejected"),
                    }
                ),
                400,
            )

        else:
            return (
                jsonify({"status": "error", "reason": "Account service unknown error"}),
                500,
            )

    except requests.exceptions.RequestException:
        print("[Transaction] ERROR: Account service unreachable!")
        return (
            jsonify(
                {
                    "status": "error",
                    "reason": "Account Connection Failed",
                    "error_service": "account",
                }
            ),
            503,
        )


if __name__ == "__main__":
    app.run(port=5003, debug=True)
