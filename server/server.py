from flask import Flask, request, jsonify

app = Flask(__name__)

data = {"name": "hello!"}

@app.route("/")
def index():
    return f"""
<h1>Water Monitor</h1>
<p>Server is running</p>
<p>{data["name"]}</p>
"""

# @app.route("/api/water", methods=["POST"])
# def recieve_water_data():
#     global data
#
#     current_data = request.get_json()
#
#     if not(current_data):
#         return jsonify({"error": "no data recieved"}), 400
#
#     data = current_data
#     print("recieved data: ", data)
#
#     return jsonify({"status": "ok"}), 200

@app.route("/api/reading", methods=["GET"])
def get_readings():
    readings = {
            "volume": "125.43",
            "flow": "2.5",
            "status": "online"
            }
    return jsonify(readings)


if __name__=="__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)


