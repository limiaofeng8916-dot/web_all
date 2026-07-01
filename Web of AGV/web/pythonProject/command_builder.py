MIN_STEPS = 1
MAX_STEPS = 0xFFFFFF
MIN_CODE_COUNT = 1
MAX_CODE_COUNT = 0xFF
DEFAULT_STEPS_PER_CODE = 6200


def _validate_steps(steps):
    steps = int(steps)
    if not MIN_STEPS <= steps <= MAX_STEPS:
        raise ValueError(f"steps must be between {MIN_STEPS} and {MAX_STEPS}")
    return steps


def _validate_code_count(count):
    count = int(count)
    if not MIN_CODE_COUNT <= count <= MAX_CODE_COUNT:
        raise ValueError(f"count must be between {MIN_CODE_COUNT} and {MAX_CODE_COUNT}")
    return count


def build_reset_command():
    return bytes([
        0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
        0x00, 0x00, 0x00, 0x00, 0x92, 0x00, 0x00, 0x00, 0x77, 0x77,
    ])


def build_spin_command(direction):
    direction = int(direction)
    if not 0 <= direction <= 0xFF:
        raise ValueError("direction must fit in one byte")
    return bytes([
        0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
        0x00, 0x00, 0x00, 0x00, 0x91, direction, 0x00, 0x00, 0x77, 0x77,
    ])


def build_relative_move_command(direction, steps):
    dir_map = {
        "up": 0x05,
        "down": 0x06,
        "left": 0x0B,
        "right": 0x0C,
    }
    if direction not in dir_map:
        raise ValueError(f"unsupported direction: {direction}")

    steps = _validate_steps(steps)
    steps_bytes = steps.to_bytes(3, byteorder="big")
    return bytes([
        0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
        0x00, 0x00, 0x00, 0x00, dir_map[direction],
    ]) + steps_bytes + bytes([0x77, 0x77])


def build_relative_move_command_with_param(direction, steps):
    raw_cmd = build_relative_move_command(direction, steps)
    return raw_cmd, raw_cmd[14:17]


def build_code_move_command(direction, count):
    dir_map = {
        "up": 0x09,
        "down": 0x0A,
    }
    if direction not in dir_map:
        raise ValueError(f"unsupported code move direction: {direction}")

    count = _validate_code_count(count)
    count_bytes = bytes([count])
    command = bytes([
        0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
        0x00, 0x00, 0x00, 0x00, dir_map[direction],
    ]) + count_bytes + bytes([0x00, 0x00, 0x77, 0x77])
    return command, count_bytes


def build_stop_command():
    return bytes([
        0x55, 0xC0, 0xA8, 0x03, 0x00, 0x00, 0x0A, 0x21, 0x01,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x77, 0x77,
    ])


def build_command(command_type, **params):
    """Build a raw AGV command from the web-facing command name."""
    steps = int(params.get("steps", DEFAULT_STEPS_PER_CODE))
    count = int(params.get("count", 1))

    command_map = {
        "reset": lambda: build_reset_command(),
        "stop": lambda: build_stop_command(),
        "spin_left": lambda: build_spin_command(2),
        "spin_right": lambda: build_spin_command(3),
        "forward_pulse": lambda: build_relative_move_command("up", steps),
        "backward_pulse": lambda: build_relative_move_command("down", steps),
        "forward": lambda: build_relative_move_command("up", steps),
        "backward": lambda: build_relative_move_command("down", steps),
        "forward_code": lambda: build_code_move_command("up", count)[0],
        "backward_code": lambda: build_code_move_command("down", count)[0],
        # Placeholder until the real automatic-mode command is confirmed.
        "auto_start": lambda: build_spin_command(0),
    }

    if command_type not in command_map:
        raise ValueError(f"unknown command type: {command_type}")
    return command_map[command_type]()


def build_command_with_debug(command_type, **params):
    """Build a command and return fields that are useful in the web log."""
    count = int(params.get("count", 1))
    if command_type == "forward_code":
        raw_cmd, a_value = build_code_move_command("up", count)
    elif command_type == "backward_code":
        raw_cmd, a_value = build_code_move_command("down", count)
    elif command_type == "forward_pulse":
        raw_cmd, a_value = build_relative_move_command_with_param("up", params.get("steps", DEFAULT_STEPS_PER_CODE))
    elif command_type == "backward_pulse":
        raw_cmd, a_value = build_relative_move_command_with_param("down", params.get("steps", DEFAULT_STEPS_PER_CODE))
    else:
        raw_cmd = build_command(command_type, **params)
        a_value = None

    return {
        "raw_cmd": raw_cmd,
        "debug": {
            "a_hex": a_value.hex(" ").upper() if a_value is not None else None,
            "b_hex": raw_cmd.hex(" ").upper(),
        },
    }
