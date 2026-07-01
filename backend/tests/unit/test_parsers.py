"""
NetMind AI — Parser Unit Tests
Comprehensive tests for all network output parsers.
"""

import pytest

from app.parsers.cisco import CiscoParser
from app.parsers.config_diff import ConfigDiffParser
from app.parsers.linux import LinuxParser
from app.parsers.syslog import SyslogParser
from app.parsers.windows import WindowsParser


class TestCiscoParser:
    """Tests for CiscoParser."""

    def test_parse_show_ip_interface_brief(self, sample_cisco_show_ip_interface_brief):
        result = CiscoParser.parse(sample_cisco_show_ip_interface_brief, "show ip interface brief")
        assert result["command"] == "show ip interface brief"
        assert result["parser"] == "cisco"
        data = result["data"]
        assert "interfaces" in data
        assert len(data["interfaces"]) >= 4
        # Check for down interface detection
        assert len(result["issues"]) > 0
        # Serial0/0/0 is up/down
        up_down = [i for i in result["issues"] if "up/down" in i.lower() or "Serial" in i]
        assert len(up_down) > 0

    def test_parse_show_vlan_brief(self, sample_cisco_show_vlan_brief):
        result = CiscoParser.parse(sample_cisco_show_vlan_brief, "show vlan brief")
        data = result["data"]
        assert "vlans" in data
        assert data["total_vlans"] >= 6
        # VLAN 30 SERVERS has no ports
        no_port_issues = [i for i in result["issues"] if "no ports" in i.lower()]
        assert len(no_port_issues) > 0

    def test_parse_show_ip_route(self, sample_cisco_show_ip_route):
        result = CiscoParser.parse(sample_cisco_show_ip_route, "show ip route")
        data = result["data"]
        assert "routes" in data
        # Should detect no default route
        assert len(result["issues"]) > 0
        no_default = [i for i in result["issues"] if "default route" in i.lower()]
        assert len(no_default) > 0

    def test_parse_running_config(self, sample_cisco_running_config):
        result = CiscoParser.parse(sample_cisco_running_config, "show running-config")
        data = result["data"]
        assert data["hostname"] == "CoreRouter"
        assert len(data["interfaces"]) >= 2
        # Should detect security issues
        issues = result["issues"]
        assert len(issues) > 0
        # enable password instead of enable secret
        password_issues = [i for i in issues if "enable password" in i.lower()]
        assert len(password_issues) > 0

    def test_auto_detect_command(self, sample_cisco_show_ip_interface_brief):
        detected = CiscoParser.detect_command(sample_cisco_show_ip_interface_brief)
        assert detected == "show ip interface brief"

    def test_auto_detect_vlan(self, sample_cisco_show_vlan_brief):
        detected = CiscoParser.detect_command(sample_cisco_show_vlan_brief)
        assert detected == "show vlan brief"


class TestLinuxParser:
    """Tests for LinuxParser."""

    def test_parse_ip_addr(self, sample_linux_ip_addr):
        result = LinuxParser.parse(sample_linux_ip_addr, "ip addr")
        assert result["parser"] == "linux"
        data = result["data"]
        assert "interfaces" in data
        # eth1 is DOWN
        issues = result["issues"]
        down_issues = [i for i in issues if "DOWN" in i]
        assert len(down_issues) > 0

    def test_auto_detect_ip_addr(self, sample_linux_ip_addr):
        detected = LinuxParser.detect_command(sample_linux_ip_addr)
        assert detected == "ip addr"


class TestWindowsParser:
    """Tests for WindowsParser."""

    def test_parse_ipconfig(self, sample_windows_ipconfig):
        result = WindowsParser.parse(sample_windows_ipconfig, "ipconfig")
        assert result["parser"] == "windows"
        data = result["data"]
        assert "adapters" in data
        assert len(data["adapters"]) >= 2
        # Ethernet 2 is disconnected
        issues = result["issues"]
        disconnect_issues = [i for i in issues if "disconnected" in i.lower()]
        assert len(disconnect_issues) > 0

    def test_auto_detect_ipconfig(self, sample_windows_ipconfig):
        detected = WindowsParser.detect_command(sample_windows_ipconfig)
        assert detected == "ipconfig"


class TestSyslogParser:
    """Tests for SyslogParser."""

    def test_detect_cisco_log(self):
        cisco_log = """*Mar  1 00:00:01: %LINK-3-UPDOWN: Interface GigabitEthernet0/0, changed state to up
*Mar  1 00:00:02: %LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to up
*Mar  1 00:00:03: %SYS-5-CONFIG_I: Configured from console"""
        result = SyslogParser.parse(cisco_log)
        assert result["log_type"] == "cisco_log"
        assert len(result["data"]["entries"]) >= 2

    def test_detect_json_log(self):
        json_log = """{"level": "error", "message": "Connection refused", "timestamp": "2024-01-01T00:00:00Z"}
{"level": "info", "message": "Server started", "timestamp": "2024-01-01T00:00:01Z"}"""
        result = SyslogParser.parse(json_log)
        assert result["log_type"] == "json_log"
        assert len(result["data"]["entries"]) == 2
        assert len(result["issues"]) >= 1  # error entry detected

    def test_detect_text_log(self):
        text_log = """Connection timeout to 10.0.0.1
Error: Unable to reach gateway
Warning: High latency detected"""
        result = SyslogParser.parse(text_log)
        assert result["log_type"] == "text_log"
        assert result["data"]["pattern_counts"].get("error", 0) > 0
        assert result["data"]["pattern_counts"].get("timeout", 0) > 0


class TestConfigDiffParser:
    """Tests for ConfigDiffParser."""

    def test_basic_diff(self):
        config_a = """hostname Router1
interface GigabitEthernet0/0
 ip address 10.0.0.1 255.255.255.0
 no shutdown
!
access-list 100 permit ip any any"""

        config_b = """hostname Router1
interface GigabitEthernet0/0
 ip address 10.0.0.2 255.255.255.0
 no shutdown
!
access-list 100 deny ip 10.0.0.0 0.0.0.255 any
access-list 100 permit ip any any"""

        result = ConfigDiffParser.compare(config_a, config_b)
        assert result["total_additions"] > 0
        assert result["total_removals"] > 0
        assert len(result["security_changes"]) > 0
        assert result["severity"] in ["critical", "high", "medium", "low"]
        assert 0 <= result["similarity_score"] <= 1
