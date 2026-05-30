# Bell System

A web-based bell scheduling and control application for IP multicast audio environments.

This project was built to drive networked audio devices (such as Valcom VIP-series horns and speakers) using multicast UDP audio streams. It includes scheduling, a web interface for manual triggers, audio upload with preview, and a calendar system for enabling/disabling bells on specific dates.

> **Note:** This is a **reference / example implementation**, not a general-purpose or commercial product.

## What This Project Is

- A practical example of a FastAPI + Jinja2 application that generates real-time multicast audio streams using FFmpeg
- A working demonstration of G.711 μ-law encoding and simple audio simulation ("Play as Transmitted")
- A template for organizations that need scheduled + on-demand multicast audio with a web interface
- Useful for learning how to build lightweight IP paging / bell control systems

## What This Project Is NOT

- A plug-and-play solution for arbitrary environments
- Officially supported software from any hardware vendor
- Suitable for use without understanding multicast networking and privileged container requirements
- A complete replacement for commercial bell/paging systems without additional work

## Features

- Daily and calendar-based bell scheduling across multiple zones
- "Send Bell Now" with support for multiple encoding profiles
- Audio file upload + browser preview with horn simulation EQ
- Responsive web interface (desktop + mobile)
- SQLite database with automatic schema migrations
- Docker-first deployment

## Requirements & Assumptions

This application makes several important assumptions:

- **Docker + Host Networking**: Designed to run with `network_mode: host` and `privileged: true` so it can send multicast traffic directly.
- **Multicast Routing**: The host must be able to route multicast traffic to your audio devices.
- **FFmpeg**: Required for real-time transcoding and audio simulation.
- **Time Zone**: The container should run in the correct local time zone for scheduling to work reliably.
- **Audio Devices**: Primarily tested with devices expecting G.711 μ-law at 8 kHz (common on many legacy IP paging systems).

See [docs/deployment.md](docs/deployment.md) for more details.

## Quick Start

### Using Docker (Recommended)

```bash
docker compose up --build
```

The interface will be available at http://localhost

### Without Docker

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 80
```

## Project Structure

```
bell-system/
├── app/
│   ├── main.py
│   ├── static/
│   └── templates/           # Jinja2 templates + partials
├── audio/                   # Uploaded sound files
├── data/                    # SQLite database (ignored in git)
├── docker-compose.yaml
├── Dockerfile
├── Makefile
└── requirements.txt
```

## Documentation

- [Deployment & Networking Notes](docs/deployment.md)
- [Multicast & Audio Device Considerations](docs/multicast.md)
- [Security Policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

## License

All rights reserved. See the [LICENSE](LICENSE) file.

This software is provided as a reference implementation. No rights are granted for use, copying, modification, or distribution without explicit permission.