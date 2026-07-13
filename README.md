# NetMind AI — AI-Powered Network Troubleshooting Assistant

NetMind AI is an AI-powered network troubleshooting platform capable of analyzing network configurations, command outputs, logs, packet captures, and topology diagrams to diagnose networking issues.

The system acts like a junior network engineer with instant access to an expert CCNP/CCIE engineer.

---

## 🏗️ Architecture

NetMind AI follows **Clean Architecture** patterns, separating routing, business logic, parsers, and data storage.

```mermaid
graph TD
    User([User Client]) -->|Next.js App Router| Proxy[Nginx Proxy]
    Proxy -->|API Requests| API[FastAPI Gateway]
    Proxy -->|WebSocket| WS[Streaming Engine]
    
    API -->|DI| Services[Domain Services]
    WS -->|DI| Services
    
    Services -->|Parsed Output| Parsers[Regex/Scapy Parsers]
    Services -->|Embeddings Search| Embeddings[FAISS Embedding Engine]
    Services -->|Audits/Diagnosis| LLM[OpenAI GPT API]
    Services -->|CRUD Operations| Repos[Database Repositories]
    
    Repos -->|Async Sessions| PostgreSQL[(PostgreSQL DB)]
    Services -->|Celery Workers| Redis[(Redis Broker)]
```

---

## 📂 Project Structure

```
netmind-ai/
├── backend/                    # FastAPI Backend API & services
│   ├── app/
│   │   ├── api/                # API routes & endpoint dependencies
│   │   ├── core/               # App configuration & structured logging
│   │   ├── models/             # SQLAlchemy Database ORM Models
│   │   ├── schemas/            # Pydantic Schemas
│   │   ├── services/           # Application Business Logic
│   │   ├── ai/                 # OpenAI Integration & FAISS Embeddings
│   │   ├── parsers/            # Regex-based Command & Log Parsers
│   │   ├── repositories/       # Generic CRUD Repository Interfaces
│   │   └── workers/            # Celery Background Task Consumers
│   └── tests/                  # Pytest Unit & Parser Tests
├── frontend/                   # Next.js Frontend Dashboard & Web Console
│   ├── src/
│   │   ├── app/                # App Router Layouts & Pages
│   │   ├── components/         # Page layout & sidebar panels
│   │   ├── lib/                # Fetch API custom wrappers
│   │   └── stores/             # Zustand State Stores
└── infrastructure/             # Reverse Proxies & Logging telemetry
    ├── nginx/                  # Nginx proxy configuration rules
    └── prometheus/             # Metrics scraper configuration
```

---

## ✨ Features

1. **User Authentication**: Secure credentials login, registration, and Google OAuth setup, coupled with API credentials generation for programmatic CI/CD pipelines.
2. **ChatGPT-style Assistant**: Fast AI streaming responses using WebSocket connections, with full copy buttons, markdown text styles, and citation tags.
3. **Cisco Ingestion Analyzer**: Deep parsing capabilities for Cisco CLI outputs (`show ip interface brief`, `show ip route`, `show vlan brief`, etc.) checking state parameters, error flags, and native VLAN configurations.
4. **Linux & Windows Telemetry**: Decoders for `ip addr`, `netstat`, `iptables`, `ipconfig`, `route print`, and `nslookup` logs.
5. **Config Comparators**: Side-by-side configuration state diff comparisons highlighting security breaches, routing changes, and firewall modifications.
6. **Topology Map Visualization**: Live interactive node graphs rendered through React Flow mapping devices (routers, switches, servers, clients) and trunk connections.
7. **MCP Server Integration**: Built-in Model Context Protocol (MCP) server enabling seamless integration of network troubleshooting capabilities with other AI assistants and clients.

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js v20+ (for manual execution)
- Python 3.12+ (for local test runner)

### Running with Docker Compose
To build and launch the entire multi-service workspace instantly:

1. Clone or navigate to the repository directory.
2. Define a secure key template in `.env` (optional):
   ```bash
   cp .env.example .env
   ```
3. Boot the environment stack:
   ```bash
   make up
   ```
4. Access the respective portals:
   - **Frontend UI Dashboard**: [http://localhost:3000](http://localhost:3000)
   - **Interactive API Documentation**: [http://localhost:8000/api/docs](http://localhost:8000/api/docs)
   - **Prometheus Analytics Monitor**: [http://localhost:9090](http://localhost:9090)

---

## 🧪 Testing

### Running Backend Unit Tests
Execute the pytest suite validation checks:
```bash
make test-backend
```

### Linting Frontend Modules
```bash
make test-frontend
```

---

## 📜 License
This project is licensed under the MIT License — see [LICENSE](file:///c:/Users/noman/Desktop/ai%20troubleshoot/LICENSE) details.
