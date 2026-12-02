"""Impor ekspor ICS: berkas kalender, bukan sinkronisasi Google real-time."""
from datetime import datetime, timedelta, date, time, timezone
from zoneinfo import ZoneInfo
from icalendar import Calendar, Event
import recurring_ical_events

JAKARTA = ZoneInfo("Asia/Jakarta")


def local(value, all_day_start=False):
    if isinstance(value, datetime):
        return value.astimezone(JAKARTA).replace(tzinfo=None) if value.tzinfo else value
    if isinstance(value, date):
        return datetime.combine(value, time(8 if all_day_start else 22, 0))
    raise ValueError("Tanggal kalender tidak didukung")


def parse_ics(content, start, days=30):
    cal = Calendar.from_ical(content)
    result = []
    end = start + timedelta(days=days)
    for e in recurring_ical_events.of(cal).between(start.date(), end.date()):
        raw_s = e.decoded("DTSTART")
        raw_e = e.decoded("DTEND") if "DTEND" in e else (raw_s + timedelta(days=1))
        if isinstance(raw_s, date) and not isinstance(raw_s, datetime):
            s = datetime.combine(raw_s, time.min)
            t = datetime.combine(raw_e, time.min)
        else:
            s, t = local(raw_s), local(raw_e)
        if t <= s:
            continue
        uid = str(e.get("UID", "event")) + ":" + s.isoformat()
        result.append({"title": str(e.get("SUMMARY", "Agenda kalender")),
                       "start": s.isoformat(timespec="minutes"),
                       "end": t.isoformat(timespec="minutes"),
                       "external_uid": uid})
    return result


def export_ics(events):
    cal = Calendar()
    cal.add("prodid", "-//SmartTask AI//ID")
    cal.add("version", "2.0")
    for e in events:
        event = Event()
        event.add("uid", e.get("id") or e.get("task_id") or "smarttask")
        event.add("summary", e["title"])
        event.add("dtstamp", datetime.now(timezone.utc))
        event.add("dtstart", datetime.fromisoformat(e["start"]).replace(tzinfo=JAKARTA))
        event.add("dtend", datetime.fromisoformat(e["end"]).replace(tzinfo=JAKARTA))
        cal.add_component(event)
    return cal.to_ical()
