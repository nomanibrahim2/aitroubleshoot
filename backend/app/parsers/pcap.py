"""
NetMind AI — Packet Capture (PCAP) Parser
Analyzes PCAP files for protocol extraction and anomaly detection.
Uses Scapy for packet analysis when available, falls back to summary parsing.
"""

import re
from collections import Counter
from typing import Any


class PcapParser:
    """Parse and analyze packet capture data."""

    @classmethod
    def parse_pcap_summary(cls, raw_input: str) -> dict[str, Any]:
        """
        Parse tcpdump/tshark text output (since PCAP binary processing
        requires file access via Scapy, which is handled separately).
        """
        result: dict[str, Any] = {
            "parser": "pcap",
            "data": {},
            "issues": [],
            "warnings": [],
        }

        packets = cls._parse_tcpdump_output(raw_input)
        result["data"]["packets"] = packets[:500]
        result["data"]["total_packets"] = len(packets)
        result["data"]["protocols"] = cls._extract_protocols(packets)
        result["data"]["conversations"] = cls._extract_conversations(packets)

        # Anomaly detection
        result["issues"].extend(cls._detect_anomalies(packets, raw_input))

        return result

    @classmethod
    def analyze_pcap_file(cls, file_path: str) -> dict[str, Any]:
        """Analyze a PCAP file using Scapy."""
        result: dict[str, Any] = {
            "parser": "pcap",
            "file": file_path,
            "data": {},
            "issues": [],
            "warnings": [],
        }

        try:
            from scapy.all import IP, TCP, UDP, DNS, ARP, ICMP, rdpcap  # type: ignore

            packets = rdpcap(file_path)
            total = len(packets)
            result["data"]["total_packets"] = total

            # Protocol distribution
            protocols: Counter[str] = Counter()
            src_ips: Counter[str] = Counter()
            dst_ips: Counter[str] = Counter()
            tcp_flags: Counter[str] = Counter()
            dns_queries: list[str] = []
            http_requests: list[dict] = []
            syn_packets: list[dict] = []
            retransmissions = 0
            arp_entries: dict[str, list[str]] = {}

            for pkt in packets:
                if pkt.haslayer(IP):
                    src_ips[pkt[IP].src] += 1
                    dst_ips[pkt[IP].dst] += 1

                if pkt.haslayer(TCP):
                    protocols["TCP"] += 1
                    flags = str(pkt[TCP].flags)
                    tcp_flags[flags] += 1
                    if "S" in flags and "A" not in flags:
                        syn_packets.append({
                            "src": pkt[IP].src if pkt.haslayer(IP) else "?",
                            "dst": pkt[IP].dst if pkt.haslayer(IP) else "?",
                            "dport": pkt[TCP].dport,
                        })
                    # Simple retransmission heuristic
                    if pkt.haslayer(IP) and pkt[TCP].flags == "":
                        retransmissions += 1
                elif pkt.haslayer(UDP):
                    protocols["UDP"] += 1
                elif pkt.haslayer(ICMP):
                    protocols["ICMP"] += 1
                elif pkt.haslayer(ARP):
                    protocols["ARP"] += 1
                    if pkt[ARP].op == 2:  # ARP reply
                        ip = pkt[ARP].psrc
                        mac = pkt[ARP].hwsrc
                        arp_entries.setdefault(ip, []).append(mac)

                if pkt.haslayer(DNS) and pkt[DNS].qr == 0:
                    try:
                        qname = pkt[DNS].qd.qname.decode()
                        dns_queries.append(qname)
                    except Exception:
                        pass

                if pkt.haslayer(TCP) and pkt[TCP].dport == 80:
                    try:
                        payload = bytes(pkt[TCP].payload).decode(errors="ignore")
                        if payload.startswith(("GET", "POST", "PUT", "DELETE", "HEAD")):
                            method = payload.split(" ")[0]
                            path = payload.split(" ")[1] if len(payload.split(" ")) > 1 else "/"
                            http_requests.append({"method": method, "path": path[:200]})
                    except Exception:
                        pass

            result["data"]["protocols"] = dict(protocols)
            result["data"]["top_sources"] = dict(src_ips.most_common(20))
            result["data"]["top_destinations"] = dict(dst_ips.most_common(20))
            result["data"]["tcp_flags"] = dict(tcp_flags)
            result["data"]["dns_queries"] = list(set(dns_queries))[:50]
            result["data"]["http_requests"] = http_requests[:50]
            result["data"]["retransmissions"] = retransmissions

            # Anomaly detection
            # SYN scan detection
            syn_targets: Counter[str] = Counter()
            for s in syn_packets:
                syn_targets[s["src"]] += 1
            for ip, count in syn_targets.items():
                if count > 50:
                    result["issues"].append(
                        f"Possible SYN scan from {ip}: {count} SYN packets to different ports"
                    )

            # ARP spoofing
            for ip, macs in arp_entries.items():
                if len(set(macs)) > 1:
                    result["issues"].append(
                        f"ARP SPOOFING DETECTED: IP {ip} has multiple MAC addresses: {set(macs)}"
                    )

            # DNS failure detection
            if pkt.haslayer(DNS):
                dns_failures = sum(
                    1 for p in packets
                    if p.haslayer(DNS) and p[DNS].qr == 1 and p[DNS].rcode != 0
                )
                if dns_failures > 0:
                    result["issues"].append(f"{dns_failures} DNS query failures detected")

            # Retransmission check
            if retransmissions > total * 0.05:
                result["issues"].append(
                    f"High retransmission rate: {retransmissions}/{total} packets"
                )

            # Packet loss estimation
            if total > 100:
                icmp_unreachable = sum(
                    1 for p in packets if p.haslayer(ICMP) and p[ICMP].type == 3
                )
                if icmp_unreachable > 5:
                    result["issues"].append(
                        f"{icmp_unreachable} ICMP Destination Unreachable messages — possible connectivity issues"
                    )

        except ImportError:
            result["warnings"].append("Scapy not available — using text-based analysis only")
            result["data"] = {"error": "Scapy not installed for binary PCAP analysis"}
        except Exception as e:
            result["issues"].append(f"PCAP analysis error: {str(e)}")

        return result

    @staticmethod
    def _parse_tcpdump_output(raw: str) -> list[dict]:
        """Parse text tcpdump output."""
        packets: list[dict] = []
        pattern = re.compile(
            r"^([\d:.]+)\s+"
            r"(?:IP\s+)?"
            r"(\S+)\.(\S+)\s+>\s+"
            r"(\S+)\.(\S+):\s+"
            r"(.+)$",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            packets.append({
                "timestamp": match.group(1),
                "src_ip": match.group(2),
                "src_port": match.group(3),
                "dst_ip": match.group(4),
                "dst_port": match.group(5),
                "info": match.group(6)[:200],
            })
        return packets

    @staticmethod
    def _extract_protocols(packets: list[dict]) -> dict[str, int]:
        """Count protocols from parsed packet info."""
        protocols: Counter[str] = Counter()
        for pkt in packets:
            info = pkt.get("info", "").lower()
            if "tcp" in info or "seq" in info or "ack" in info:
                protocols["TCP"] += 1
            elif "udp" in info:
                protocols["UDP"] += 1
            elif "icmp" in info:
                protocols["ICMP"] += 1
            elif "arp" in info:
                protocols["ARP"] += 1
            elif "dns" in info:
                protocols["DNS"] += 1
            else:
                protocols["Other"] += 1
        return dict(protocols)

    @staticmethod
    def _extract_conversations(packets: list[dict]) -> list[dict]:
        """Extract unique conversations (src→dst pairs)."""
        conversations: Counter[tuple[str, str]] = Counter()
        for pkt in packets:
            pair = (pkt.get("src_ip", ""), pkt.get("dst_ip", ""))
            conversations[pair] += 1
        return [
            {"src": k[0], "dst": k[1], "packet_count": v}
            for k, v in conversations.most_common(20)
        ]

    @staticmethod
    def _detect_anomalies(packets: list[dict], raw: str) -> list[str]:
        """Detect anomalies in packet data."""
        issues: list[str] = []

        if re.search(r"retransmission", raw, re.IGNORECASE):
            count = len(re.findall(r"retransmission", raw, re.IGNORECASE))
            issues.append(f"{count} TCP retransmissions detected — possible network congestion or packet loss")

        if re.search(r"RST", raw):
            rst_count = len(re.findall(r"\bRST\b", raw))
            if rst_count > 10:
                issues.append(f"{rst_count} TCP RST packets — connections being reset")

        if re.search(r"ICMP.*unreachable", raw, re.IGNORECASE):
            issues.append("ICMP Destination Unreachable detected")

        if re.search(r"handshake\s+failure|tls.*error|ssl.*error", raw, re.IGNORECASE):
            issues.append("TLS/SSL handshake failure detected")

        return issues
