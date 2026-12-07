from struct import error as StructError

from scapy.error import Scapy_Exception
from scapy.layers.dns import DNS, DNSQR
from scapy.layers.inet import IP, TCP, UDP

from protocol_features import outer_network


DNS_TARGET_FEATURES = (
    "outbound_unique_ipv4_destinations", "outbound_unique_transport_ports",
    "outbound_dns_query_packets", "outbound_unique_dns_names",
)


def query_names(payload):
    if len(payload) < 12:
        return None
    try:
        message = DNS(payload)
        if message.qr or message.opcode or message.tc or not message.qdcount or len(message.qd) != message.qdcount:
            return None
        names, offset = set(), 12
        for question in message.qd:
            if not isinstance(question, DNSQR):
                return None
            encoded = bytes(DNSQR(qname=question.qname, qtype=question.qtype,
                                  qclass=question.qclass, unicastresponse=question.unicastresponse))
            if len(encoded) - 4 > 255 or payload[offset:offset + len(encoded)] != encoded:
                return None
            offset += len(encoded)
            names.add(question.qname.lower().rstrip(b"."))
        return names
    except (ValueError, IndexError, StructError, Scapy_Exception):
        return None


def outbound_observation(ethernet):
    kind, ip = outer_network(ethernet)
    if kind != 0x0800 or not isinstance(ip, IP):
        return None, None, None
    header = int(ip.ihl) * 4
    if ip.version != 4 or header < 20 or len(ip.original) < header or ip.len < header:
        return None, None, None
    destination = ip.dst
    if ip.frag or ip.flags.MF or len(ip.original) < ip.len:
        return destination, None, None
    transport = ip.payload
    if ip.proto == 6 and isinstance(transport, TCP):
        size = int(transport.dataofs) * 4
        if size >= 20 and ip.len - header >= size and len(transport.original) >= size:
            return destination, (6, int(transport.dport)), None
    if ip.proto == 17 and isinstance(transport, UDP):
        size = int(transport.len)
        if 8 <= size <= ip.len - header and len(transport.original) >= size:
            names = query_names(transport.original[8:size]) if transport.dport == 53 else None
            return destination, (17, int(transport.dport)), names
    return destination, None, None


class TargetWindow:
    def __init__(self):
        self.destinations, self.ports, self.names = set(), set(), set()
        self.queries = 0

    def add(self, observation):
        destination, port, names = observation
        if destination is not None:
            self.destinations.add(destination)
        if port is not None:
            self.ports.add(port)
        if names is not None:
            self.queries += 1
            self.names.update(names)

    def values(self):
        return [len(self.destinations), len(self.ports), self.queries, len(self.names)]
