# Bell System

A web-based bell scheduling and control system for IP audio multicast environments (designed for Valcom VIP horns and similar devices).

## Features

- Daily bell schedule management with multi-zone support
- Real-time "Send Bell Now" with multiple encoding profiles
- School year / calendar for enabling/disabling days
- Audio upload and management (with "Play as Transmitted" preview that simulates the sound after horn decoding)
- Configurable for G.711 μ-law and other encoding profiles

## Tech Stack

- Backend: FastAPI (Python)
- Templates: Jinja2
- Frontend: Tailwind CSS (via CDN) + vanilla JavaScript
- Audio: FFmpeg (live transcoding + simulation)
- Database: SQLite

## Running the App

### With Docker (recommended)

```bash
docker compose up --build
```

The app will be available at http://localhost

### Without Docker

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Make sure FFmpeg is installed on the system.

3. Run the app:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 80
   ```

## Project Structure

```
bell-system/
├── app/
│   ├── main.py                 # FastAPI application
│   ├── static/
│   │   ├── css/styles.css      # Custom styles
│   │   └── js/                 # Frontend JavaScript
│   │       ├── calendar.js
│   │       ├── audio.js
│   │       └── mobile-detection.js
│   └── templates/              # Jinja2 templates
│       ├── base.html
│       ├── index.html
│       ├── partials/           # Reusable components
│       └── *.html              # Individual pages
├── audio/                      # Uploaded bell sounds
├── data/
│   └── bells.db                # SQLite database
├── docker-compose.yaml
├── Dockerfile
├── Makefile
└── requirements.txt
```

## Key Concepts

- **Zones**: Individual multicast addresses that map to physical speakers/horns.
- **Encoding Profiles**: The system supports multiple ffmpeg profiles (G.711 μ-law recommended for many legacy IP audio devices).
- **Calendar**: Enable or disable scheduled bells for specific dates (useful for school calendars, holidays, etc.).

## Development Notes

- Designed to run with host networking + privileged mode when driving real multicast hardware.
- The "Play as Transmitted" feature applies a simple EQ simulation to approximate how the audio will sound after being decoded by a paging horn.
- Default zones are placeholders — replace with your actual multicast addresses in the database or code.

## License

See LICENSE file. All rights reserved. This is a reference / example implementation. No rights are granted for use of the software without explicit permission.