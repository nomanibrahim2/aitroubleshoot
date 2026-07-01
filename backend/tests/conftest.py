"""
NetMind AI — Test Fixtures
Pytest configuration with async support, test database, and sample data.
"""

import asyncio
from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import MagicMock

import pytest
import pytest_asyncio


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_cisco_show_ip_interface_brief() -> str:
    """Sample 'show ip interface brief' output."""
    return """Router#show ip interface brief
Interface              IP-Address      OK? Method Status                Protocol
GigabitEthernet0/0     10.0.0.1        YES manual up                    up
GigabitEthernet0/1     192.168.1.1     YES manual up                    up
GigabitEthernet0/2     unassigned      YES unset  administratively down down
Serial0/0/0            172.16.0.1      YES manual up                    down
Loopback0              1.1.1.1         YES manual up                    up
Vlan1                  unassigned      YES unset  up                    up"""


@pytest.fixture
def sample_cisco_show_vlan_brief() -> str:
    """Sample 'show vlan brief' output."""
    return """Switch#show vlan brief

VLAN Name                             Status    Ports
---- -------------------------------- --------- -------------------------------
1    default                          active    Gi0/1, Gi0/2
10   ENGINEERING                      active    Gi0/3, Gi0/4
20   MARKETING                        active    Gi0/5
30   SERVERS                          active
100  MANAGEMENT                       active    Gi0/10
999  PARKING_LOT                      active
1002 fddi-default                     act/unsup
1003 token-ring-default               act/unsup
1004 fddinet-default                  act/unsup
1005 trnet-default                    act/unsup"""


@pytest.fixture
def sample_cisco_show_ip_route() -> str:
    """Sample 'show ip route' output."""
    return """Router#show ip route
Codes: C - connected, S - static, R - RIP, M - mobile, B - BGP
       D - EIGRP, O - OSPF, i - IS-IS

Gateway of last resort is not set

C    10.0.0.0/24 is directly connected, GigabitEthernet0/0
L    10.0.0.1/32 is directly connected, GigabitEthernet0/0
S    192.168.2.0/24 [1/0] via 10.0.0.254
O    172.16.0.0/16 [110/2] via 10.0.0.2, 00:05:23, GigabitEthernet0/0
C    192.168.1.0/24 is directly connected, GigabitEthernet0/1"""


@pytest.fixture
def sample_cisco_running_config() -> str:
    """Sample running configuration."""
    return """!
hostname CoreRouter
!
enable password cisco123
!
interface GigabitEthernet0/0
 ip address 10.0.0.1 255.255.255.0
 no shutdown
!
interface GigabitEthernet0/1
 ip address 192.168.1.1 255.255.255.0
 shutdown
!
ip http server
!
line vty 0 4
 transport input telnet ssh
!
end"""


@pytest.fixture
def sample_linux_ip_addr() -> str:
    """Sample 'ip addr' output."""
    return """1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 state UNKNOWN
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
    inet 127.0.0.1/8 scope host lo
    inet6 ::1/128 scope host
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 state UP
    link/ether 00:0c:29:ab:cd:ef brd ff:ff:ff:ff:ff:ff
    inet 192.168.1.100/24 brd 192.168.1.255 scope global eth0
    inet6 fe80::20c:29ff:feab:cdef/64 scope link
3: eth1: <BROADCAST,MULTICAST> mtu 1500 state DOWN
    link/ether 00:0c:29:ab:cd:f0 brd ff:ff:ff:ff:ff:ff"""


@pytest.fixture
def sample_windows_ipconfig() -> str:
    """Sample 'ipconfig /all' output."""
    return """Windows IP Configuration

Ethernet adapter Ethernet:

   Physical Address. . . . . . . . . : 00-0C-29-AB-CD-EF
   DHCP Enabled. . . . . . . . . . . : No
   IPv4 Address. . . . . . . . . . . : 192.168.1.50(Preferred)
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.1.1
   DNS Servers . . . . . . . . . . . : 8.8.8.8

Ethernet adapter Ethernet 2:

   Media State . . . . . . . . . . . : Media disconnected
   Physical Address. . . . . . . . . : 00-0C-29-AB-CD-F0"""
