from flask import Flask, request, jsonify
import redis, json, os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

r = redis.Redis(
    host=os.getenv("REDIS_HOST"),
    port=int(os.getenv("REDIS_PORT")),
    password=os.getenv("REDIS_PASSWORD"),
    decode_responses=True
)

class OrderManager:
    _instance = None

    def __init__(self):
        self.orders = {}

    @staticmethod
    def get_instance():
        if not OrderManager._instance:
            OrderManager._instance = OrderManager()
        return OrderManager._instance

manager = OrderManager.get_instance()

def is_allowed(user):
    key = f"rate:{user}"
    count = r.get(key)

    if count and int(count) >= 5:
        return False

    r.incr(key)
    r.expire(key, 60)
    return True

@app.route("/orders", methods=["POST"])
def create_order():
    user = request.remote_addr

    if not is_allowed(user):
        return jsonify({"error": "Rate limit exceeded"}), 429

    data = request.json
    manager.orders[data["id"]] = data
    return jsonify({"message": "Order created"})

@app.route("/orders/<id>", methods=["GET"])
def get_order(id):
    cache_key = f"order:{id}"

    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)

    order = manager.orders.get(id)

    if order:
        r.setex(cache_key, 300, json.dumps(order))
        return order

    return jsonify({"error": "Not found"}), 404

if __name__ == "__main__":
    app.run(debug=True)
