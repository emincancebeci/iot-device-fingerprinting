from scapy.layers.inet import IP
from scapy.layers.l2 import Dot1AD, Dot1Q, Dot3, LLC, SNAP


PROTOCOL_FEATURES = (
    "ipv4_tcp_fraction", "ipv4_udp_fraction", "ipv4_icmp_fraction",
    "ipv4_other_fraction", "arp_fraction", "ipv6_fraction", "other_l2_fraction",
)


def outer_network(ethernet):
    payload = ethernet.payload
    if isinstance(ethernet, Dot3):
        if not (isinstance(payload, LLC) and (payload.dsap, payload.ssap, payload.ctrl) == (170, 170, 3)
                and isinstance(payload.payload, SNAP) and payload.payload.OUI == 0):
            return None, None
        kind, payload = payload.payload.code, payload.payload.payload
    else:
        kind = ethernet.type
    while isinstance(payload, (Dot1Q, Dot1AD)):
        kind, payload = payload.type, payload.payload
    return kind, payload


def protocol_bucket(ethernet):
    kind, payload = outer_network(ethernet)
    if kind == 0x0806:
        return "arp_fraction"
    if kind == 0x86DD:
        return "ipv6_fraction"
    if kind == 0x0800 and isinstance(payload, IP):
        header_size = int(payload.ihl) * 4
        if payload.version == 4 and header_size >= 20 and len(payload.original) >= header_size and payload.len >= header_size:
            return {6: "ipv4_tcp_fraction", 17: "ipv4_udp_fraction", 1: "ipv4_icmp_fraction"}.get(
                payload.proto, "ipv4_other_fraction")
    return "other_l2_fraction"
