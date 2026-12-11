
from flask import Flask, render_template, request, jsonify
from kafka import KafkaProducer
import json

app = Flask(__name__)

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda x: json.dumps(x).encode("utf-8")
)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/track", methods=["POST"])
def track_event():
    data = request.get_json()

    producer.send("website-events", data)
    producer.flush()

    return jsonify({"status": "success"})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
