import base64
import json
import socket
import threading

from flask import Flask, jsonify, render_template, request

from command_builder import build_command_with_debug


BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 9081
SOCKET_TIMEOUT_SECONDS = 3

app = Flask(__name__)

backend_socket = None
socket_lock = threading.Lock()


def init_backend_connection(host=BACKEND_HOST, port=BACKEND_PORT):
    """Connect the Flask app to the local TCP control backend."""
    global backend_socket
    close_backend_connection()

    candidate = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    candidate.settimeout(SOCKET_TIMEOUT_SECONDS)
    try:
        candidate.connect((host, port))
    except OSError as exc:
        candidate.close()
        print(f"Failed to connect backend {host}:{port}: {exc}")
        return False

    backend_socket = candidate
    print(f"Connected to backend {host}:{port}")
    return True


def close_backend_connection():
    global backend_socket
    if backend_socket is None:
        return
    try:
        backend_socket.close()
    except OSError:
        pass
    backend_socket = None


def send_cmd_to_backend(cmd_dict):
    """Send one JSON command to TCPServer and return the decoded response."""
    global backend_socket
    with socket_lock:
        if backend_socket is None and not init_backend_connection():
            return {"error": "backend is not connected"}

        try:
            payload = json.dumps(cmd_dict, ensure_ascii=False).encode("utf-8")
            backend_socket.sendall(payload)
            receive_data = backend_socket.recv(65536)
            if not receive_data:
                close_backend_connection()
                return {"error": "backend connection closed"}
            return json.loads(receive_data.decode("utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            close_backend_connection()
            return {"error": str(exc)}


@app.route("/")
def index():
    return render_template("index1.html")


@app.route("/api/health", methods=["GET"])
def health():
    response = send_cmd_to_backend({"get_clients": None})
    return jsonify({
        "web": "ok",
        "backend": "error" not in response,
        "detail": response,
    })


@app.route("/api/get_clients", methods=["GET"])
def get_clients():
    response = send_cmd_to_backend({"get_clients": None})

    if "get_clients" in response and isinstance(response["get_clients"], str):
        try:
            response["get_clients"] = json.loads(response["get_clients"])
        except json.JSONDecodeError as exc:
            return jsonify({"error": f"invalid backend clients payload: {exc}"}), 502

    return jsonify(response)


@app.route("/api/send_command", methods=["POST"])
def send_command():
    data = request.get_json(silent=True) or {}
    client_id = data.get("client_id")
    command_type = data.get("command_type")

    if not client_id:
        return jsonify({"error": "missing client_id"}), 400
    if not command_type:
        return jsonify({"error": "missing command_type"}), 400

    try:
        command_data = build_command_with_debug(
            command_type,
            count=data.get("count", 1),
            steps=data.get("steps", 6200),
        )
        raw_cmd = command_data["raw_cmd"]
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    base64_cmd = base64.b64encode(raw_cmd).decode("utf-8")
    cmd = {
        "client_cmd": {
            client_id: base64_cmd,
        },
    }
    response = send_cmd_to_backend(cmd)
    response["debug"] = {
        **command_data["debug"],
        "b_base64": base64_cmd,
    }
    status_code = 502 if "error" in response else 200
    return jsonify(response), status_code


if __name__ == "__main__":
    init_backend_connection()
    app.run(host="0.0.0.0", port=5000, debug=False)
