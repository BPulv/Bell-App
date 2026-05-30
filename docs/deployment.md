# Deployment Notes

This document covers important considerations when deploying the Bell System application in a real environment.

## Recommended Deployment Method

The application is designed to be run with Docker using host networking:

```yaml
# From docker-compose.yaml
network_mode: host
privileged: true
```

### Why host networking + privileged?

- Multicast UDP traffic needs to be sent directly from the host interface.
- Many IP audio devices (including Valcom VIP series) expect traffic on specific multicast groups.
- Running without host networking significantly complicates multicast routing.

**Warning:** `privileged: true` gives the container a high level of access to the host. Only run this on systems you fully control.

## Time Zone Configuration

Scheduled bells depend on accurate local time.

The recommended approach is to mount the host time zone files:

```yaml
volumes:
  - /etc/localtime:/etc/localtime:ro
  - /etc/timezone:/etc/timezone:ro
environment:
  - TZ=America/New_York   # Change to your local timezone
```

## Audio Encoding

Many legacy IP paging systems expect **G.711 μ-law at 8 kHz**.

This application defaults to a high-quality profile in some places but ships with a "legacy" profile that produces G.711 μ-law.

When adding new sounds:
- Test with "Play as Transmitted" first
- Consider creating both high-quality and legacy versions of important audio files

## Database

The SQLite database is stored at `/data/bells.db` inside the container.

In the default `docker-compose.yaml`, this is persisted via a bind mount:

```yaml
volumes:
  - ./data:/data
```

**Important:** The database is excluded from version control (see `.gitignore`).

## Firewall / Network Requirements

- The container must be able to send UDP multicast traffic.
- Multicast addresses in the `224.0.0.0/4` range must be routable from the host to your audio devices.
- Some managed switches require IGMP snooping configuration or multicast routing setup.

## Backup Strategy

A simple backup script is provided in the original development environment (`backup-bell-system.sh`). It uses `rclone` to copy the entire project directory (including the database and uploaded audio) to remote storage on a schedule.

At minimum, regularly back up:
- `data/bells.db`
- The `audio/` directory
- `docker-compose.yaml` and any custom configuration

## Production Hardening Suggestions

- Do not expose the web interface directly to the internet without authentication and TLS.
- Consider putting the application behind a reverse proxy (Nginx, Caddy, etc.) with basic auth or SSO.
- Regularly update the base Docker image and FFmpeg.
- Review the list of installed Python packages periodically.