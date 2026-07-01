# AGV Web Control

这是一个用于 AGV 小车调试控制的 Python Web 项目。项目由两部分组成：

- `main.py` / `TCPServer.py`：TCP 控制后端，监听 AGV 小车连接，默认端口 `9080`。
- `web_server.py`：Flask Web 控制台，默认端口 `5000`，通过本机 `9081` 端口和 TCP 控制后端通信。

## 环境准备

建议使用 Python 3.12。项目目录中已有 `.venv`，也可以重新创建虚拟环境。

```powershell
cd "D:\Users\lmf\Documents\Web of AGV\web\pythonProject"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

如果 PowerShell 禁止激活脚本，可以改用：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 启动顺序

先启动 TCP 控制后端：

```powershell
cd "D:\Users\lmf\Documents\Web of AGV\web\pythonProject"
.\.venv\Scripts\python.exe main.py
```

再打开第二个 PowerShell 窗口，启动 Web 控制台：

```powershell
cd "D:\Users\lmf\Documents\Web of AGV\web\pythonProject"
.\.venv\Scripts\python.exe web_server.py
```

浏览器访问：

```text
http://127.0.0.1:5000
```

局域网内其他设备访问时，将 `127.0.0.1` 换成运行这台电脑的局域网 IP。

## 小车连接方式

AGV 小车需要作为 TCP 客户端连接到运行后端的电脑：

```text
电脑 IP:9080
```

连接成功后，网页点击“刷新设备列表”，应该能看到类似 `CLIENT-('小车IP', 端口)` 的设备。

## 页面使用

1. 进入页面后选择“手动模式”或“自动模式”。
2. 点击“刷新设备列表”。
3. 在左侧设备列表中选择目标小车。
4. 在右侧发送控制命令。

手动模式支持：

- `脉冲前进`
- `脉冲后退`
- `前进 N 个码位`
- `后退 N 个码位`
- `左旋`
- `右旋`
- `紧急停止`
- `系统复位`

自动模式中的 `开始自动运行` 当前是占位实现。请确认真实自动运行协议字节后，再修改 `command_builder.py` 中的 `auto_start` 映射。

## 健康检查

Web 服务启动后可访问：

```text
http://127.0.0.1:5000/api/health
```

返回中的 `backend: true` 表示 Web 已连接到 TCP 控制后端。

## 常见问题

### 页面提示 backend is not connected

说明 `web_server.py` 没连上 `main.py` 的后端端口。请确认：

- 已先运行 `main.py`。
- 本机 `9081` 端口没有被其他程序占用。
- 防火墙没有阻止 Python。

### 设备列表为空

说明还没有 AGV 小车连接到 `9080`。请确认：

- 小车连接的 IP 是电脑的局域网 IP。
- 小车连接的端口是 `9080`。
- 电脑和小车在同一个网络中。

### 按钮发送失败

先看页面“操作日志”，再看运行 `main.py` 的终端输出。常见原因包括：

- 没有选择设备。
- 设备已离线。
- 协议命令字节与小车固件不一致。

## 主要文件说明

- `command_builder.py`：集中构造 AGV 协议命令字节。
- `TCPServer.py`：维护 AGV TCP 客户端连接，转发 Web 端命令。
- `web_server.py`：提供网页和 `/api/*` 接口。
- `templates/index1.html`：当前使用的 Web 控制台页面。
- `communication_protocol.py`：心跳数据解析草稿。

## 后续建议

- 将 `wifi.ipynb` 中确认过的协议命令整理进 `command_builder.py`。
- 给 AGV 心跳包增加解析逻辑，把电量、模式等字段写入设备状态。
- 若用于多人或生产环境，增加访问密码或局域网白名单。
