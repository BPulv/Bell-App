from fastapi import FastAPI, Request, Form, UploadFile, File, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import sqlite3
import os
import subprocess
import threading
from datetime import datetime, timedelta
from collections import defaultdict

app = FastAPI(title="Bell System")

# Serve static files (for school logo, etc.)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Jinja2 templates
templates = Jinja2Templates(directory="templates")

DB_PATH = "/data/bells.db"
AUDIO_DIR = "/audio"
MULTICAST_PORT = 50001
DEFAULT_SOUND = "belltone3sec.wav"

# Track active streaming processes so we can stop them
active_streams: set = set()

# Encoding profiles for experimentation
ENCODING_PROFILES = {
    "legacy": {
        "name": "Legacy (8kHz μ-law) - Current",
        "sample_rate": 8000,
        "codec": "pcm_mulaw",
        "format": "mulaw",
        "extra_ffmpeg_args": []
    },
    "improved_16k": {
        "name": "Improved (16kHz μ-law)",
        "sample_rate": 16000,
        "codec": "pcm_mulaw",
        "format": "mulaw",
        "extra_ffmpeg_args": []
    },
    "high_pcm_16k": {
        "name": "High Quality (16kHz 16-bit PCM)",
        "sample_rate": 16000,
        "codec": "pcm_s16le",
        "format": "s16le",
        "extra_ffmpeg_args": ["-f", "wav"]
    },
    "high_pcm_24k": {
        "name": "High Quality (24kHz 16-bit PCM)",
        "sample_rate": 24000,
        "codec": "pcm_s16le",
        "format": "s16le",
        "extra_ffmpeg_args": ["-f", "wav"]
    }
}

# Serve audio files so we can preview them in the browser
app.mount("/audio", StaticFiles(directory=AUDIO_DIR), name="audio")

scheduler = BackgroundScheduler()
triggered_bells = set()   # Safety set to prevent double triggering

class ToggleRequest(BaseModel):
    date: str

def migrate_db():
    """One-time migration to clean up legacy schema from older versions."""
    conn = sqlite3.connect(DB_PATH)

    # --- Migrate schedules table (remove legacy name/days/enabled columns) ---
    cols = [r[1] for r in conn.execute("PRAGMA table_info(schedules)").fetchall()]
    needs_migration = 'name' in cols or 'days' in cols or 'enabled' in cols

    if needs_migration:
        print("🔄 Migrating schedules table to clean schema (dropping legacy columns: name, days, enabled)...")
        conn.execute('''
            CREATE TABLE IF NOT EXISTS schedules_new (
                id INTEGER PRIMARY KEY,
                time TEXT,
                zone TEXT,
                audio_file TEXT DEFAULT ''
            )
        ''')
        conn.execute('''
            INSERT INTO schedules_new (id, time, zone, audio_file)
            SELECT id, time, zone, COALESCE(audio_file, '') FROM schedules
        ''')
        conn.execute('DROP TABLE schedules')
        conn.execute('ALTER TABLE schedules_new RENAME TO schedules')
        conn.commit()
        print("✅ Schedules table migrated successfully.")

    # --- Drop unused logs table if present ---
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    if 'logs' in tables:
        print("🧹 Dropping unused logs table...")
        conn.execute('DROP TABLE logs')
        conn.commit()
        print("✅ logs table removed.")

    # --- Normalize legacy schedule times (HH:MM:SS → HH:MM) ---
    # This fixes the critical mismatch where scheduler used "%H:%M" but DB had full times from imports
    legacy_times = conn.execute(
        "SELECT COUNT(*) FROM schedules WHERE time GLOB '??:??:??'"
    ).fetchone()[0]
    if legacy_times > 0:
        print(f"🔄 Normalizing {legacy_times} legacy schedule times from HH:MM:SS to HH:MM...")
        conn.execute(
            "UPDATE schedules SET time = substr(time, 1, 5) WHERE time GLOB '??:??:??'"
        )
        conn.commit()
        print("✅ All schedule times normalized to HH:MM format.")

    conn.close()


def init_db():
    os.makedirs("/data", exist_ok=True)
    os.makedirs(AUDIO_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    
    # Clean modern schema (no legacy name/days/enabled columns)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY,
            time TEXT,
            zone TEXT,
            audio_file TEXT DEFAULT ''
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS zones (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            ip TEXT,
            description TEXT
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS date_exceptions (
            date TEXT PRIMARY KEY,
            enabled INTEGER DEFAULT 0
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    conn.commit()
    conn.close()

    # Run any necessary migrations for existing databases
    migrate_db()

    # Default zones
    conn = sqlite3.connect(DB_PATH)
    if conn.execute("SELECT COUNT(*) FROM zones").fetchone()[0] == 0:
        defaults = [
            ("Main Building", "224.0.1.100", "Primary indoor zone"),
            ("Outdoor / Tower", "224.0.1.101", "Exterior and tower speakers"),
            ("Gym / Hall", "224.0.1.102", "Large gathering space"),
            ("Secondary Wing", "224.0.1.103", "Additional coverage area")
        ]
        conn.executemany("INSERT INTO zones (name, ip, description) VALUES (?,?,?)", defaults)
        conn.commit()
    conn.close()

init_db()

def get_zones():
    conn = sqlite3.connect(DB_PATH)
    zones = conn.execute("SELECT name, ip, description FROM zones ORDER BY name").fetchall()
    conn.close()
    return zones

def get_zone_ip(zone_name):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT ip FROM zones WHERE name = ?", (zone_name,)).fetchone()
    conn.close()
    return row[0] if row else None

def get_schedules_grouped():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT time, zone, audio_file FROM schedules ORDER BY time, zone").fetchall()
    conn.close()

    grouped = defaultdict(lambda: {"zones": [], "audios": set()})
    for raw_time, zone, audio in rows:
        t = (raw_time or "")[:5]  # normalize legacy HH:MM:SS → HH:MM
        grouped[t]["zones"].append(zone)
        grouped[t]["audios"].add(audio or "Default")

    result = []
    for time in sorted(grouped.keys()):
        result.append({
            "time": time,
            "zones": ", ".join(sorted(grouped[time]["zones"])),
            "audio": ", ".join(sorted(grouped[time]["audios"])) if grouped[time]["audios"] else "Default"
        })
    return result

def get_enabled_dates():
    conn = sqlite3.connect(DB_PATH)
    dates = conn.execute("SELECT date FROM date_exceptions WHERE enabled = 1").fetchall()
    conn.close()
    return {d[0] for d in dates}

def is_date_enabled(date_str):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT enabled FROM date_exceptions WHERE date = ?", (date_str,)).fetchone()
    conn.close()
    return row[0] == 1 if row else False

def get_audio_files():
    if os.path.exists(AUDIO_DIR):
        return sorted([f for f in os.listdir(AUDIO_DIR) if f.lower().endswith(('.mp3', '.wav', '.ogg'))])
    return []

def get_default_sound():
    return get_setting("default_sound", DEFAULT_SOUND)

def get_setting(key, default=None):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row[0] if row else default

def set_setting(key, value):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

def get_next_bell_info():
    """Returns info about the next bell that will ring, respecting enabled dates."""
    now = datetime.now()
    today = now.date()
    current_time_str = now.strftime("%H:%M")

    # Get enabled dates
    enabled_dates = get_enabled_dates()

    # Get all schedules grouped by time (normalize to HH:MM for robustness against legacy data)
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT time, zone, audio_file FROM schedules ORDER BY time").fetchall()
    conn.close()

    if not rows:
        return None

    time_groups = defaultdict(lambda: {"zones": [], "audios": set()})
    for raw_time, zone, audio in rows:
        t = (raw_time or "")[:5]  # normalize HH:MM:SS → HH:MM
        time_groups[t]["zones"].append(zone)
        time_groups[t]["audios"].add(audio or "Default")

    sorted_times = sorted(time_groups.keys())

    # Look ahead far enough to cover the full school year calendar for "Next Scheduled Bell"
    for day_offset in range(0, 400):
        check_date = today + timedelta(days=day_offset)
        date_str = check_date.strftime("%Y-%m-%d")

        if date_str not in enabled_dates:
            continue

        for sched_time in sorted_times:
            if day_offset == 0 and sched_time <= current_time_str:
                continue  # already passed today

            group = time_groups[sched_time]
            return {
                "date": date_str,
                "time": sched_time,  # already normalized
                "zones": ", ".join(sorted(group["zones"])),
                "sound": ", ".join(sorted(group["audios"])),
                "is_today": day_offset == 0
            }

    return None

def send_multicast(zone_name: str, sound_file: str = None, profile: str = "high_pcm_16k"):
    ip = get_zone_ip(zone_name)
    if not ip:
        print(f"ERROR: No IP found for zone {zone_name}")
        return False

    if not sound_file:
        sound_file = get_default_sound()

    filepath = os.path.join(AUDIO_DIR, sound_file)
    if not os.path.exists(filepath):
        available = get_audio_files()
        if available:
            sound_file = available[0]
            filepath = os.path.join(AUDIO_DIR, sound_file)
            print(f"⚠️  '{sound_file}' not found, falling back to '{available[0]}'")
        else:
            print(f"Sound file not found: {filepath} (no audio files available)")
            return False

    prof = ENCODING_PROFILES.get(profile, ENCODING_PROFILES["legacy"])

    cmd = [
        "ffmpeg", "-re",
        "-i", filepath,
        "-ar", str(prof["sample_rate"]),
        "-ac", "1",
        "-acodec", prof["codec"],
        "-f", prof["format"],
        "-fflags", "+genpts",
        "-flush_packets", "1",
        "-pkt_size", "1400",
        "-nostdin",
        *prof.get("extra_ffmpeg_args", []),
        f"udp://{ip}:{MULTICAST_PORT}"
    ]

    try:
        print(f"▶️ Streaming '{sound_file}' [{prof['name']}] to {zone_name} ({ip}:{MULTICAST_PORT})")
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True
        )
        active_streams.add(process)

        # Clean up when process ends
        def _wait_and_cleanup(p):
            p.wait()
            if p in active_streams:
                active_streams.remove(p)
            if p.stderr:
                err = p.stderr.read()
                if err:
                    print(f"⚠️  ffmpeg ended for {sound_file}: {err.strip()[-400:]}")

        threading.Thread(target=_wait_and_cleanup, args=(process,), daemon=True).start()
        return True
    except Exception as e:
        print(f"Failed to start streaming: {e}")
        return False

def check_and_trigger_scheduled_bells():
    """Runs once per minute at :00 seconds"""
    now = datetime.now()
    current_time = now.strftime("%H:%M")
    today = now.strftime("%Y-%m-%d")

    if not is_date_enabled(today):
        return  # Today is disabled in calendar

    conn = sqlite3.connect(DB_PATH)
    bells = conn.execute("""
        SELECT time, zone, audio_file 
        FROM schedules 
        WHERE substr(time, 1, 5) = ?
    """, (current_time,)).fetchall()
    conn.close()

    for time, zone, audio_file in bells:
        trigger_key = f"{today}_{current_time}_{zone}"

        if trigger_key not in triggered_bells:
            triggered_bells.add(trigger_key)
            print(f"🔔 Scheduled bell triggered: {current_time} → {zone}")
            send_multicast(zone, audio_file if audio_file else None)
        else:
            print(f"⏭️  Skipped duplicate trigger for {trigger_key}")

def clear_triggered_bells():
    """Clear safety set daily at midnight"""
    triggered_bells.clear()
    print("🧹 Cleared triggered_bells set (midnight reset)")

# ==================== START SCHEDULER ====================
# Run every minute at :00 seconds
scheduler.add_job(check_and_trigger_scheduled_bells, CronTrigger(minute="*", second=0))

# Clear safety set every day at midnight
scheduler.add_job(clear_triggered_bells, CronTrigger(hour=0, minute=0))

scheduler.start()
print("✅ Scheduler started (checks every minute at :00)")

# Consistent header used across all pages for branding
HEADER_HTML = '''
<div class="header-bar text-[#f8f4eb] px-8 py-5 rounded-t-2xl flex items-center mb-8">
    <div class="flex-1">
        <h1 class="text-2xl font-bold tracking-tight leading-none">Bell System</h1>
    </div>
    <div class="text-right text-sm pr-1">
        <div class="font-semibold">Your Organization</div>
        <div class="text-[#c5a46e] text-xs">Location</div>
    </div>
</div>
'''

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    schedules = get_schedules_grouped()
    zones_list = get_zones()
    audio_files = get_audio_files()
    enabled_dates = get_enabled_dates()

    # Clean render using Jinja2 (no more giant f-string for the main dashboard)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "schedules": schedules,
        "zones_list": zones_list,
        "audio_files": audio_files,
        "enabled_dates": enabled_dates,
        "encoding_profiles": ENCODING_PROFILES,
    })

@app.post("/toggle-date")
async def toggle_date(data: ToggleRequest):
    date = data.date
    conn = sqlite3.connect(DB_PATH)
    current = conn.execute("SELECT enabled FROM date_exceptions WHERE date = ?", (date,)).fetchone()
    if current:
        new_state = 0 if current[0] == 1 else 1
        conn.execute("UPDATE date_exceptions SET enabled = ? WHERE date = ?", (new_state, date))
    else:
        conn.execute("INSERT INTO date_exceptions (date, enabled) VALUES (?, 1)", (date,))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.post("/send")
async def send_bell(zone: str = Form(...), sound_file: str = Form(None), profile: str = Form("high_pcm_16k")):
    send_multicast(zone, sound_file, profile=profile)
    return RedirectResponse("/", status_code=303)

@app.post("/schedule")
async def add_schedule(time: str = Form(...), zone: str = Form(...), audio_file: str = Form(None)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO schedules (time, zone, audio_file) VALUES (?,?,?)", (time, zone, audio_file))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)

@app.post("/delete-time")
async def delete_time(time: str = Form(...)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM schedules WHERE time = ?", (time,))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)

# Edit Bell
@app.get("/edit-bell/{time}", response_class=HTMLResponse)
async def edit_bell_form(request: Request, time: str):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT zone, audio_file FROM schedules WHERE time = ?", (time,)).fetchall()
    all_zones = conn.execute("SELECT name FROM zones ORDER BY name").fetchall()
    conn.close()

    current_zones = [row[0] for row in rows]
    current_audio = rows[0][1] if rows else ""
    audio_files = get_audio_files()

    return templates.TemplateResponse("edit_bell.html", {
        "request": request,
        "time": time,
        "current_zones": current_zones,
        "current_audio": current_audio,
        "audio_files": audio_files,
        "all_zones": all_zones,
    })

@app.post("/edit-bell")
async def edit_bell(old_time: str = Form(...), new_time: str = Form(...), zones: list[str] = Form(...), audio_file: str = Form(None)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM schedules WHERE time = ?", (old_time,))
    for zone in zones:
        conn.execute("INSERT INTO schedules (time, zone, audio_file) VALUES (?,?,?)", (new_time, zone, audio_file))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)

# Zone routes
@app.get("/add-zone", response_class=HTMLResponse)
async def add_zone_form(request: Request):
    return templates.TemplateResponse("add_zone.html", {
        "request": request,
    })

@app.post("/add-zone")
async def add_zone(name: str = Form(...), ip: str = Form(...), description: str = Form(None)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO zones (name, ip, description) VALUES (?,?,?)", (name, ip, description))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)

@app.get("/edit-zone/{zone_name}", response_class=HTMLResponse)
async def edit_zone_form(request: Request, zone_name: str):
    conn = sqlite3.connect(DB_PATH)
    zone = conn.execute("SELECT name, ip, description FROM zones WHERE name = ?", (zone_name,)).fetchone()
    conn.close()
    if not zone: return HTMLResponse("Zone not found")
    
    return templates.TemplateResponse("edit_zone.html", {
        "request": request,
        "zone": zone,
    })

@app.post("/edit-zone")
async def edit_zone(old_name: str = Form(...), name: str = Form(...), ip: str = Form(...), description: str = Form(None)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE zones SET name=?, ip=?, description=? WHERE name=?", (name, ip, description, old_name))
    conn.commit()
    conn.close()
    return RedirectResponse("/", status_code=303)

# Upload Sound
@app.get("/upload-sound", response_class=HTMLResponse)
async def upload_sound_form(request: Request):
    audio_files = get_audio_files()
    current_default = get_default_sound()

    return templates.TemplateResponse("upload_sound.html", {
        "request": request,
        "audio_files": audio_files,
        "current_default": current_default,
    })

@app.post("/upload-sound")
async def upload_sound(file: UploadFile = File(...)):
    if file.filename:
        content = await file.read()
        filepath = os.path.join(AUDIO_DIR, file.filename)
        with open(filepath, "wb") as f:
            f.write(content)
    # Redirect back to main dashboard after quick upload (full manager still linked from the page)
    return RedirectResponse("/", status_code=303)

@app.post("/set-default-sound")
async def set_default_sound(file: str = Form(...)):
    if file:
        set_setting("default_sound", file)
    return RedirectResponse("/upload-sound", status_code=303)


@app.get("/preview-transmitted")
async def preview_transmitted(file: str, profile: str = "legacy"):
    """Return the audio file encoded using the selected profile (for browser preview)."""
    filepath = os.path.join(AUDIO_DIR, file)
    if not os.path.exists(filepath):
        return {"error": "File not found"}

    prof = ENCODING_PROFILES.get(profile, ENCODING_PROFILES["legacy"])

    cmd = [
        "ffmpeg", "-i", filepath,
        "-ar", str(prof["sample_rate"]),
        "-ac", "1",
        "-acodec", prof["codec"],
        "-f", prof["format"],
        "-fflags", "+genpts",
        "-flush_packets", "1",
        *prof.get("extra_ffmpeg_args", []),
        "-f", "wav", "-"
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30
        )
        if result.returncode != 0:
            print(f"Preview encoding error [{profile}]: {result.stderr.decode()[-500:]}")
            return {"error": "Encoding failed"}

        return Response(
            content=result.stdout,
            media_type="audio/wav",
            headers={"Content-Disposition": f'inline; filename="preview_{profile}_{file}.wav"'}
        )
    except Exception as e:
        print(f"Preview error [{profile}]: {e}")
        return {"error": str(e)}


@app.post("/stop-streams")
async def stop_streams():
    """Kill all currently active multicast streams."""
    killed = 0
    for proc in list(active_streams):
        try:
            proc.terminate()
            killed += 1
        except Exception:
            pass
        if proc in active_streams:
            active_streams.remove(proc)
    return {"stopped": killed}


@app.get("/next-bell")
async def get_next_bell():
    info = get_next_bell_info()
    now = datetime.now()

    # Safe manual formatting (avoids platform-specific strftime flags like %-I)
    hour = now.hour % 12 or 12
    ampm = "AM" if now.hour < 12 else "PM"
    current_time_str = f"{hour}:{now.minute:02d} {ampm}"

    current_info = {
        "current_date": now.strftime("%Y-%m-%d"),
        "current_time": current_time_str,
        "current_weekday": now.strftime("%A"),
        "current_display": f"{now.strftime('%A')}, {now.strftime('%B')} {now.day} — {current_time_str}"
    }

    if not info:
        return {**current_info, "message": "No upcoming bells scheduled"}

    return {**current_info, **info}


print("✅ Bell System started with safe Daily Bell Schedule + Calendar logic")
