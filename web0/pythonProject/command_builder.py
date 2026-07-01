import struct

def build_reset_command():
    """复位命令 (从 ipynb 提取)"""
    # 示例: b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x92\x00\x00\x00\x77\x77'
    return bytes([0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
                  0x00, 0x00, 0x00, 0x00, 0x92, 0x00, 0x00, 0x00, 0x77, 0x77])

def build_spin_command(direction):
    """原地旋转 direction: 0~3 (前/后/左/右)"""
    # 示例: b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x91\x03\x00\x00\x77\x77'
    return bytes([0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
                  0x00, 0x00, 0x00, 0x00, 0x91, direction, 0x00, 0x00, 0x77, 0x77])

def build_relative_move_command(direction, steps):
    """
    相对运动
    direction: 'up', 'down', 'left', 'right'
    steps: 脉冲数（整数）
    """
    # 根据 ipynb 中的协议，不同方向对应不同子命令字节
    dir_map = {
        'up':    0x09,   # Thread_motor_Relative_up[steps]
        'down':  0x0A,   # Thread_motor_Relative_down[steps]
        'left':  0x0B,   # 左移 (假设)
        'right': 0x0C,   # 右移 (假设)
    }
    sub_cmd = dir_map.get(direction, 0x09)
    # 构造类似: b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x09\x01\x00\x00\x77\x77'
    # 其中 steps 需要拆分为 3 字节小端? 根据您的示例: a = b'\x00\x18\x38' 表示 6200?
    # 此处简化：直接使用小端24位整数
    steps_bytes = struct.pack('<I', steps)[:3]  # 取低3字节小端
    return bytes([0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
                  0x00, 0x00, 0x00, 0x00, sub_cmd]) + steps_bytes + bytes([0x77, 0x77])

def build_stop_command():
    """停止运动"""
    # 根据 ipynb 中的 stop 命令: b'\x55\xC0\xA8\x03\x00\x00\x0A\x21\x01\x00\x00\x00\x00\x00\x00\x00\x00\x77\x77'
    return bytes([0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x77, 0x77])