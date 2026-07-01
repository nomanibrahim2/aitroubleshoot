"""
NetMind AI — Linux Networking Output Parser
Parsers for ifconfig, ip addr, ip route, ss, netstat, iptables, journalctl, dmesg, etc.
"""

import re
from typing import Any


class LinuxParser:
    """Parse Linux networking command outputs into structured data."""

    COMMAND_PATTERNS: dict[str, str] = {
        "ip addr": r"^\d+:\s+\w+.*state",
        "ifconfig": r"^\w+:\s+flags=",
        "ip route": r"^default\s+via|^\d+\.\d+\.\d+\.\d+/\d+",
        "ss": r"^Netid\s+State|^State\s+Recv-Q",
        "netstat": r"^Proto\s+Recv-Q|^Active\s+Internet",
        "iptables": r"^Chain\s+(INPUT|OUTPUT|FORWARD)",
        "journalctl": r"^\w+\s+\d+\s+[\d:]+\s+\S+\s+",
        "dmesg": r"^\[\s*\d+\.\d+\]",
        "systemctl": r"^\s*\S+\.service\s",
        "ufw": r"^Status:\s+|^To\s+Action\s+From",
    }

    @classmethod
    def detect_command(cls, raw_input: str) -> str | None:
        """Auto-detect the Linux command from output."""
        for cmd, pattern in cls.COMMAND_PATTERNS.items():
            if re.search(pattern, raw_input, re.MULTILINE):
                return cmd
        return None

    @classmethod
    def parse(cls, raw_input: str, command: str | None = None) -> dict[str, Any]:
        """Parse Linux networking output."""
        if command is None:
            command = cls.detect_command(raw_input)

        result: dict[str, Any] = {
            "command": command or "unknown",
            "parser": "linux",
            "raw_length": len(raw_input),
            "data": {},
            "issues": [],
            "warnings": [],
        }

        parser_map = {
            "ip addr": cls._parse_ip_addr,
            "ifconfig": cls._parse_ifconfig,
            "ip route": cls._parse_ip_route,
            "ss": cls._parse_ss,
            "netstat": cls._parse_netstat,
            "iptables": cls._parse_iptables,
            "journalctl": cls._parse_journalctl,
            "dmesg": cls._parse_dmesg,
            "ufw": cls._parse_ufw,
        }

        parser_fn = parser_map.get(command) if command else None
        if parser_fn:
            parsed = parser_fn(raw_input)
            result["data"] = parsed.get("data", {})
            result["issues"] = parsed.get("issues", [])
            result["warnings"] = parsed.get("warnings", [])
        else:
            result["data"] = {"raw_text": raw_input}

        return result

    @staticmethod
    def _parse_ip_addr(raw: str) -> dict[str, Any]:
        """Parse 'ip addr' / 'ip address show' output."""
        interfaces: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"(?=^\d+:\s+)", raw, flags=re.MULTILINE)

        for block in blocks:
            if not block.strip():
                continue
            header = re.match(r"^\d+:\s+(\S+).*state\s+(\S+)", block)
            if not header:
                continue
            iface: dict[str, Any] = {
                "name": header.group(1).rstrip(":"),
                "state": header.group(2),
                "ipv4_addresses": [],
                "ipv6_addresses": [],
                "mac_address": None,
                "mtu": None,
            }
            mtu = re.search(r"mtu\s+(\d+)", block)
            if mtu:
                iface["mtu"] = int(mtu.group(1))
            mac = re.search(r"link/ether\s+([0-9a-fA-F:]+)", block)
            if mac:
                iface["mac_address"] = mac.group(1)
            for ip4 in re.finditer(r"inet\s+(\S+)", block):
                iface["ipv4_addresses"].append(ip4.group(1))
            for ip6 in re.finditer(r"inet6\s+(\S+)", block):
                iface["ipv6_addresses"].append(ip6.group(1))

            interfaces.append(iface)

            if iface["state"] == "DOWN":
                issues.append(f"Interface {iface['name']} is DOWN")
            if iface["state"] == "UP" and not iface["ipv4_addresses"] and iface["name"] != "lo":
                issues.append(f"Interface {iface['name']} is UP but has no IPv4 address")

        return {"data": {"interfaces": interfaces, "total_interfaces": len(interfaces)}, "issues": issues}

    @staticmethod
    def _parse_ifconfig(raw: str) -> dict[str, Any]:
        """Parse 'ifconfig' output."""
        interfaces: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"(?=^\S+:\s+flags=)", raw, flags=re.MULTILINE)

        for block in blocks:
            if not block.strip():
                continue
            header = re.match(r"^(\S+):\s+flags=\d+<([^>]*)>", block)
            if not header:
                continue
            flags = header.group(2).split(",")
            iface: dict[str, Any] = {
                "name": header.group(1),
                "flags": flags,
                "is_up": "UP" in flags,
            }
            inet = re.search(r"inet\s+(\S+)", block)
            if inet:
                iface["ip_address"] = inet.group(1)
            netmask = re.search(r"netmask\s+(\S+)", block)
            if netmask:
                iface["netmask"] = netmask.group(1)
            ether = re.search(r"ether\s+(\S+)", block)
            if ether:
                iface["mac_address"] = ether.group(1)
            rx_errors = re.search(r"RX errors\s+(\d+)", block)
            tx_errors = re.search(r"TX errors\s+(\d+)", block)
            iface["rx_errors"] = int(rx_errors.group(1)) if rx_errors else 0
            iface["tx_errors"] = int(tx_errors.group(1)) if tx_errors else 0

            interfaces.append(iface)

            if not iface["is_up"]:
                issues.append(f"Interface {iface['name']} is DOWN")
            if iface["rx_errors"] > 0:
                issues.append(f"Interface {iface['name']} has {iface['rx_errors']} RX errors")

        return {"data": {"interfaces": interfaces}, "issues": issues}

    @staticmethod
    def _parse_ip_route(raw: str) -> dict[str, Any]:
        """Parse 'ip route' output."""
        routes: list[dict] = []
        issues: list[str] = []
        has_default = False

        for line in raw.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            route: dict[str, Any] = {"raw": line}
            if line.startswith("default"):
                has_default = True
                via = re.search(r"via\s+(\S+)", line)
                dev = re.search(r"dev\s+(\S+)", line)
                route["type"] = "default"
                route["gateway"] = via.group(1) if via else None
                route["device"] = dev.group(1) if dev else None
            else:
                network = re.match(r"(\S+)", line)
                via = re.search(r"via\s+(\S+)", line)
                dev = re.search(r"dev\s+(\S+)", line)
                proto = re.search(r"proto\s+(\S+)", line)
                route["network"] = network.group(1) if network else None
                route["gateway"] = via.group(1) if via else None
                route["device"] = dev.group(1) if dev else None
                route["protocol"] = proto.group(1) if proto else None
            routes.append(route)

        if not has_default:
            issues.append("No default route configured — may cause connectivity issues")

        return {"data": {"routes": routes, "has_default_route": has_default}, "issues": issues}

    @staticmethod
    def _parse_ss(raw: str) -> dict[str, Any]:
        """Parse 'ss' output."""
        connections: list[dict] = []
        issues: list[str] = []
        listening_ports: list[int] = []

        lines = raw.strip().split("\n")
        for line in lines[1:]:  # Skip header
            parts = line.split()
            if len(parts) >= 5:
                conn: dict[str, Any] = {
                    "state": parts[0] if not parts[0].isdigit() else parts[1],
                    "local_address": parts[-2] if len(parts) >= 5 else "",
                    "peer_address": parts[-1] if len(parts) >= 5 else "",
                }
                connections.append(conn)
                if conn["state"] == "LISTEN":
                    port_match = re.search(r":(\d+)$", conn["local_address"])
                    if port_match:
                        listening_ports.append(int(port_match.group(1)))

        # Check for suspicious ports
        suspicious = [p for p in listening_ports if p in [4444, 5555, 6666, 31337, 12345]]
        if suspicious:
            issues.append(f"Suspicious listening ports detected: {suspicious}")

        time_wait = sum(1 for c in connections if c.get("state") == "TIME-WAIT")
        if time_wait > 100:
            issues.append(f"High number of TIME-WAIT connections: {time_wait}")

        return {"data": {"connections": connections[:100], "listening_ports": listening_ports}, "issues": issues}

    @staticmethod
    def _parse_netstat(raw: str) -> dict[str, Any]:
        """Parse 'netstat' output."""
        connections: list[dict] = []
        issues: list[str] = []

        pattern = re.compile(r"^(tcp|udp)\s+\d+\s+\d+\s+(\S+)\s+(\S+)\s+(\S+)?", re.MULTILINE)
        for match in pattern.finditer(raw):
            connections.append({
                "protocol": match.group(1),
                "local_address": match.group(2),
                "foreign_address": match.group(3),
                "state": match.group(4) if match.group(4) else "",
            })

        established = sum(1 for c in connections if c.get("state") == "ESTABLISHED")
        if established > 500:
            issues.append(f"High number of ESTABLISHED connections: {established}")

        return {"data": {"connections": connections[:100], "total": len(connections)}, "issues": issues}

    @staticmethod
    def _parse_iptables(raw: str) -> dict[str, Any]:
        """Parse 'iptables -L -n -v' output."""
        chains: list[dict] = []
        issues: list[str] = []
        current_chain: dict[str, Any] | None = None

        for line in raw.split("\n"):
            chain_match = re.match(r"^Chain\s+(\S+)\s+\(policy\s+(\S+)", line)
            if chain_match:
                if current_chain:
                    chains.append(current_chain)
                current_chain = {
                    "name": chain_match.group(1),
                    "policy": chain_match.group(2),
                    "rules": [],
                }
                if chain_match.group(2) == "ACCEPT" and chain_match.group(1) in ["INPUT", "FORWARD"]:
                    issues.append(
                        f"Chain {chain_match.group(1)} has default ACCEPT policy — consider DROP"
                    )
                continue
            if current_chain and re.match(r"^\s*\d+", line):
                parts = line.split()
                if len(parts) >= 6:
                    current_chain["rules"].append({
                        "pkts": parts[0],
                        "bytes": parts[1],
                        "target": parts[2],
                        "prot": parts[3],
                        "source": parts[7] if len(parts) > 7 else "",
                        "destination": parts[8] if len(parts) > 8 else "",
                    })

        if current_chain:
            chains.append(current_chain)

        if not chains:
            issues.append("No iptables rules found — system may be unprotected")

        return {"data": {"chains": chains}, "issues": issues}

    @staticmethod
    def _parse_journalctl(raw: str) -> dict[str, Any]:
        """Parse 'journalctl' output for network-related entries."""
        entries: list[dict] = []
        issues: list[str] = []
        error_count = 0

        for line in raw.strip().split("\n")[-200:]:  # Last 200 lines
            severity = "info"
            if re.search(r"error|fail|critical|panic", line, re.IGNORECASE):
                severity = "error"
                error_count += 1
            elif re.search(r"warn", line, re.IGNORECASE):
                severity = "warning"
            entries.append({"line": line.strip(), "severity": severity})

        if error_count > 10:
            issues.append(f"High error count in logs: {error_count} errors found")

        return {"data": {"entries": entries[-50:], "total_entries": len(entries), "error_count": error_count}, "issues": issues}

    @staticmethod
    def _parse_dmesg(raw: str) -> dict[str, Any]:
        """Parse 'dmesg' for network-related kernel messages."""
        entries: list[dict] = []
        issues: list[str] = []

        for line in raw.strip().split("\n"):
            ts_match = re.match(r"^\[\s*([\d.]+)\]\s+(.*)", line)
            if ts_match:
                msg = ts_match.group(2)
                if re.search(r"eth|net|link|wlan|nic|drop|tcp|udp", msg, re.IGNORECASE):
                    entry: dict[str, Any] = {"timestamp": float(ts_match.group(1)), "message": msg}
                    if re.search(r"link is not ready|link down|carrier lost", msg, re.IGNORECASE):
                        issues.append(f"Network link issue: {msg}")
                        entry["severity"] = "warning"
                    entries.append(entry)

        return {"data": {"network_entries": entries}, "issues": issues}

    @staticmethod
    def _parse_ufw(raw: str) -> dict[str, Any]:
        """Parse 'ufw status verbose' output."""
        rules: list[dict] = []
        issues: list[str] = []
        status_match = re.search(r"Status:\s+(\S+)", raw)
        status = status_match.group(1) if status_match else "unknown"

        if status == "inactive":
            issues.append("UFW firewall is INACTIVE — system may be unprotected")

        pattern = re.compile(r"^(\S+)\s+(ALLOW|DENY|REJECT|LIMIT)\s+(IN|OUT)?\s*(.*)$", re.MULTILINE)
        for match in pattern.finditer(raw):
            rules.append({
                "to": match.group(1),
                "action": match.group(2),
                "direction": match.group(3) or "IN",
                "from": match.group(4).strip(),
            })

        return {"data": {"status": status, "rules": rules}, "issues": issues}
