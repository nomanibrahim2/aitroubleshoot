"""
NetMind AI — Configuration Diff Engine
Side-by-side config comparison with semantic categorization.
"""

import re
from difflib import unified_diff, SequenceMatcher
from typing import Any


class ConfigDiffParser:
    """Compare two network configurations and categorize changes."""

    CATEGORIES = {
        "security": [
            r"access-list", r"acl", r"permit", r"deny", r"crypto", r"enable\s+secret",
            r"enable\s+password", r"username", r"aaa\s+", r"radius", r"tacacs",
            r"ssh", r"telnet", r"snmp", r"logging", r"banner",
        ],
        "routing": [
            r"router\s+(ospf|eigrp|bgp|rip)", r"ip\s+route", r"network\s+\d",
            r"redistribute", r"default-gateway", r"ip\s+default-gateway",
            r"route-map", r"prefix-list", r"as-path",
        ],
        "vlan": [
            r"vlan\s+\d", r"switchport", r"trunk", r"allowed\s+vlan",
            r"native\s+vlan", r"spanning-tree",
        ],
        "nat": [
            r"ip\s+nat", r"nat\s+", r"overload", r"pool\s+",
        ],
        "interface": [
            r"interface\s+", r"ip\s+address", r"shutdown", r"no\s+shutdown",
            r"speed", r"duplex", r"description", r"bandwidth",
            r"channel-group", r"port-channel",
        ],
        "qos": [
            r"class-map", r"policy-map", r"service-policy",
            r"priority", r"bandwidth\s+\d",
        ],
        "services": [
            r"ntp", r"dns", r"dhcp", r"http", r"ip\s+domain",
            r"service\s+", r"clock\s+",
        ],
    }

    @classmethod
    def compare(cls, config_a: str, config_b: str, config_type: str = "cisco") -> dict[str, Any]:
        """Compare two configurations and return categorized differences."""
        lines_a = config_a.strip().splitlines()
        lines_b = config_b.strip().splitlines()

        # Generate unified diff
        diff_lines = list(unified_diff(lines_a, lines_b, lineterm="", n=3))

        # Parse additions and removals
        additions: list[str] = []
        removals: list[str] = []
        for line in diff_lines:
            if line.startswith("+") and not line.startswith("+++"):
                additions.append(line[1:].strip())
            elif line.startswith("-") and not line.startswith("---"):
                removals.append(line[1:].strip())

        # Categorize changes
        categorized: dict[str, list[dict]] = {cat: [] for cat in cls.CATEGORIES}
        all_changes: list[dict] = []

        for line in additions:
            change = {"type": "added", "line": line, "categories": cls._categorize_line(line)}
            all_changes.append(change)
            for cat in change["categories"]:
                categorized[cat].append(change)

        for line in removals:
            change = {"type": "removed", "line": line, "categories": cls._categorize_line(line)}
            all_changes.append(change)
            for cat in change["categories"]:
                categorized[cat].append(change)

        # Similarity score
        similarity = SequenceMatcher(None, lines_a, lines_b).ratio()

        # Determine severity
        severity = cls._assess_severity(categorized)

        # Generate recommendations
        recommendations = cls._generate_recommendations(categorized)

        return {
            "differences": all_changes,
            "summary": cls._generate_summary(additions, removals, categorized),
            "security_changes": [c["line"] for c in categorized["security"]],
            "routing_changes": [c["line"] for c in categorized["routing"]],
            "acl_changes": [
                c["line"] for c in categorized["security"]
                if re.search(r"access-list|acl|permit|deny", c["line"], re.IGNORECASE)
            ],
            "vlan_changes": [c["line"] for c in categorized["vlan"]],
            "nat_changes": [c["line"] for c in categorized["nat"]],
            "interface_changes": [c["line"] for c in categorized["interface"]],
            "total_additions": len(additions),
            "total_removals": len(removals),
            "similarity_score": round(similarity, 4),
            "severity": severity,
            "recommendations": recommendations,
            "diff_text": "\n".join(diff_lines),
        }

    @classmethod
    def _categorize_line(cls, line: str) -> list[str]:
        """Categorize a config line into one or more categories."""
        categories: list[str] = []
        for category, patterns in cls.CATEGORIES.items():
            for pattern in patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    categories.append(category)
                    break
        return categories or ["other"]

    @staticmethod
    def _assess_severity(categorized: dict[str, list]) -> str:
        """Assess the overall severity of changes."""
        if len(categorized.get("security", [])) > 5:
            return "critical"
        if categorized.get("security", []) or categorized.get("routing", []):
            return "high"
        if categorized.get("vlan", []) or categorized.get("nat", []):
            return "medium"
        return "low"

    @staticmethod
    def _generate_summary(additions: list, removals: list, categorized: dict) -> str:
        """Generate a human-readable summary."""
        parts = [f"{len(additions)} lines added, {len(removals)} lines removed."]
        for cat, changes in categorized.items():
            if changes:
                added = sum(1 for c in changes if c["type"] == "added")
                removed = sum(1 for c in changes if c["type"] == "removed")
                parts.append(f"{cat.title()}: {added} added, {removed} removed")
        return " | ".join(parts)

    @staticmethod
    def _generate_recommendations(categorized: dict) -> list[str]:
        """Generate recommendations based on detected changes."""
        recs: list[str] = []
        if categorized.get("security"):
            recs.append("Review all security-related changes before applying to production")
            recs.append("Verify ACL changes do not inadvertently block legitimate traffic")
        if categorized.get("routing"):
            recs.append("Test routing changes in a lab environment first")
            recs.append("Verify routing convergence after applying changes")
        if categorized.get("vlan"):
            recs.append("Ensure VLAN changes are consistent across all switches")
        if categorized.get("nat"):
            recs.append("Verify NAT translations after applying changes")
        return recs
