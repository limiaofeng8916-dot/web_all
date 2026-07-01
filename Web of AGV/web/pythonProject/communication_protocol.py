from enum import Enum

class CPEnum(Enum):
    _enum_cp_mode_heartbeat = 0x21

def unpack_heartbeat(data):
    heartbeat = {
        'mode': data[7],
        'power': data[8],
        'task_id': int.from_bytes(data[9:13], byteorder='big'),
        'tag_pre': int.from_bytes(data[13:17], byteorder='big'),
        'tag_next': int.from_bytes(data[17:21], byteorder='big'),
    }
    return heartbeat
