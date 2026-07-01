import socket
import json
import base64
import threading
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# 全局 TCP 客户端和线程锁（防止多个网页请求同时读写 Socket 导致数据错乱）
backend_socket = None
socket_lock = threading.Lock()


def init_backend_connection(host='127.0.0.1', port=9081):
    """初始化与 TCPServer 后端的连接"""
    global backend_socket
    backend_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        backend_socket.connect((host, port))
        print(f"Web 服务已成功连接到后端控制端口 {host}:{port}")
    except Exception as e:
        print(f"连接后端失败，请确保 main.py (TCPServer) 已启动: {e}")


def send_cmd_to_backend(cmd_dict):
    """向 TCPServer 发送指令并获取返回结果"""
    with socket_lock:
        if not backend_socket:
            return {"error": "未连接到后端"}
        try:
            backend_socket.send(json.dumps(cmd_dict, ensure_ascii=False).encode('utf-8'))
            receive_data = backend_socket.recv(65536)
            return json.loads(receive_data.decode('utf-8'))
        except Exception as e:
            return {"error": str(e)}


@app.route('/')
def index():
    """渲染前端主页"""
    return render_template('index1.html')


@app.route('/api/get_clients', methods=['GET'])
def get_clients():
    """获取当前连接的 AGV 小车列表"""
    cmd = {'get_clients': None}
    response = send_cmd_to_backend(cmd)

    # TCPServer 返回的 get_clients 值是一个 JSON 字符串，需要二次解析
    if 'get_clients' in response and isinstance(response['get_clients'], str):
        response['get_clients'] = json.loads(response['get_clients'])

    return jsonify(response)


@app.route('/api/send_command', methods=['POST'])
def send_command():
    """向指定的 AGV 发送 Base64 编码的指令"""
    data = request.json
    client_id = data.get('client_id')
    command_type = data.get('command_type')  # 用于区分前端发来的具体指令

    if not client_id:
        return jsonify({"error": "缺少 client_id"}), 400

    # 这里先搭建框架，后续可以把 wifi.ipynb 里的具体指令全搬过来写成字典或函数
    base64_cmd = ""
    if command_type == "reset":
        # 对应复位指令
        raw_cmd = b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x92\x00\x00\x00\x77\x77'
        base64_cmd = base64.b64encode(raw_cmd).decode('utf-8')
    elif command_type == "stop":
        # 对应 stop 指令
        raw_cmd = b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x00\x00\x00\x00\x77\x77'
        base64_cmd = base64.b64encode(raw_cmd).decode('utf-8')
    else:
        return jsonify({"error": "未知的指令类型"}), 400

    cmd = {
        'client_cmd': {
            client_id: base64_cmd
        }
    }
    response = send_cmd_to_backend(cmd)
    return jsonify(response)


if __name__ == '__main__':
    # 启动前先连接 TCP 后端
    init_backend_connection()
    # 启动 Flask Web 服务 (默认监听 5000 端口)
    app.run(host='0.0.0.0', port=5000, debug=False)