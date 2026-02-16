#!/usr/bin/env python3
"""Generate .ics calendar files from scraped event JSON + curated resources."""

import json
import re
import hashlib
from datetime import datetime, timedelta

def sanitize_ics(text):
    """Escape text for iCalendar format."""
    if not text:
        return ""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    text = text.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")
    return text

def fold_line(line):
    """Fold long lines per RFC 5545 (max 75 octets)."""
    result = []
    while len(line.encode('utf-8')) > 75:
        # Find a safe split point
        cut = 74
        while len(line[:cut].encode('utf-8')) > 74:
            cut -= 1
        result.append(line[:cut])
        line = " " + line[cut:]
    result.append(line)
    return "\r\n".join(result)

def parse_time(time_str):
    """Parse time like '20.00', '20:30', '21.00 Uhr' -> (hour, minute) or None."""
    if not time_str:
        return None
    m = re.search(r'(\d{1,2})[.:](\d{2})', time_str)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return (h, mi)
    return None

def make_uid(prefix, eid):
    """Generate a stable UID."""
    h = hashlib.md5(f"{prefix}-{eid}".encode()).hexdigest()[:12]
    return f"{prefix}-{h}@echtzeitmusik-map"

def event_to_vevent(e):
    """Convert a scraped event dict to a VEVENT string."""
    if not e.get("date"):
        return None
    
    parsed = parse_time(e.get("time", ""))
    date_str = e["date"].replace("-", "")
    
    lines = ["BEGIN:VEVENT"]
    lines.append(f"UID:{make_uid('ez', e.get('id', e['date']+e.get('venue','')))}") 
    lines.append(f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}")
    
    if parsed:
        h, mi = parsed
        # Berlin = Europe/Berlin
        dt_start = f"{date_str}T{h:02d}{mi:02d}00"
        # Assume ~2h duration
        end_h, end_mi = h + 2, mi
        if end_h >= 24:
            end_h = 23
            end_mi = 59
        dt_end = f"{date_str}T{end_h:02d}{end_mi:02d}00"
        lines.append(f"DTSTART;TZID=Europe/Berlin:{dt_start}")
        lines.append(f"DTEND;TZID=Europe/Berlin:{dt_end}")
    else:
        # All-day event
        lines.append(f"DTSTART;VALUE=DATE:{date_str}")
        lines.append(f"DTEND;VALUE=DATE:{date_str}")
    
    venue = (e.get("venue") or "").strip()
    genre = e.get("genre", "")
    summary_parts = [venue] if venue else ["Event"]
    if genre:
        summary_parts.append(f"[{genre}]")
    
    lines.append(fold_line(f"SUMMARY:{sanitize_ics(' '.join(summary_parts))}"))
    
    addr = (e.get("address") or "").replace("\r\n", ", ").replace("\n", ", ").strip()
    if addr:
        lines.append(fold_line(f"LOCATION:{sanitize_ics(addr)}"))
    
    desc = (e.get("description") or "").strip()
    if desc:
        lines.append(fold_line(f"DESCRIPTION:{sanitize_ics(desc)}"))
    
    if e.get("lat") and e.get("lng"):
        lines.append(f"GEO:{e['lat']};{e['lng']}")
    
    lines.append(f"CATEGORIES:{sanitize_ics(genre) if genre else 'Experimental Music'}")
    lines.append("END:VEVENT")
    return "\r\n".join(lines)

def resource_to_vevent(r, idx):
    """Convert a resource to a placeholder VEVENT (single marker event on today)."""
    # Resources are permanent locations, not time-bound events.
    # We'll skip them from the calendar — they don't have dates.
    return None

def generate_ics(events_files, resources_file=None, output="events.ics"):
    """Generate a combined .ics file."""
    
    all_events = []
    for ef in events_files:
        try:
            with open(ef, "r", encoding="utf-8") as f:
                all_events.extend(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Warning: could not load {ef}: {e}")
    
    print(f"Loaded {len(all_events)} events")
    
    # VTIMEZONE for Europe/Berlin
    vtimezone = """BEGIN:VTIMEZONE
TZID:Europe/Berlin
BEGIN:STANDARD
DTSTART:19701025T030000
RRULE:FREQ=YEARLY;BYDAY=-1SU;BYMONTH=10
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
TZNAME:CET
END:STANDARD
BEGIN:DAYLIGHT
DTSTART:19700329T020000
RRULE:FREQ=YEARLY;BYDAY=-1SU;BYMONTH=3
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
TZNAME:CEST
END:DAYLIGHT
END:VTIMEZONE"""

    cal_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//EchtzeitmusikMap//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Experimental Music Berlin",
        "X-WR-TIMEZONE:Europe/Berlin",
        vtimezone,
    ]
    
    count = 0
    for e in all_events:
        vevent = event_to_vevent(e)
        if vevent:
            cal_lines.append(vevent)
            count += 1
    
    cal_lines.append("END:VCALENDAR")
    
    ics_content = "\r\n".join(cal_lines)
    
    with open(output, "w", encoding="utf-8", newline="") as f:
        f.write(ics_content)
    
    print(f"Wrote {count} events to {output}")

if __name__ == "__main__":
    generate_ics(
        events_files=["events.json", "events_paris.json"],
        resources_file="resources_berlin.json",
        output="events.ics"
    )
