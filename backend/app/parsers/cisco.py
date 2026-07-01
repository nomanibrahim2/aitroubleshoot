"""
NetMind AI — Cisco CLI Output Parser
Regex-based parsers for 20+ Cisco show commands.
Extracts structured data from raw CLI output.
"""

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedInterface:
    name: str
    ip_address: str | None = None
    subnet_mask: str | None = None
    status: str = "unknown"
    protocol: str = "unknown"
    speed: str | None = None
    duplex: str | None = None
    mtu: int | None = None
    input_errors: int = 0
    output_errors: int = 0
    crc_errors: int = 0
    input_packets: int = 0
    output_packets: int = 0


@dataclass
class ParsedRoute:
    network: str
    mask: str
    next_hop: str | None = None
    interface: str | None = None
    protocol: str = "unknown"  # C, S, O, B, R, D
    metric: int | None = None
    admin_distance: int | None = None


@dataclass
class ParsedVLAN:
    vlan_id: int
    name: str
    status: str = "active"
    ports: list[str] = field(default_factory=list)


@dataclass
class ParsedNeighbor:
    device_id: str
    local_interface: str
    hold_time: int | None = None
    capability: str | None = None
    platform: str | None = None
    remote_interface: str | None = None


@dataclass
class ParsedACLEntry:
    acl_name: str
    acl_type: str  # standard, extended
    sequence: int | None = None
    action: str = ""  # permit, deny
    protocol: str | None = None
    source: str | None = None
    destination: str | None = None
    matches: int = 0


class CiscoParser:
    """Parse Cisco IOS/IOS-XE CLI command outputs into structured data."""

    COMMAND_PATTERNS: dict[str, str] = {
        "show ip interface brief": r"show\s+ip\s+interface\s+brief",
        "show interfaces": r"show\s+interfaces?\s*(?!trunk)",
        "show running-config": r"show\s+run",
        "show vlan brief": r"show\s+vlan\s+brief",
        "show ip route": r"show\s+ip\s+route",
        "show arp": r"show\s+arp",
        "show cdp neighbors": r"show\s+cdp\s+neighbors",
        "show spanning-tree": r"show\s+spanning-tree",
        "show logging": r"show\s+logging",
        "show version": r"show\s+version",
        "show mac address-table": r"show\s+mac\s+address",
        "show ip ospf neighbor": r"show\s+ip\s+ospf\s+neighbor",
        "show bgp summary": r"show\s+(?:ip\s+)?bgp\s+summary",
        "show access-lists": r"show\s+(?:ip\s+)?access-lists?",
        "show etherchannel summary": r"show\s+etherchannel\s+summary",
        "show interfaces trunk": r"show\s+interfaces?\s+trunk",
        "show standby": r"show\s+standby",
        "show ip nat translations": r"show\s+ip\s+nat\s+trans",
        "show processes cpu": r"show\s+processes?\s+cpu",
        "show inventory": r"show\s+inventory",
    }

    @classmethod
    def detect_command(cls, raw_input: str) -> str | None:
        """Auto-detect the Cisco command from the output."""
        first_lines = "\n".join(raw_input.strip().split("\n")[:5]).lower()
        for cmd, pattern in cls.COMMAND_PATTERNS.items():
            if re.search(pattern, first_lines, re.IGNORECASE):
                return cmd
        # Heuristic detection based on output patterns
        if re.search(r"Interface\s+IP-Address\s+OK\?\s+Method\s+Status\s+Protocol", raw_input):
            return "show ip interface brief"
        if re.search(r"VLAN\s+Name\s+Status\s+Ports", raw_input):
            return "show vlan brief"
        if re.search(r"Codes:\s+[CSLR]", raw_input) and re.search(r"\d+\.\d+\.\d+\.\d+/\d+", raw_input):
            return "show ip route"
        if re.search(r"Device\s*ID\s+Local\s+Intrfce", raw_input, re.IGNORECASE):
            return "show cdp neighbors"
        if re.search(r"hostname\s+\w+", raw_input) or re.search(r"^interface\s+", raw_input, re.MULTILINE):
            return "show running-config"
        return None

    @classmethod
    def parse(cls, raw_input: str, command: str | None = None) -> dict[str, Any]:
        """Parse Cisco CLI output. Auto-detects command if not specified."""
        if command is None:
            command = cls.detect_command(raw_input)

        result: dict[str, Any] = {
            "command": command or "unknown",
            "parser": "cisco",
            "raw_length": len(raw_input),
            "data": {},
            "issues": [],
            "warnings": [],
        }

        if command is None:
            result["data"] = {"raw_text": raw_input}
            return result

        parser_map = {
            "show ip interface brief": cls._parse_ip_interface_brief,
            "show interfaces": cls._parse_interfaces,
            "show running-config": cls._parse_running_config,
            "show vlan brief": cls._parse_vlan_brief,
            "show ip route": cls._parse_ip_route,
            "show arp": cls._parse_arp,
            "show cdp neighbors": cls._parse_cdp_neighbors,
            "show logging": cls._parse_logging,
            "show version": cls._parse_version,
            "show mac address-table": cls._parse_mac_table,
            "show ip ospf neighbor": cls._parse_ospf_neighbor,
            "show bgp summary": cls._parse_bgp_summary,
            "show access-lists": cls._parse_access_lists,
            "show spanning-tree": cls._parse_spanning_tree,
            "show etherchannel summary": cls._parse_etherchannel,
            "show interfaces trunk": cls._parse_trunk,
            "show standby": cls._parse_standby,
            "show ip nat translations": cls._parse_nat,
            "show processes cpu": cls._parse_cpu,
            "show inventory": cls._parse_inventory,
        }

        parser_fn = parser_map.get(command)
        if parser_fn:
            parsed = parser_fn(raw_input)
            result["data"] = parsed.get("data", {})
            result["issues"] = parsed.get("issues", [])
            result["warnings"] = parsed.get("warnings", [])
        else:
            result["data"] = {"raw_text": raw_input}

        return result

    @staticmethod
    def _parse_ip_interface_brief(raw: str) -> dict[str, Any]:
        """Parse 'show ip interface brief' output."""
        interfaces: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(
            r"^(\S+)\s+"
            r"(\d+\.\d+\.\d+\.\d+|unassigned)\s+"
            r"(YES|NO)\s+"
            r"(\S+)\s+"
            r"(administratively\s+down|up|down)\s+"
            r"(up|down)",
            re.MULTILINE | re.IGNORECASE,
        )
        for match in pattern.finditer(raw):
            iface = {
                "name": match.group(1),
                "ip_address": match.group(2) if match.group(2) != "unassigned" else None,
                "ok": match.group(3),
                "method": match.group(4),
                "status": match.group(5).strip().lower(),
                "protocol": match.group(6).strip().lower(),
            }
            interfaces.append(iface)
            if "down" in iface["status"]:
                issues.append(f"Interface {iface['name']} is {iface['status']}")
            if iface["status"] == "up" and iface["protocol"] == "down":
                issues.append(
                    f"Interface {iface['name']} is up/down — possible L2 issue (cable, speed mismatch)"
                )
            if iface["ip_address"] is None and iface["status"] == "up":
                issues.append(f"Interface {iface['name']} is up but has no IP address assigned")

        return {"data": {"interfaces": interfaces, "total_interfaces": len(interfaces)}, "issues": issues}

    @staticmethod
    def _parse_interfaces(raw: str) -> dict[str, Any]:
        """Parse 'show interfaces' output."""
        interfaces: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"(?=^\S+\s+is\s+)", raw, flags=re.MULTILINE)
        for block in blocks:
            if not block.strip():
                continue
            header = re.match(r"^(\S+)\s+is\s+(.*?),\s*line protocol is\s+(\S+)", block)
            if not header:
                continue
            iface: dict[str, Any] = {
                "name": header.group(1),
                "status": header.group(2).strip().lower(),
                "protocol": header.group(3).strip().lower(),
            }
            # Extract errors
            input_errors = re.search(r"(\d+)\s+input errors", block)
            output_errors = re.search(r"(\d+)\s+output errors", block)
            crc = re.search(r"(\d+)\s+CRC", block)
            collisions = re.search(r"(\d+)\s+collisions", block)
            mtu_match = re.search(r"MTU\s+(\d+)", block)

            iface["input_errors"] = int(input_errors.group(1)) if input_errors else 0
            iface["output_errors"] = int(output_errors.group(1)) if output_errors else 0
            iface["crc_errors"] = int(crc.group(1)) if crc else 0
            iface["collisions"] = int(collisions.group(1)) if collisions else 0
            iface["mtu"] = int(mtu_match.group(1)) if mtu_match else None

            interfaces.append(iface)

            if iface["input_errors"] > 0:
                issues.append(f"{iface['name']}: {iface['input_errors']} input errors detected")
            if iface["crc_errors"] > 0:
                issues.append(f"{iface['name']}: {iface['crc_errors']} CRC errors — possible physical layer issue")
            if iface["collisions"] > 100:
                issues.append(f"{iface['name']}: {iface['collisions']} collisions — check duplex settings")

        return {"data": {"interfaces": interfaces}, "issues": issues}

    @staticmethod
    def _parse_running_config(raw: str) -> dict[str, Any]:
        """Parse 'show running-config' output."""
        config: dict[str, Any] = {
            "hostname": None,
            "interfaces": [],
            "acls": [],
            "routing": [],
            "vlans": [],
            "aaa": [],
            "services": [],
            "banners": [],
        }
        issues: list[str] = []
        warnings: list[str] = []

        # Hostname
        hostname_match = re.search(r"^hostname\s+(\S+)", raw, re.MULTILINE)
        if hostname_match:
            config["hostname"] = hostname_match.group(1)

        # Interfaces
        iface_blocks = re.findall(r"^interface\s+(\S+)\n((?:\s+.*\n)*)", raw, re.MULTILINE)
        for name, body in iface_blocks:
            iface_config: dict[str, Any] = {"name": name, "config_lines": body.strip().split("\n")}
            ip_match = re.search(r"ip address\s+(\S+)\s+(\S+)", body)
            if ip_match:
                iface_config["ip_address"] = ip_match.group(1)
                iface_config["subnet_mask"] = ip_match.group(2)
            if "shutdown" in body:
                iface_config["shutdown"] = True
            if "no ip address" in body:
                iface_config["no_ip"] = True
            config["interfaces"].append(iface_config)

        # Security checks
        if "enable secret" not in raw and "enable password" not in raw:
            issues.append("No enable secret/password configured — security risk")
        if "service password-encryption" not in raw:
            warnings.append("'service password-encryption' not enabled — passwords visible in plaintext")
        if "no ip http server" not in raw and "ip http server" in raw:
            issues.append("HTTP server enabled — consider disabling for security")
        if "logging" not in raw:
            warnings.append("No logging configured — events may not be captured")
        if re.search(r"enable password\s+\S+", raw) and "enable secret" not in raw:
            issues.append("Using 'enable password' instead of 'enable secret' — weak encryption")
        if "no service tcp-small-servers" not in raw:
            warnings.append("TCP small-servers may be enabled — consider disabling")
        if "line vty" in raw and "transport input ssh" not in raw:
            warnings.append("VTY lines may allow Telnet — consider 'transport input ssh' only")

        return {"data": config, "issues": issues, "warnings": warnings}

    @staticmethod
    def _parse_vlan_brief(raw: str) -> dict[str, Any]:
        """Parse 'show vlan brief' output."""
        vlans: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(r"^(\d+)\s+(\S+)\s+(active|act/unsup|suspend)\s*(.*?)$", re.MULTILINE)
        for match in pattern.finditer(raw):
            vlan: dict[str, Any] = {
                "id": int(match.group(1)),
                "name": match.group(2),
                "status": match.group(3),
                "ports": [p.strip() for p in match.group(4).split(",") if p.strip()],
            }
            vlans.append(vlan)
            if vlan["status"] != "active":
                issues.append(f"VLAN {vlan['id']} ({vlan['name']}) is {vlan['status']}")
            if not vlan["ports"] and vlan["id"] not in [1, 1002, 1003, 1004, 1005]:
                issues.append(f"VLAN {vlan['id']} ({vlan['name']}) has no ports assigned")

        return {"data": {"vlans": vlans, "total_vlans": len(vlans)}, "issues": issues}

    @staticmethod
    def _parse_ip_route(raw: str) -> dict[str, Any]:
        """Parse 'show ip route' output."""
        routes: list[dict] = []
        issues: list[str] = []
        protocol_map = {
            "C": "connected", "L": "local", "S": "static",
            "O": "OSPF", "B": "BGP", "R": "RIP", "D": "EIGRP",
            "i": "IS-IS", "E": "EGP",
        }
        pattern = re.compile(
            r"^([CLSOBRDEI*>i]+)\s+"
            r"(\d+\.\d+\.\d+\.\d+(?:/\d+)?)\s+"
            r"(?:\[(\d+)/(\d+)\])?\s*"
            r"(?:via\s+(\d+\.\d+\.\d+\.\d+))?,?\s*"
            r"(?:(\S+))?",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            code = match.group(1).strip()
            protocol = protocol_map.get(code[0], code) if code else "unknown"
            route: dict[str, Any] = {
                "code": code,
                "protocol": protocol,
                "network": match.group(2),
                "admin_distance": int(match.group(3)) if match.group(3) else None,
                "metric": int(match.group(4)) if match.group(4) else None,
                "next_hop": match.group(5),
                "interface": match.group(6),
            }
            routes.append(route)

        # Check for default route
        has_default = any(
            r["network"] in ["0.0.0.0/0", "0.0.0.0"] for r in routes
        )
        if not has_default:
            issues.append("No default route (0.0.0.0/0) found — may cause connectivity issues")

        return {"data": {"routes": routes, "total_routes": len(routes), "has_default_route": has_default}, "issues": issues}

    @staticmethod
    def _parse_arp(raw: str) -> dict[str, Any]:
        """Parse 'show arp' output."""
        entries: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(
            r"^(\S+)\s+"
            r"(\d+\.\d+\.\d+\.\d+)\s+"
            r"(\d+|-)\s+"
            r"([0-9a-fA-F.:-]+|Incomplete)\s+"
            r"(\S+)\s+"
            r"(\S+)",
            re.MULTILINE,
        )
        ip_to_mac: dict[str, list[str]] = {}
        for match in pattern.finditer(raw):
            entry = {
                "protocol": match.group(1),
                "ip_address": match.group(2),
                "age": match.group(3),
                "mac_address": match.group(4),
                "type": match.group(5),
                "interface": match.group(6),
            }
            entries.append(entry)
            if entry["mac_address"] == "Incomplete":
                issues.append(f"Incomplete ARP entry for {entry['ip_address']} — host may be unreachable")
            # Track duplicate IPs (ARP spoofing)
            if entry["mac_address"] != "Incomplete":
                ip_to_mac.setdefault(entry["ip_address"], []).append(entry["mac_address"])

        for ip, macs in ip_to_mac.items():
            if len(set(macs)) > 1:
                issues.append(f"POSSIBLE ARP SPOOFING: IP {ip} has multiple MAC addresses: {', '.join(set(macs))}")

        return {"data": {"arp_entries": entries, "total_entries": len(entries)}, "issues": issues}

    @staticmethod
    def _parse_cdp_neighbors(raw: str) -> dict[str, Any]:
        """Parse 'show cdp neighbors' output."""
        neighbors: list[dict] = []
        pattern = re.compile(
            r"^(\S+)\s+"
            r"(\S+\s*\S*)\s+"
            r"(\d+)\s+"
            r"([RTSB\s]+)\s+"
            r"(\S+)\s+"
            r"(\S+\s*\S*)\s*$",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            neighbors.append({
                "device_id": match.group(1),
                "local_interface": match.group(2).strip(),
                "holdtime": int(match.group(3)),
                "capability": match.group(4).strip(),
                "platform": match.group(5),
                "port_id": match.group(6).strip(),
            })

        return {"data": {"neighbors": neighbors, "total_neighbors": len(neighbors)}, "issues": []}

    @staticmethod
    def _parse_logging(raw: str) -> dict[str, Any]:
        """Parse 'show logging' output — extract log entries and detect patterns."""
        entries: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(
            r"^\*?(\w+\s+\d+\s+[\d:]+(?:\.\d+)?):?\s+%(\S+)-(\d)-(\S+):\s+(.*)$",
            re.MULTILINE,
        )
        severity_counts: dict[int, int] = {}
        for match in pattern.finditer(raw):
            sev = int(match.group(3))
            entry = {
                "timestamp": match.group(1),
                "facility": match.group(2),
                "severity": sev,
                "mnemonic": match.group(4),
                "message": match.group(5),
            }
            entries.append(entry)
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

        if severity_counts.get(0, 0) > 0 or severity_counts.get(1, 0) > 0:
            issues.append(f"CRITICAL/ALERT log entries detected: {severity_counts.get(0, 0) + severity_counts.get(1, 0)} entries")
        if severity_counts.get(2, 0) > 0:
            issues.append(f"{severity_counts[2]} critical-level log entries found")

        # Detect flapping
        flap_pattern = re.compile(r"UPDOWN|CHANGED|LINK-3-UPDOWN|LINEPROTO-5-UPDOWN", re.IGNORECASE)
        flap_count = len(flap_pattern.findall(raw))
        if flap_count > 5:
            issues.append(f"Interface flapping detected: {flap_count} up/down events")

        return {
            "data": {"entries": entries[-100:], "total_entries": len(entries), "severity_counts": severity_counts},
            "issues": issues,
        }

    @staticmethod
    def _parse_version(raw: str) -> dict[str, Any]:
        """Parse 'show version' output."""
        data: dict[str, Any] = {}
        hostname = re.search(r"(\S+)\s+uptime is", raw)
        if hostname:
            data["hostname"] = hostname.group(1)
        uptime = re.search(r"uptime is\s+(.+)", raw)
        if uptime:
            data["uptime"] = uptime.group(1).strip()
        ios_version = re.search(r"(?:IOS|Software).*Version\s+(\S+)", raw)
        if ios_version:
            data["ios_version"] = ios_version.group(1).strip(",")
        model = re.search(r"[Cc]isco\s+(\S+).*memory", raw)
        if model:
            data["model"] = model.group(1)
        memory = re.search(r"(\d+K/\d+K)\s+bytes of memory", raw)
        if memory:
            data["memory"] = memory.group(1)
        serial = re.search(r"Processor board ID\s+(\S+)", raw)
        if serial:
            data["serial_number"] = serial.group(1)

        return {"data": data, "issues": []}

    @staticmethod
    def _parse_mac_table(raw: str) -> dict[str, Any]:
        """Parse 'show mac address-table' output."""
        entries: list[dict] = []
        pattern = re.compile(
            r"^\s*(\d+)\s+([0-9a-fA-F.]+)\s+(\S+)\s+(\S+)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            entries.append({
                "vlan": int(match.group(1)),
                "mac_address": match.group(2),
                "type": match.group(3),
                "port": match.group(4),
            })
        return {"data": {"mac_entries": entries, "total_entries": len(entries)}, "issues": []}

    @staticmethod
    def _parse_ospf_neighbor(raw: str) -> dict[str, Any]:
        """Parse 'show ip ospf neighbor' output."""
        neighbors: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(
            r"^(\d+\.\d+\.\d+\.\d+)\s+(\d+)\s+(\S+)/\s*(\S+)\s+(\S+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\S+)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            state = match.group(3)
            neighbor = {
                "neighbor_id": match.group(1),
                "priority": int(match.group(2)),
                "state": state,
                "role": match.group(4),
                "dead_time": match.group(5),
                "address": match.group(6),
                "interface": match.group(7),
            }
            neighbors.append(neighbor)
            if state not in ["FULL", "2WAY"]:
                issues.append(
                    f"OSPF neighbor {neighbor['neighbor_id']} stuck in {state} state on {neighbor['interface']}"
                )

        return {"data": {"ospf_neighbors": neighbors}, "issues": issues}

    @staticmethod
    def _parse_bgp_summary(raw: str) -> dict[str, Any]:
        """Parse 'show bgp summary' output."""
        neighbors: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(
            r"^(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\S+)\s+(\S+)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            state = match.group(9)
            neighbor = {
                "neighbor": match.group(1),
                "as_number": int(match.group(2)),
                "state_pfxrcd": state,
            }
            neighbors.append(neighbor)
            if not state.isdigit():
                issues.append(f"BGP neighbor {neighbor['neighbor']} (AS {neighbor['as_number']}) is in {state} state")

        return {"data": {"bgp_neighbors": neighbors}, "issues": issues}

    @staticmethod
    def _parse_access_lists(raw: str) -> dict[str, Any]:
        """Parse 'show access-lists' output."""
        acls: list[dict] = []
        current_acl: dict[str, Any] | None = None

        for line in raw.split("\n"):
            acl_header = re.match(r"^(Standard|Extended)\s+IP\s+access\s+list\s+(\S+)", line)
            if acl_header:
                if current_acl:
                    acls.append(current_acl)
                current_acl = {
                    "type": acl_header.group(1).lower(),
                    "name": acl_header.group(2),
                    "entries": [],
                }
                continue
            if current_acl:
                entry_match = re.match(r"^\s+(\d+)\s+(permit|deny)\s+(.+)", line)
                if entry_match:
                    match_count = re.search(r"\((\d+)\s+match", line)
                    current_acl["entries"].append({
                        "sequence": int(entry_match.group(1)),
                        "action": entry_match.group(2),
                        "rule": entry_match.group(3).strip(),
                        "matches": int(match_count.group(1)) if match_count else 0,
                    })

        if current_acl:
            acls.append(current_acl)

        return {"data": {"access_lists": acls, "total_acls": len(acls)}, "issues": []}

    @staticmethod
    def _parse_spanning_tree(raw: str) -> dict[str, Any]:
        """Parse 'show spanning-tree' output."""
        vlans: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"VLAN(\d+)", raw)
        for i in range(1, len(blocks), 2):
            vlan_id = int(blocks[i])
            block = blocks[i + 1] if i + 1 < len(blocks) else ""
            root = re.search(r"Root ID\s+Priority\s+(\d+)", block)
            bridge = re.search(r"Bridge ID\s+Priority\s+(\d+)", block)
            vlan_info: dict[str, Any] = {
                "vlan_id": vlan_id,
                "root_priority": int(root.group(1)) if root else None,
                "bridge_priority": int(bridge.group(1)) if bridge else None,
            }
            vlans.append(vlan_info)
            if vlan_info["root_priority"] and vlan_info["bridge_priority"]:
                if vlan_info["root_priority"] == vlan_info["bridge_priority"]:
                    issues.append(f"This switch is the ROOT bridge for VLAN {vlan_id}")
            if re.search(r"BLK|BLOCKING", block, re.IGNORECASE):
                issues.append(f"Blocked port(s) detected in VLAN {vlan_id} STP topology")

        return {"data": {"stp_vlans": vlans}, "issues": issues}

    @staticmethod
    def _parse_etherchannel(raw: str) -> dict[str, Any]:
        """Parse 'show etherchannel summary' output."""
        channels: list[dict] = []
        issues: list[str] = []
        pattern = re.compile(r"^(\d+)\s+(\S+)\((\S+)\)\s+(\S+)\s+(.+)$", re.MULTILINE)
        for match in pattern.finditer(raw):
            flags = match.group(3)
            channel = {
                "group": int(match.group(1)),
                "port_channel": match.group(2),
                "flags": flags,
                "protocol": match.group(4),
                "ports": match.group(5).strip(),
            }
            channels.append(channel)
            if "D" in flags:
                issues.append(f"EtherChannel group {channel['group']} is DOWN")
            if "s" in flags:
                issues.append(f"EtherChannel group {channel['group']} has suspended members")

        return {"data": {"etherchannels": channels}, "issues": issues}

    @staticmethod
    def _parse_trunk(raw: str) -> dict[str, Any]:
        """Parse 'show interfaces trunk' output."""
        trunks: list[dict] = []
        pattern = re.compile(r"^(\S+)\s+(on|desirable|auto|off)\s+(\S+)\s+(\S+)\s+(\S+)", re.MULTILINE)
        for match in pattern.finditer(raw):
            trunks.append({
                "port": match.group(1),
                "mode": match.group(2),
                "encapsulation": match.group(3),
                "status": match.group(4),
                "native_vlan": match.group(5),
            })
        return {"data": {"trunks": trunks}, "issues": []}

    @staticmethod
    def _parse_standby(raw: str) -> dict[str, Any]:
        """Parse 'show standby' output."""
        groups: list[dict] = []
        issues: list[str] = []
        blocks = re.split(r"(?=^\S+\s+-\s+Group)", raw, flags=re.MULTILINE)
        for block in blocks:
            if not block.strip():
                continue
            state_match = re.search(r"State is\s+(\S+)", block)
            vip_match = re.search(r"Virtual IP address is\s+(\S+)", block)
            priority_match = re.search(r"Priority\s+(\d+)", block)
            if state_match:
                group: dict[str, Any] = {
                    "state": state_match.group(1),
                    "virtual_ip": vip_match.group(1) if vip_match else None,
                    "priority": int(priority_match.group(1)) if priority_match else None,
                }
                groups.append(group)
                if group["state"].lower() not in ["active", "standby"]:
                    issues.append(f"HSRP group in unexpected state: {group['state']}")

        return {"data": {"hsrp_groups": groups}, "issues": issues}

    @staticmethod
    def _parse_nat(raw: str) -> dict[str, Any]:
        """Parse 'show ip nat translations' output."""
        translations: list[dict] = []
        pattern = re.compile(
            r"^(\S+)\s+(\d+\.\d+\.\d+\.\d+(?::\d+)?)\s+(\d+\.\d+\.\d+\.\d+(?::\d+)?)\s+(\d+\.\d+\.\d+\.\d+(?::\d+)?)\s+(\d+\.\d+\.\d+\.\d+(?::\d+)?)",
            re.MULTILINE,
        )
        for match in pattern.finditer(raw):
            translations.append({
                "protocol": match.group(1),
                "inside_global": match.group(2),
                "inside_local": match.group(3),
                "outside_local": match.group(4),
                "outside_global": match.group(5),
            })
        return {"data": {"nat_translations": translations, "total": len(translations)}, "issues": []}

    @staticmethod
    def _parse_cpu(raw: str) -> dict[str, Any]:
        """Parse 'show processes cpu' output."""
        issues: list[str] = []
        cpu_match = re.search(
            r"CPU utilization for five seconds:\s*(\d+)%/(\d+)%;\s*one minute:\s*(\d+)%;\s*five minutes:\s*(\d+)%",
            raw,
        )
        data: dict[str, Any] = {}
        if cpu_match:
            five_sec = int(cpu_match.group(1))
            data = {
                "five_seconds": five_sec,
                "five_seconds_interrupt": int(cpu_match.group(2)),
                "one_minute": int(cpu_match.group(3)),
                "five_minutes": int(cpu_match.group(4)),
            }
            if five_sec > 80:
                issues.append(f"HIGH CPU utilization: {five_sec}% — investigate top processes")
            elif five_sec > 50:
                issues.append(f"Elevated CPU utilization: {five_sec}%")

        return {"data": data, "issues": issues}

    @staticmethod
    def _parse_inventory(raw: str) -> dict[str, Any]:
        """Parse 'show inventory' output."""
        items: list[dict] = []
        pattern = re.compile(
            r'NAME:\s*"([^"]+)".*?DESCR:\s*"([^"]*)".*?'
            r"PID:\s*(\S*)\s*,\s*VID:\s*(\S*)\s*,\s*SN:\s*(\S*)",
            re.DOTALL,
        )
        for match in pattern.finditer(raw):
            items.append({
                "name": match.group(1),
                "description": match.group(2),
                "pid": match.group(3),
                "vid": match.group(4),
                "serial": match.group(5),
            })
        return {"data": {"inventory": items, "total_items": len(items)}, "issues": []}
