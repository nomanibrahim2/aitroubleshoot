"""
NetMind AI — Syslog & Log Parser
Parse syslog, JSON logs, and text log files.
"""

import json
import re
from typing import Any


class SyslogParser:
    """Parse syslog and log file outputs."""

    SYSLOG_PATTERN = re.compile(
        r"^<?(\d+)?>?"
        r"(\w{3}\s+\d+\s+[\d:]+)?\s*"
        r"(\S+)?\s+"
        r"(\S+?)(?:\[(\d+)\])?:\s+"
        r"(.+)$",
        re.MULTILINE,
    )

    CISCO_LOG_PATTERN = re.compile(
        r"^\*?(\w+\s+\d+\s+[\d:]+(?:\.\d+)?):?\s+%(\S+)-(\d)-(\S+):\s+(.*)$",
        re.MULTILINE,
    )

    SEVERITY_MAP = {
        0: "emergency",
        1: "alert",
        2: "critical",
        3: "error",
        4: "warning",
        5: "notice",
        6: "informational",
        7: "debug",
    }

    @classmethod
    def parse(cls, raw_input: str, log_type: str | None = None) -> dict[str, Any]:
        """Parse log input. Auto-detects format if log_type is None."""
        if log_type is None:
            log_type = cls._detect_log_type(raw_input)

        result: dict[str, Any] = {
            "log_type": log_type,
            "parser": "syslog",
            "data": {},
            "issues": [],
            "warnings": [],
        }

        parser_map = {
            "syslog": cls._parse_syslog,
            "cisco_log": cls._parse_cisco_log,
            "json_log": cls._parse_json_log,
            "text_log": cls._parse_text_log,
        }

        parser_fn = parser_map.get(log_type, cls._parse_text_log)
        parsed = parser_fn(raw_input)
        result.update(parsed)
        return result

    @classmethod
    def _detect_log_type(cls, raw: str) -> str:
        """Auto-detect log format."""
        # Check for JSON lines
        first_line = raw.strip().split("\n")[0]
        try:
            json.loads(first_line)
            return "json_log"
        except (json.JSONDecodeError, ValueError):
            pass

        if cls.CISCO_LOG_PATTERN.search(raw):
            return "cisco_log"
        if cls.SYSLOG_PATTERN.search(raw):
            return "syslog"
        return "text_log"

    @classmethod
    def _parse_syslog(cls, raw: str) -> dict[str, Any]:
        """Parse standard syslog format."""
        entries: list[dict] = []
        issues: list[str] = []
        severity_counts: dict[str, int] = {}

        for match in cls.SYSLOG_PATTERN.finditer(raw):
            priority = int(match.group(1)) if match.group(1) else 6
            severity_num = priority % 8
            facility_num = priority // 8
            severity = cls.SEVERITY_MAP.get(severity_num, "unknown")

            entry = {
                "timestamp": match.group(2),
                "hostname": match.group(3),
                "process": match.group(4),
                "pid": int(match.group(5)) if match.group(5) else None,
                "message": match.group(6),
                "severity": severity,
                "severity_num": severity_num,
                "facility_num": facility_num,
            }
            entries.append(entry)
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        if severity_counts.get("emergency", 0) > 0:
            issues.append(f"EMERGENCY log entries: {severity_counts['emergency']}")
        if severity_counts.get("critical", 0) > 0:
            issues.append(f"CRITICAL log entries: {severity_counts['critical']}")
        if severity_counts.get("error", 0) > 0:
            issues.append(f"Error entries: {severity_counts['error']}")

        return {
            "data": {
                "entries": entries[-200:],
                "total_entries": len(entries),
                "severity_counts": severity_counts,
            },
            "issues": issues,
        }

    @classmethod
    def _parse_cisco_log(cls, raw: str) -> dict[str, Any]:
        """Parse Cisco syslog format."""
        entries: list[dict] = []
        issues: list[str] = []
        facility_counts: dict[str, int] = {}

        for match in cls.CISCO_LOG_PATTERN.finditer(raw):
            sev = int(match.group(3))
            entry = {
                "timestamp": match.group(1),
                "facility": match.group(2),
                "severity": sev,
                "severity_name": cls.SEVERITY_MAP.get(sev, "unknown"),
                "mnemonic": match.group(4),
                "message": match.group(5),
            }
            entries.append(entry)
            facility_counts[entry["facility"]] = facility_counts.get(entry["facility"], 0) + 1

        # Detect patterns
        link_events = [e for e in entries if "UPDOWN" in e.get("mnemonic", "")]
        if len(link_events) > 5:
            issues.append(f"Interface flapping detected: {len(link_events)} link state changes")

        auth_failures = [e for e in entries if "AUTH" in e.get("facility", "") and e["severity"] <= 4]
        if len(auth_failures) > 3:
            issues.append(f"Multiple authentication failures: {len(auth_failures)} events — possible brute force")

        critical_entries = [e for e in entries if e["severity"] <= 2]
        if critical_entries:
            issues.append(f"{len(critical_entries)} critical/emergency entries found")

        return {
            "data": {
                "entries": entries[-200:],
                "total_entries": len(entries),
                "facility_counts": facility_counts,
            },
            "issues": issues,
        }

    @staticmethod
    def _parse_json_log(raw: str) -> dict[str, Any]:
        """Parse JSON lines log format."""
        entries: list[dict] = []
        issues: list[str] = []
        parse_errors = 0

        for line in raw.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                entries.append(entry)
                level = str(entry.get("level", entry.get("severity", ""))).lower()
                if level in ["error", "critical", "fatal", "emergency"]:
                    msg = entry.get("message", entry.get("msg", ""))
                    issues.append(f"{level.upper()}: {str(msg)[:200]}")
            except json.JSONDecodeError:
                parse_errors += 1

        if parse_errors > 0:
            issues.append(f"{parse_errors} lines failed to parse as JSON")

        return {
            "data": {"entries": entries[-200:], "total_entries": len(entries), "parse_errors": parse_errors},
            "issues": issues,
        }

    @staticmethod
    def _parse_text_log(raw: str) -> dict[str, Any]:
        """Parse unstructured text logs — pattern matching for common issues."""
        issues: list[str] = []
        lines = raw.strip().split("\n")

        error_patterns = [
            (r"error|fail|fatal|panic|crash", "error"),
            (r"timeout|timed?\s*out", "timeout"),
            (r"refused|reject|denied|unauthorized", "access_denied"),
            (r"unreachable|no route|host down", "connectivity"),
            (r"out of memory|oom|memory exhausted", "resource"),
            (r"disk full|no space", "storage"),
            (r"certificate|ssl|tls.*error", "certificate"),
        ]

        pattern_counts: dict[str, int] = {}
        for line in lines:
            for pattern, category in error_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    pattern_counts[category] = pattern_counts.get(category, 0) + 1

        for category, count in pattern_counts.items():
            if count > 0:
                issues.append(f"Detected {count} '{category}' pattern(s) in logs")

        return {
            "data": {
                "total_lines": len(lines),
                "pattern_counts": pattern_counts,
            },
            "issues": issues,
        }
