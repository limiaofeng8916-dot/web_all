import socket
import threading
import time
from datetime import datetime
from queue import Queue
import tkinter as tk
import json
import base64

class ThreadedTCPServer:
    def __init__(self, host='0.0.0.0', port=9080, max_clients=10):
        """
        TCP服务端参数初始化
        :param host: 监听网卡地址
        :param port: 监听端口号
        :param max_clients: 最大允许连接数
        """
        self.host = host
        self.port = port
        self.max_clients = max_clients
        self.server_socket = None
        self.backend_socket = None
        self.client_accept_thread = None
        self.message_thread = None
        self.client_threads = {}
        self.backend_thread = None
        self.running = False
        self.backend_running = False

    def start(self):
        """
        启动TCP
        :return:
        """
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(self.max_clients)
        self.running = True

        # 消息处理线程
        self.message_thread = threading.Thread(
            target=self._message_handle,
            daemon=True
        )
        self.message_thread.start()

        print(f"服务器已启动，等待客户端连接...")
        print(f"监听地址: {self.host}:{self.port}")
        print(f"最大连接数: {self.max_clients}")

        # 监听客户端连接
        self.client_accept_thread = threading.Thread(
            target=self._accept_clients,
            daemon=True
        )
        self.client_accept_thread.start()

    def backend_start(self, backend_port=9081, max_servers=1):
        """
        启动后端线程
        :param backend_port: 后端开放端口
        :param max_servers: 最大支持后端调用数量
        :return:
        """
        self.backend_thread = threading.Thread(
            target=self._backend_handle,
            args=(backend_port, max_servers, ),
            daemon=True
        )
        self.backend_thread.start()

    def _backend_handle(self, backend_port, max_servers):
        """
        后端处理线程，最多处理来自本机端口（127.0.0.1）的单个请求
        :param backend_port: 后端开放端口
        :param max_servers: 最大支持后端调用数量
        :return:
        """
        self.backend_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.backend_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.backend_socket.bind(('127.0.0.1', backend_port))
        self.backend_socket.listen(max_servers)
        while self.running:
            print(f"后端已启动，通过localhost：{backend_port}进行TCP连接")
            backend_socket, backend_address = self.backend_socket.accept()
            print(f"后端已连接至{backend_address}")
            self.backend_running = True
            while self.backend_running:
                receive_data = backend_socket.recv(65536)
                if not receive_data:
                    break
                backend_data = self.backend_message_analysis(json.loads(receive_data.decode('utf-8')))
                backend_socket.send(backend_data)
            print(f"后端已断开与{backend_address}的连接")
            backend_socket.close()

    def send_command(self, client_id, send_data):
        """
        将要发送的数据压入指定客户端的队列
        :param client_id: 客户端id
        :param send_data: 将要发送的bytes数据
        :return:
        """
        self.client_threads[client_id]['send_queue'].put(send_data)

    def get_clients(self):
        """
        获取当前维护的设备列表
        :return: json序列化的设备列表
        """
        dict_lock = threading.Lock()
        with dict_lock:
            client_threads_snapshot = list(self.client_threads.items())
            client_dict = {}
            for key, value in client_threads_snapshot:
                client_dict[key] = {
                    'id': value['id'],
                    'address': value['address'],
                    'connected_time': value['connected_time'].isoformat(),
                    'active': value['active'],
                }
        return json.dumps(client_dict, ensure_ascii=False)

    def clear_offline_client(self):
        """
        清理所有离线的设备
        :return:
        """
        dict_lock = threading.Lock()
        with dict_lock:
            client_threads_snapshot = list(self.client_threads.items())
            for key, value in client_threads_snapshot:
                if not value['active']:
                    del self.client_threads[key]

    def _message_handle(self):
        """
        处理接收数据
        :return:
        """
        while True:
            dict_lock = threading.Lock()
            with dict_lock:
                client_threads_snapshot = list(self.client_threads.items())
            for key, value in client_threads_snapshot:
                if not value['active']:
                    continue
                if value['receive_queue'].empty():
                    continue
                receive_data = value['receive_queue'].get().decode('utf-8', errors='ignore')
                print(f"接收到来自{value['id']}的信息：{receive_data}")

    def _accept_clients(self):
        """
        阻塞获取客户端连接并建立接收和发送线程
        :return:
        """
        while self.running:
            client_socket, client_address = self.server_socket.accept()

            client_id = f"CLIENT-{client_address}"
            client_receive_queue = Queue()
            client_send_queue = Queue()
            client_struct = {
                'id': client_id,
                'receive_thread': None,
                'send_thread': None,
                'receive_queue': client_receive_queue,
                'send_queue': client_send_queue,
                'socket': client_socket,
                'address': client_address,
                'connected_time': datetime.now(),
                'active': True,
            }

            client_receive_thread = threading.Thread(
                target=self._receive_client,
                args=(client_id, ),
                daemon=True
            )
            client_send_thread = threading.Thread(
                target=self._send_client,
                args=(client_id, ),
                daemon=True
            )

            client_struct['receive_thread'] = client_receive_thread
            client_struct['send_thread'] = client_send_thread

            self.client_threads[client_id] = client_struct

            client_receive_thread.start()
            client_send_thread.start()

            # client_tk_thread = threading.Thread(
            #     target=self._tk_commend,
            #     args=(client_id,),
            #     daemon=True
            # )
            # client_tk_thread.start()

            print(f"[{datetime.now().strftime('%H:%M:%S')}] 客户端 {client_id} 连接: {client_address}")
            time.sleep(1)
            self.send_command(client_id, f"Hello!{client_id},{datetime.now().strftime('%H:%M:%S')}".encode('utf-8',errors='ignore'))

    def _receive_client(self, client_id):
        """
        处理单个客户端连接，获取客户端发送的信息，并送入消息队列
        :param client_id: 客户端id
        :return:
        """
        receive_queue = self.client_threads[client_id]['receive_queue']
        client_socket = self.client_threads[client_id]['socket']
        while True and self.client_threads[client_id]['active']:
            receive_data = client_socket.recv(1024)
            if not receive_data:
                break
            receive_queue.put(receive_data)
            # print(f"get_message:{receive_data.decode('utf-8')}")
        self.client_threads[client_id]['active'] = False
        print(f"{client_id}已关闭连接")

    def _send_client(self, client_id):
        """
        处理单个客户端连接，将消息队列中待发送的消息发出
        :param client_id: 客户端id
        :return:
        """
        send_queue = self.client_threads[client_id]['send_queue']
        client_socket = self.client_threads[client_id]['socket']
        while True and self.client_threads[client_id]['active']:
            send_data = send_queue.get()
            client_socket.send(send_data)
            print(f"send_message:{send_data.decode('utf-8', errors='ignore')}")
            time.sleep(0.1)
        print(f"{client_id}已关闭连接")

    def _tk_commend(self, client_id):
        def get_input():
            if self.client_threads[client_id]['active']:
                content = entry.get()
                if content.strip():
                    print(f"输入：{content}")
                    self.send_command(client_id, content.encode('utf-8'))
                else:
                    print("输入内容为空")

        def close_window():
            root.destroy()

        root = tk.Tk()
        root.title(f"对话框: {self.client_threads[client_id]['id']}")
        root.geometry("300x100")

        entry = tk.Entry(root, width=30)
        entry.pack(pady=5)

        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)

        btn_get = tk.Button(button_frame, text="获取输入", command=get_input)
        btn_get.pack(side=tk.LEFT, padx=5)

        btn_close = tk.Button(button_frame, text="关闭窗口", command=close_window)
        btn_close.pack(side=tk.LEFT, padx=5)

        root.mainloop()

    def backend_message_analysis(self, receive_data):
        """
        处理前端发来的指令
        :param receive_data: 获取的json格式指令
        :return: 指令执行完成后返回的json格式响应
        """
        backend_data = {}
        for key, value in receive_data.items():
            match key:
                case 'exit':
                    self.backend_running = False
                    backend_data[key] = True
                case 'get_clients':
                    backend_data[key] = self.get_clients()
                case 'clear_offline_client':
                    self.clear_offline_client()
                    backend_data[key] = self.get_clients()
                case 'client_cmd':
                    backend_client_data = {}
                    for client_id, client_value in value.items():
                        if (client_id in self.client_threads) and self.client_threads[client_id]['active']:
                            self.send_command(client_id, base64.b64decode(client_value.encode('utf-8')))
                            backend_client_data[client_id] = True
                        else:
                            backend_client_data[client_id] = False
                    backend_data[key] = backend_client_data
                case _:
                    backend_data[key] = None
        return json.dumps(backend_data, ensure_ascii=False).encode('utf-8')
