"""
NetMind AI — Windows Networking Output Parser
Parsers for ipconfig, route print, arp, tracert, netstat, nslookup, ping, PowerShell.
"""

import re
from typing import Any


class WindowsParser:
    """Parse Windows networking command outputs into structured data."""

    @classmethod
    def detect_command(cls, raw_input: str) -> str | None:
        """Auto-detect the Windows command from output."""
        patterns = {
            "ipconfig": r"Windows IP Configuration|IPv4 Address|Ethernet adapter",
            "route print": r"Interface List|Active Routes|Network Destination",
            "arp": r"Interface:\s+\d+\.\d+|Internet Address\s+Physical Address",
            "tracert": r"Tracing route to|over a maximum of \d+ hops",
            "netstat": r"Active Connections|Proto\s+Local Address",
            "nslookup": r"Server:\s+|Non-authoritative answer",
            "ping": r"Pinging\s+\S+|Reply from\s+|Ping statistics",
            "Get-NetIPConfiguration": r"InterfaceAlias|IPv4Address|IPv4DefaultGateway",
        }
        for cmd, pattern in patterns.items():
            if re.search(pattern, raw_input, re.IGNORECASE):
                return cmd
        return None

    @classmethod
    def parse(cls, raw_input: str, command: str | None = None) -> dict[str, Any]:
        """Parse Windows networking output."""
        if command is None:
            command = cls.detect_command(raw_input)

        result: dict[str, Any] = {
            "command": command or "unknown",
            "parser": "windows",
            "raw_length": len(raw_input),
            "data": {},
            "issues": [],
            "warnings": [],
        }

        parser_map = {
            "ipconfig": cls._parse_ipconfig,
            "route print": cls._parse_route_print,
            "arp": cls._parse_arp,
            "tracert": cls._parse_tracert,
            "netstat": cls._parse_netstat,
            "nslookup": cls._parse_nslookup,
            "ping": cls._parse_ping,
            "Get-NetIPConfiguration": cls._parse_get_net_ip,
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
    def _parse_ipconfig(raw: str) -> dict[str, Any]:
        """Parse 'ipconfig /all' output."""
        adapters: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"\n(?=\S.*adapter\s+)", raw)

        for block in blocks:
            header = re.match(r"(\S.*adapter\s+.*?):", block)
            if not header:
                continue
            adapter: dict[str, Any] = {"name": header.group(1)}
            ipv4 = re.search(r"IPv4 Address[.\s]*:\s*(\S+)", block)
            mask = re.search(r"Subnet Mask[.\s]*:\s*(\S+)", block)
            gateway = re.search(r"Default Gateway[.\s]*:\s*(\S+)", block)
            dns = re.findall(r"DNS Servers[.\s]*:\s*(\S+)", block)
            dhcp = re.search(r"DHCP Enabled[.\s]*:\s*(\S+)", block)
            mac = re.search(r"Physical Address[.\s]*:\s*(\S+)", block)
            media_state = re.search(r"Media State[.\s]*:\s*(.+)", block)

            adapter["ipv4_address"] = ipv4.group(1).rstrip("(Preferred)") if ipv4 else None
            adapter["subnet_mask"] = mask.group(1) if mask else None
            adapter["default_gateway"] = gateway.group(1) if gateway else None
            adapter["dns_servers"] = dns
            adapter["dhcp_enabled"] = dhcp.group(1) if dhcp else None
            adapter["mac_address"] = mac.group(1) if mac else None

            if media_state and "disconnected" in media_state.group(1).lower():
                adapter["status"] = "disconnected"
                issues.append(f"Adapter '{adapter['name']}' is disconnected")
            else:
                adapter["status"] = "connected"

            adapters.append(adapter)

            if adapter["ipv4_address"] and adapter["ipv4_address"].startswith("169.254"):
                issues.append(
                    f"APIPA address on '{adapter['name']}' ({adapter['ipv4_address']}) — DHCP failure"
                )
            if not adapter["default_gateway"] and adapter["status"] == "connected" and adapter["ipv4_address"]:
                issues.append(f"No default gateway on '{adapter['name']}'")

        return {"data": {"adapters": adapters, "total_adapters": len(adapters)}, "issues": issues}

    @staticmethod
    def _parse_route_print(raw: str) -> dict[str, Any]:
        """Parse 'route print' output."""
        routes: list[dict] = []
        issues: list[str] = []
        has_default = False

        pattern = re.compile(
            r"^\s*(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            route = {
                "destination": match.group(1),
                "netmask": match.group(2),
                "gateway": match.group(3),
                "interface": match.group(4),
                "metric": int(match.group(5)),
            }
            routes.append(route)
            if route["destination"] == "0.0.0.0":
                has_default = True

        if not has_default:
            issues.append("No default route (0.0.0.0) found — connectivity issues likely")

        return {"data": {"routes": routes, "has_default_route": has_default}, "issues": issues}

    @staticmethod
    def _parse_arp(raw: str) -> dict[str, Any]:
        """Parse Windows 'arp -a' output."""
        entries: list[dict] = []
        issues: list[str] = []
        ip_to_mac: dict[str, list[str]] = {}

        pattern = re.compile(
            r"^\s*(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]+)\s+(\S+)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            entry = {
                "ip_address": match.group(1),
                "mac_address": match.group(2),
                "type": match.group(3),
            }
            entries.append(entry)
            ip_to_mac.setdefault(entry["ip_address"], []).append(entry["mac_address"])

        for ip, macs in ip_to_mac.items():
            if len(set(macs)) > 1:
                issues.append(f"POSSIBLE ARP SPOOFING: IP {ip} maps to multiple MACs: {', '.join(set(macs))}")

        return {"data": {"arp_entries": entries, "total": len(entries)}, "issues": issues}

    @staticmethod
    def _parse_tracert(raw: str) -> dict[str, Any]:
        """Parse 'tracert' output."""
        hops: list[dict] = []
        issues: list[str] = []
        target = re.search(r"Tracing route to\s+(\S+)\s+\[?(\d+\.\d+\.\d+\.\d+)?\]?", raw)

        pattern = re.compile(
            r"^\s*(\d+)\s+"
            r"(\*|<?\d+\s*ms)\s+"
            r"(\*|<?\d+\s*ms)\s+"
            r"(\*|<?\d+\s*ms)\s+"
            r"(\S+)?\s*\[?(\d+\.\d+\.\d+\.\d+)?\]?",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            hop: dict[str, Any] = {
                "hop_number": int(match.group(1)),
                "rtt1": match.group(2).strip(),
                "rtt2": match.group(3).strip(),
                "rtt3": match.group(4).strip(),
                "hostname": match.group(5),
                "ip_address": match.group(6),
            }
            hops.append(hop)
            if hop["rtt1"] == "*" and hop["rtt2"] == "*" and hop["rtt3"] == "*":
                issues.append(f"Hop {hop['hop_number']}: Request timed out — possible firewall blocking ICMP")

        return {
            "data": {
                "target": target.group(1) if target else None,
                "target_ip": target.group(2) if target else None,
                "hops": hops,
                "total_hops": len(hops),
            },
            "issues": issues,
        }

    @staticmethod
    def _parse_netstat(raw: str) -> dict[str, Any]:
        """Parse Windows 'netstat -an' output."""
        connections: list[dict] = []
        issues: list[str] = []

        pattern = re.compile(
            r"^\s*(TCP|UDP)\s+(\S+)\s+(\S+)\s*(\S+)?",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            connections.append({
                "protocol": match.group(1),
                "local_address": match.group(2),
                "foreign_address": match.group(3),
                "state": match.group(4) if match.group(4) else "",
            })

        time_wait = sum(1 for c in connections if c.get("state") == "TIME_WAIT")
        if time_wait > 100:
            issues.append(f"High TIME_WAIT count: {time_wait} — possible connection exhaustion")

        return {"data": {"connections": connections[:100], "total": len(connections)}, "issues": issues}

    @staticmethod
    def _parse_nslookup(raw: str) -> dict[str, Any]:
        """Parse 'nslookup' output."""
        data: dict[str, Any] = {}
        issues: list[str] = []

        server = re.search(r"Server:\s+(\S+)", raw)
        address = re.search(r"Address:\s+(\S+)", raw)
        data["dns_server"] = server.group(1) if server else None
        data["dns_address"] = address.group(1) if address else None

        answers = re.findall(r"Address:\s+(\d+\.\d+\.\d+\.\d+)", raw)
        data["resolved_addresses"] = answers[1:] if len(answers) > 1 else answers

        name = re.search(r"Name:\s+(\S+)", raw)
        data["name"] = name.group(1) if name else None

        if "can't find" in raw.lower() or "non-existent domain" in raw.lower():
            issues.append("DNS resolution FAILED — domain not found")
        if "server failed" in raw.lower():
            issues.append("DNS server failed to respond")

        return {"data": data, "issues": issues}

    @staticmethod
    def _parse_ping(raw: str) -> dict[str, Any]:
        """Parse 'ping' output."""
        data: dict[str, Any] = {}
        issues: list[str] = []

        target = re.search(r"Pinging\s+(\S+)", raw)
        data["target"] = target.group(1) if target else None

        stats = re.search(
            r"Packets: Sent = (\d+), Received = (\d+), Lost = (\d+) \((\d+)% loss\)",
            raw,
        )
        if stats:
            data["sent"] = int(stats.group(1))
            data["received"] = int(stats.group(2))
            data["lost"] = int(stats.group(3))
            data["loss_percent"] = int(stats.group(4))
            if data["loss_percent"] == 100:
                issues.append(f"100% packet loss to {data['target']} — host unreachable")
            elif data["loss_percent"] > 0:
                issues.append(f"{data['loss_percent']}% packet loss to {data['target']}")

        rtt = re.search(r"Minimum = (\d+)ms, Maximum = (\d+)ms, Average = (\d+)ms", raw)
        if rtt:
            data["min_rtt"] = int(rtt.group(1))
            data["max_rtt"] = int(rtt.group(2))
            data["avg_rtt"] = int(rtt.group(3))
            if data["avg_rtt"] > 100:
                issues.append(f"High latency: average RTT is {data['avg_rtt']}ms")

        if "Destination host unreachable" in raw:
            issues.append("Destination host unreachable — check routing and connectivity")
        if "Request timed out" in raw:
            issues.append("Request timed out — host may be down or ICMP blocked")

        return {"data": data, "issues": issues}

    @staticmethod
    def _parse_get_net_ip(raw: str) -> dict[str, Any]:
        """Parse 'Get-NetIPConfiguration' PowerShell output."""
        adapters: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"\n\n+", raw)

        for block in blocks:
            if not block.strip():
                continue
            adapter: dict[str, Any] = {}
            alias = re.search(r"InterfaceAlias\s*:\s*(.+)", block)
            index = re.search(r"InterfaceIndex\s*:\s*(\d+)", block)
            ipv4 = re.search(r"IPv4Address\s*:\s*(\S+)", block)
            gateway = re.search(r"IPv4DefaultGateway\s*:\s*(\S+)", block)
            dns = re.search(r"DNSServer\s*:\s*(\S+)", block)

            if alias:
                adapter["interface_alias"] = alias.group(1).strip()
            if index:
                adapter["interface_index"] = int(index.group(1))
            if ipv4:
                adapter["ipv4_address"] = ipv4.group(1)
            if gateway:
                adapter["default_gateway"] = gateway.group(1)
            if dns:
                adapter["dns_server"] = dns.group(1)

            if adapter:
                adapters.append(adapter)

        return {"data": {"adapters": adapters}, "issues": issues}
