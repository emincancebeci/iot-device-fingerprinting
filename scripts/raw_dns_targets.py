def raw_query_names(payload):
    if len(payload) < 12 or int.from_bytes(payload[2:4]) & 0xFA00:
        return None
    questions = int.from_bytes(payload[4:6])
    if not questions:
        return None
    names, cursor = set(), 12
    for _ in range(questions):
        labels, wire_size = [], 0
        while True:
            if cursor >= len(payload):
                return None
            length = payload[cursor]
            cursor += 1
            wire_size += length + 1
            if length > 63 or wire_size > 255 or cursor + length > len(payload):
                return None
            if length == 0:
                break
            label = payload[cursor:cursor + length]
            if b"." in label:
                return None
            labels.append(label)
            cursor += length
        if cursor + 4 > len(payload):
            return None
        cursor += 4
        names.add(b".".join(labels).lower())
    return names


def raw_outbound_observation(data):
    if len(data) < 14:
        return None, None, None
    kind, start = int.from_bytes(data[12:14]), 14
    if kind <= 1500:
        if data[start:start + 6] != b"\xaa\xaa\x03\x00\x00\x00" or len(data) < start + 8:
            return None, None, None
        kind, start = int.from_bytes(data[start + 6:start + 8]), start + 8
    while kind in (0x8100, 0x88A8):
        if len(data) < start + 4:
            return None, None, None
        kind, start = int.from_bytes(data[start + 2:start + 4]), start + 4
    if kind != 0x0800 or len(data) < start + 20:
        return None, None, None
    header = (data[start] & 15) * 4
    size = int.from_bytes(data[start + 2:start + 4])
    if data[start] >> 4 != 4 or header < 20 or size < header or len(data) < start + header:
        return None, None, None
    destination = data[start + 16:start + 20]
    if int.from_bytes(data[start + 6:start + 8]) & 0x3FFF or len(data) < start + size:
        return destination, None, None
    protocol = data[start + 9]
    body = data[start + header:start + size]
    if protocol == 6 and len(body) >= 20:
        width = (body[12] >> 4) * 4
        if 20 <= width <= len(body):
            return destination, (6, int.from_bytes(body[2:4])), None
    if protocol == 17 and len(body) >= 8:
        width, port = int.from_bytes(body[4:6]), int.from_bytes(body[2:4])
        if 8 <= width <= len(body):
            return destination, (17, port), raw_query_names(body[8:width]) if port == 53 else None
    return destination, None, None
