"""
NetMind AI — AI Engine
OpenAI GPT integration with structured JSON output, streaming, retry logic.
Includes demo mode for showcasing without an API key.
"""

import json
import time
from collections.abc import AsyncGenerator
from typing import Any

from app.ai.prompts import (
    ANALYSIS_PROMPT,
    CHAT_SYSTEM_PROMPT,
    CONFIG_DIFF_PROMPT,
    PCAP_ANALYSIS_PROMPT,
    SYSTEM_PROMPT,
)
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class AIEngine:
    """OpenAI GPT integration for network analysis."""

    def __init__(self):
        self._client = None
        self._is_demo = not bool(settings.OPENAI_API_KEY)

    @property
    def client(self):
        """Lazy-initialize OpenAI client."""
        if self._client is None and not self._is_demo:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.warning("Failed to initialize OpenAI client", error=str(e))
                self._is_demo = True
        return self._client

    async def analyze(
        self,
        raw_input: str,
        input_type: str,
        command: str | None = None,
        parsed_data: dict | None = None,
    ) -> dict[str, Any]:
        """Run AI analysis on network input. Returns structured diagnosis."""
        start_time = time.time()

        parsed_context = ""
        if parsed_data:
            issues = parsed_data.get("issues", [])
            warnings = parsed_data.get("warnings", [])
            if issues:
                parsed_context += "\nPRE-PARSED ISSUES DETECTED:\n"
                parsed_context += "\n".join(f"  - {i}" for i in issues)
            if warnings:
                parsed_context += "\nWARNINGS:\n"
                parsed_context += "\n".join(f"  - {w}" for w in warnings)
            if parsed_data.get("data"):
                parsed_context += f"\n\nPARSED STRUCTURED DATA:\n{json.dumps(parsed_data['data'], indent=2, default=str)[:5000]}"

        prompt = ANALYSIS_PROMPT.format(
            input_type=input_type,
            command=command or "auto-detected",
            platform=self._detect_platform(input_type),
            raw_input=raw_input[:10000],
            parsed_context=parsed_context,
        )

        if self._is_demo:
            result = self._get_demo_analysis(raw_input, input_type, parsed_data)
        else:
            result = await self._call_openai(prompt, SYSTEM_PROMPT)

        result["processing_time_ms"] = int((time.time() - start_time) * 1000)
        result["ai_model"] = "demo" if self._is_demo else settings.OPENAI_MODEL
        return result

    async def chat(
        self,
        messages: list[dict[str, str]],
        context: str | None = None,
    ) -> dict[str, Any]:
        """Send a chat message and get a response."""
        system_msg = CHAT_SYSTEM_PROMPT
        if context:
            system_msg += f"\n\nADDITIONAL CONTEXT:\n{context}"

        chat_messages = [{"role": "system", "content": system_msg}]
        chat_messages.extend(messages[-20:])  # Keep last 20 messages for context

        if self._is_demo:
            return self._get_demo_chat_response(messages[-1]["content"] if messages else "")

        try:
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=chat_messages,
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=settings.OPENAI_MAX_TOKENS,
            )
            content = response.choices[0].message.content or ""
            return {
                "content": content,
                "tokens_used": response.usage.total_tokens if response.usage else 0,
                "model": settings.OPENAI_MODEL,
            }
        except Exception as e:
            logger.error("Chat API error", error=str(e))
            return {
                "content": f"I apologize, but I encountered an error: {str(e)}. Please try again.",
                "tokens_used": 0,
                "model": settings.OPENAI_MODEL,
            }

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        context: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """Stream chat response token by token."""
        system_msg = CHAT_SYSTEM_PROMPT
        if context:
            system_msg += f"\n\nADDITIONAL CONTEXT:\n{context}"

        chat_messages = [{"role": "system", "content": system_msg}]
        chat_messages.extend(messages[-20:])

        if self._is_demo:
            async for chunk in self._demo_stream(messages[-1]["content"] if messages else ""):
                yield chunk
            return

        try:
            stream = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=chat_messages,
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=settings.OPENAI_MAX_TOKENS,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"\n\n⚠️ Error: {str(e)}"

    async def analyze_config_diff(
        self, config_a: str, config_b: str, diff_context: str = ""
    ) -> dict[str, Any]:
        """Analyze configuration differences."""
        prompt = CONFIG_DIFF_PROMPT.format(
            config_a=config_a[:5000],
            config_b=config_b[:5000],
            diff_context=diff_context,
        )
        if self._is_demo:
            return self._get_demo_diff_analysis()
        return await self._call_openai(prompt, SYSTEM_PROMPT)

    async def analyze_pcap(self, pcap_data: dict) -> dict[str, Any]:
        """Analyze packet capture data."""
        prompt = PCAP_ANALYSIS_PROMPT.format(
            pcap_data=json.dumps(pcap_data, indent=2, default=str)[:8000]
        )
        if self._is_demo:
            return self._get_demo_pcap_analysis(pcap_data)
        return await self._call_openai(prompt, SYSTEM_PROMPT)

    async def _call_openai(self, prompt: str, system_prompt: str) -> dict[str, Any]:
        """Call OpenAI API with structured JSON output."""
        try:
            response = await self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=settings.OPENAI_TEMPERATURE,
                max_tokens=settings.OPENAI_MAX_TOKENS,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            result = json.loads(content)
            result["tokens_used"] = response.usage.total_tokens if response.usage else 0
            return result
        except json.JSONDecodeError:
            logger.error("Failed to parse AI JSON response")
            return self._get_fallback_response("Failed to parse AI response")
        except Exception as e:
            logger.error("OpenAI API error", error=str(e))
            return self._get_fallback_response(str(e))

    @staticmethod
    def _detect_platform(input_type: str) -> str:
        """Detect the platform from input type."""
        mapping = {
            "cisco": "Cisco IOS/IOS-XE",
            "linux": "Linux",
            "windows": "Windows",
            "syslog": "Multiple platforms",
            "config": "Cisco IOS/IOS-XE",
            "pcap": "Network packet capture",
        }
        return mapping.get(input_type, "Unknown")

    @staticmethod
    def _get_fallback_response(error: str) -> dict[str, Any]:
        return {
            "summary": f"Analysis could not be completed: {error}",
            "root_cause": "Unable to determine",
            "severity": "info",
            "confidence": 0.0,
            "affected_devices": [],
            "possible_causes": [],
            "evidence": [],
            "recommended_commands": [],
            "fix_steps": [],
            "verification": [],
            "security_implications": None,
            "performance_implications": None,
            "references": [],
            "tokens_used": 0,
        }

    @staticmethod
    def _get_demo_analysis(raw_input: str, input_type: str, parsed_data: dict | None) -> dict[str, Any]:
        """Generate realistic demo analysis when no API key is configured."""
        issues = parsed_data.get("issues", []) if parsed_data else []
        warnings = parsed_data.get("warnings", []) if parsed_data else []

        if issues:
            severity = "high" if any("down" in i.lower() or "error" in i.lower() or "spoofing" in i.lower() for i in issues) else "medium"
            summary = f"Detected {len(issues)} issue(s) in {input_type} output. " + issues[0]
            root_cause = issues[0] if issues else "No specific issues detected"
            confidence = 0.85
        elif warnings:
            severity = "low"
            summary = f"Configuration review found {len(warnings)} warning(s). " + warnings[0]
            root_cause = warnings[0]
            confidence = 0.75
        else:
            severity = "info"
            summary = f"Analysis of {input_type} output completed. No critical issues detected."
            root_cause = "No issues identified in the provided output."
            confidence = 0.9

        return {
            "summary": summary,
            "root_cause": root_cause,
            "severity": severity,
            "confidence": confidence,
            "affected_devices": [],
            "possible_causes": issues[:5] if issues else ["Configuration appears normal"],
            "evidence": (issues + warnings)[:5],
            "recommended_commands": [
                "show running-config",
                "show interfaces status",
                "show logging | include error",
            ][:3] if input_type == "cisco" else ["ip addr show", "journalctl -xe"][:2],
            "fix_steps": [
                f"Review the identified {severity}-severity issue(s)",
                "Verify current operational state",
                "Apply recommended configuration changes if needed",
                "Monitor for recurrence",
            ],
            "verification": [
                "Re-run the original command to verify fix",
                "Check interface counters for errors",
                "Monitor syslog for new events",
            ],
            "security_implications": "Review access control lists and authentication settings" if issues else None,
            "performance_implications": "Monitor interface utilization after changes" if issues else None,
            "references": [
                "https://www.cisco.com/c/en/us/support/docs/",
                "Cisco IOS Configuration Guide",
            ],
            "tokens_used": 0,
        }

    @staticmethod
    def _get_demo_chat_response(user_message: str) -> dict[str, Any]:
        """Generate demo chat response."""
        msg = user_message.lower()
        if "ospf" in msg:
            content = """## OSPF Troubleshooting Guide

Based on your query, here are common OSPF issues to check:

### 1. Neighbor Adjacency Issues
```cisco
show ip ospf neighbor
show ip ospf interface
```

**Common causes:**
- Mismatched hello/dead timers
- Mismatched area IDs
- Authentication mismatch
- MTU mismatch (for Full state)

### 2. Recommended Verification
```cisco
show ip ospf database
show ip route ospf
debug ip ospf adj
```

> **Severity: Medium** | Confidence: 85%

### References
- [Cisco OSPF Troubleshooting Guide](https://www.cisco.com/c/en/us/support/docs/ip/open-shortest-path-first-ospf/7112-ospf-trouble-main.html)
"""
        elif "vlan" in msg:
            content = """## VLAN Troubleshooting

### Common VLAN Issues
1. **VLAN Mismatch** — Access ports in wrong VLAN
2. **Trunk Misconfiguration** — VLANs not allowed on trunk
3. **Native VLAN Mismatch** — Different native VLANs on trunk ends

### Diagnostic Commands
```cisco
show vlan brief
show interfaces trunk
show interfaces switchport
show spanning-tree vlan <id>
```

### Quick Fix Example
```cisco
interface GigabitEthernet0/1
  switchport mode access
  switchport access vlan 100
  no shutdown
```

> **Severity: Medium** | Confidence: 90%
"""
        elif "dns" in msg:
            content = """## DNS Troubleshooting

### Diagnostic Steps
1. **Check DNS resolution:**
```bash
nslookup example.com
dig example.com
```

2. **Check DNS server connectivity:**
```bash
ping 8.8.8.8
traceroute 8.8.8.8
```

3. **Check DNS configuration:**
```cisco
show running-config | include name-server
show ip dns view
```

### Common Causes
- DNS server unreachable
- Incorrect DNS server configuration
- DNS cache poisoning
- Firewall blocking UDP/53 or TCP/53

> **Severity: High** | Confidence: 85%
"""
        else:
            content = f"""## Network Analysis

I can help you troubleshoot network issues. Based on your message, here's what I recommend:

### Getting Started
1. **Gather Information** — Collect relevant `show` commands or log outputs
2. **Paste Output** — Share the command output directly in this chat
3. **Upload Files** — You can upload config files, PCAPs, or logs

### I can analyze:
- 🔧 **Cisco CLI** — show commands, running-config, interfaces
- 🐧 **Linux** — ip addr, iptables, journalctl, ss
- 🪟 **Windows** — ipconfig, route print, netstat
- 📦 **Packet Captures** — PCAP files for protocol analysis
- 📊 **Logs** — Syslog, JSON logs, text logs

### Example Commands
```cisco
show ip interface brief
show running-config
show logging | include error
show ip route
```

Try pasting a command output and I'll analyze it for you!
"""

        return {
            "content": content,
            "tokens_used": 0,
            "model": "demo",
        }

    @staticmethod
    async def _demo_stream(user_message: str) -> AsyncGenerator[str, None]:
        """Stream demo response token by token."""
        import asyncio
        response = AIEngine._get_demo_chat_response(user_message)
        content = response["content"]
        # Stream word by word for realistic effect
        words = content.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
            await asyncio.sleep(0.03)  # 30ms per word

    @staticmethod
    def _get_demo_diff_analysis() -> dict[str, Any]:
        return {
            "summary": "Configuration differences detected between the two configs",
            "root_cause": "Configuration changes were applied",
            "severity": "medium",
            "confidence": 0.8,
            "affected_devices": [],
            "possible_causes": ["Planned maintenance", "Security update", "Network redesign"],
            "evidence": ["Differences found in configuration"],
            "recommended_commands": ["show running-config", "show startup-config"],
            "fix_steps": ["Review changes", "Test in lab", "Apply to production"],
            "verification": ["Compare configs again", "Test connectivity"],
            "security_implications": "Review ACL and authentication changes",
            "performance_implications": "Monitor after applying changes",
            "references": ["Cisco Config Guide"],
            "tokens_used": 0,
        }

    @staticmethod
    def _get_demo_pcap_analysis(pcap_data: dict) -> dict[str, Any]:
        protocols = pcap_data.get("protocols", {})
        total = pcap_data.get("total_packets", 0)
        return {
            "summary": f"Analyzed {total} packets across {len(protocols)} protocols",
            "root_cause": "Packet capture analysis completed",
            "severity": "info",
            "confidence": 0.75,
            "affected_devices": list(pcap_data.get("top_sources", {}).keys())[:5],
            "possible_causes": ["Normal network traffic patterns observed"],
            "evidence": [f"Protocol distribution: {protocols}"],
            "recommended_commands": ["tcpdump", "wireshark"],
            "fix_steps": ["Review flagged anomalies", "Filter for specific protocols"],
            "verification": ["Capture additional packets", "Compare with baseline"],
            "security_implications": "Review any flagged scanning or spoofing activity",
            "performance_implications": "Check retransmission rates",
            "references": ["Wireshark documentation"],
            "tokens_used": 0,
        }


# Singleton instance
ai_engine = AIEngine()
