"""Penjadwal deterministik SmartTask AI (tanggal & waktu lokal WIB)."""
from __future__ import annotations
from datetime import datetime, timedelta, time
from collections import defaultdict

STEP = timedelta(minutes=30)


def dt(value):
    return value if isinstance(value, datetime) else datetime.fromisoformat(value)


def overlaps(start, end, existing):
    return any(start < dt(e["end"]) and end > dt(e["start"]) for e in existing)


def ceil_30(value):
    had_seconds = bool(value.second or value.microsecond)
    value = value.replace(second=0, microsecond=0)
    m = value.minute
    if m % 30 or had_seconds:
        value += timedelta(minutes=(30 - (m % 30)) if m % 30 else 30)
    return value


def generate_proposal(tasks, events, now=None, days=7, start_hour=8,
                      end_hour=22, daily_limit_hours=3,
                      preferred_task_name=""):
    """Kembalikan sesi & sisa menit tugas; tidak pernah mengubah kalender.

    Metode: earliest deadline first, dapat diberi prioritas eksplisit. Slot 30
    menit, memeriksa bentrokan & batas jam belajar per hari.
    """
    now = now or datetime.now()
    if not (0 <= start_hour < end_hour <= 24):
        raise ValueError("Jam belajar tidak valid")
    if not 1 <= days <= 30 or not 1 <= daily_limit_hours <= 12:
        raise ValueError("Rentang hari atau batas belajar tidak valid")
    horizon = now + timedelta(days=days)
    occupied = list(events)
    saved_minutes = defaultdict(int)
    day_minutes = defaultdict(int)
    for e in events:
        s, t = dt(e["start"]), dt(e["end"])
        if e.get("kind") == "planned" and e.get("task_id"):
            saved_minutes[e["task_id"]] += max(0, int((t-s).total_seconds()//60))
            # Batas harian termasuk pekerjaan yang sudah tersimpan.
            if s.date() == t.date():
                day_minutes[s.date()] += max(0, int((t-s).total_seconds()//60))
    pending = [t for t in tasks if not t.get("done") and dt(t["deadline"]) > now]
    preferred = preferred_task_name.strip().casefold()
    pending.sort(key=lambda t: (
        0 if preferred and (preferred in t["name"].casefold() or preferred in t.get("course", "").casefold()) else 1,
        dt(t["deadline"]), -int(t.get("importance", 3)),
    ))
    sessions, leftover = [], []
    for task in pending:
        remaining = max(0, int(task["minutes"]) - saved_minutes[task["id"]])
        due = min(dt(task["deadline"]), horizon)
        if remaining <= 0:
            continue
        cursor = ceil_30(now)
        while remaining > 0 and cursor + STEP <= due:
            today = cursor.date()
            opening = datetime.combine(today, time(hour=start_hour))
            closing = datetime.combine(today, time.min) + timedelta(hours=end_hour)
            if cursor < opening:
                cursor = opening
            if cursor + STEP > due:
                break
            if cursor + STEP > closing:
                cursor = ceil_30(datetime.combine(today + timedelta(days=1), time.min))
                continue
            if day_minutes[today] + 30 > int(daily_limit_hours*60) or overlaps(cursor, cursor+STEP, occupied):
                cursor += STEP
                continue
            proposed = {"task_id": task["id"], "title": task["name"],
                        "start": cursor.isoformat(timespec="minutes"),
                        "end": (cursor+STEP).isoformat(timespec="minutes"), "kind": "planned"}
            sessions.append(proposed)
            occupied.append(proposed)
            day_minutes[today] += 30
            remaining -= 30
            cursor += STEP
        if remaining > 0:
            leftover.append({"task": task["name"], "remaining_minutes": remaining,
                             "deadline": task["deadline"]})
    # Gabungkan blok berurutan untuk tugas yang sama agar kalender lebih rapi.
    merged = []
    for s in sorted(sessions, key=lambda x: (x["task_id"], x["start"])):
        if merged and merged[-1]["task_id"] == s["task_id"] and merged[-1]["end"] == s["start"]:
            merged[-1]["end"] = s["end"]
        else:
            merged.append(dict(s))
    merged.sort(key=lambda x: x["start"])
    return {"sessions": merged, "unscheduled": leftover,
            "message": f"{len(merged)} blok jadwal disarankan; {len(leftover)} tugas belum mendapat slot penuh."}


def proposal_is_safe(proposal, current_events):
    sessions = proposal.get("sessions", [])
    for i, item in enumerate(sessions):
        if dt(item["end"]) <= dt(item["start"]):
            return False
        if overlaps(dt(item["start"]), dt(item["end"]), current_events):
            return False
        if overlaps(dt(item["start"]), dt(item["end"]), sessions[:i]):
            return False
    return True
