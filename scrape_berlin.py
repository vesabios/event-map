#!/usr/bin/env python3
"""
Scrape the echtzeitmusik.de Berlin concert calendar into events.json.

The calendar page (index.php?page=calendar) is a flat HTML table where each
event is delimited by an `<!-- ENTRY:  #id   DD.MM.YYYY -->` comment. Each
block carries an address, a day-of-week + time row, a venue name box, and an
info/description div.

Geocoding reuses coordinates already present in events.json and
resources_berlin.json as a cache, so Nominatim is only queried for genuinely
new addresses (1 req/sec, per their usage policy).

Usage:  python scrape_berlin.py
"""
import json, re, time, sys, html, urllib.parse, urllib.request, os

CAL_URL = "https://www.echtzeitmusik.de/index.php?page=calendar"
UA = "event-map/1.0 (personal trip planner; contact via github.com/vesabios/event-map)"
HERE = os.path.dirname(os.path.abspath(__file__))

def fetch(url, encoding=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return raw.decode(encoding or "utf-8", errors="replace")

def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s or "")

def clean(s):
    """Strip tags, collapse whitespace, unescape entities, strip."""
    if s is None:
        return ""
    s = strip_tags(s)
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def clean_address_for_geocode(addr):
    """Produce Nominatim-friendly query candidates from a messy address.

    echtzeitmusik addresses carry parentheticals ('(Hinterhof 1. Etage)'),
    floor notes, and neighborhood suffixes that defeat the geocoder. We strip
    those and, where possible, reduce to 'Street Number, PLZ Berlin'.
    """
    if not addr:
        return []
    a = re.sub(r"\([^)]*\)", " ", addr)        # drop parentheticals
    a = re.sub(r"\s+", " ", a).strip(" ,")
    cands = []
    zipm = re.search(r"\b(\d{5})\b", a)
    if zipm:
        plz = zipm.group(1)
        before = a[: zipm.start()].rstrip(" ,")
        # last comma-separated chunk before the PLZ is usually the street
        street = before.split(",")[-1].strip()
        # a street chunk should contain a house number; keep only up to it
        sm = re.search(r"^(.*?\d+\s*[a-zA-Z]?)", street)
        if sm:
            street = sm.group(1).strip()
        if street:
            cands.append(f"{street}, {plz} Berlin")
        cands.append(f"{plz} Berlin")        # postal centroid fallback
    cands.append(a)                          # whole cleaned string
    # de-dupe preserving order
    seen, out = set(), []
    for c in cands:
        if c and c.lower() not in seen:
            seen.add(c.lower()); out.append(c)
    return out

def cell(pattern, block, flags=re.S):
    m = re.search(pattern, block, flags)
    return m.group(1) if m else ""

def parse_calendar(htmltext):
    # Split into per-entry blocks on the ENTRY comment.
    parts = re.split(r"<!-- ENTRY:\s*#(\d+)\s+(\d{2}\.\d{2}\.\d{4})\s*-->", htmltext)
    # parts = [pre, id1, date1, block1, id2, date2, block2, ...]
    events = []
    for i in range(1, len(parts) - 2, 3):
        eid = parts[i]
        d, m, y = parts[i + 1].split(".")
        date_iso = f"{y}-{m}-{d}"
        block = parts[i + 2]

        address = clean(cell(r'class="calender-entry-address">(.*?)</div>', block))

        # day-of-week + time live in two tagUhrzeit cells
        uhr = re.findall(r'class="tagUhrzeit"[^>]*>(.*?)</td>', block, re.S)
        day = clean(uhr[0]) if len(uhr) >= 1 else ""
        time_ = clean(uhr[1]) if len(uhr) >= 2 else ""

        venue_raw = cell(r'class="name-box">(.*?)</td>', block)
        venue = clean(venue_raw.replace("<br>", " "))

        info_raw = cell(r'class="calender-entry-info">(.*?)</div>', block)
        # keep paragraph breaks: <br> -> newline before cleaning
        info = info_raw.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
        info = html.unescape(re.sub(r"<[^>]+>", "", info))
        info = re.sub(r"[ \t]+", " ", info)
        info = re.sub(r"\n\s*\n\s*\n+", "\n\n", info).strip()

        # skip empty date-header / placeholder rows
        if not venue and not info:
            continue

        events.append({
            "id": eid,
            "date": date_iso,
            "day": day,
            "time": time_,
            "venue": venue,
            "address": address,
            "description": info,
        })
    return events

def load_geocache():
    """Build address->(lat,lng) cache from prior data files."""
    cache = {}
    for fname in ("events.json", "resources_berlin.json"):
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        for e in data:
            a = (e.get("address") or "").strip()
            if a and e.get("lat") and e.get("lng"):
                cache.setdefault(a.lower(), (e["lat"], e["lng"]))
            # also key by venue name as a weaker fallback
            v = (e.get("venue") or e.get("name") or "").strip()
            if v and e.get("lat") and e.get("lng"):
                cache.setdefault("venue::" + v.lower(), (e["lat"], e["lng"]))
    return cache

def nominatim(query):
    q = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1,
                                "countrycodes": "de"})
    url = "https://nominatim.openstreetmap.org/search?" + q
    time.sleep(1.1)  # Nominatim policy: <=1 req/sec
    data = json.loads(fetch(url))
    if data:
        return float(data[0]["lat"]), float(data[0]["lon"])
    return None, None

def geocode(address, cache):
    key = address.lower()
    if key in cache:
        return cache[key]
    for cand in clean_address_for_geocode(address):
        if cand.lower() in cache:
            cache[key] = cache[cand.lower()]
            return cache[key]
        try:
            lat, lng = nominatim(cand)
        except Exception as ex:
            print(f"  geocode error for {cand!r}: {ex}", file=sys.stderr)
            lat = lng = None
        if lat is not None:
            cache[key] = cache[cand.lower()] = (lat, lng)
            return lat, lng
    return None, None

def main():
    print("Fetching calendar...")
    page = fetch(CAL_URL, encoding="cp1252")
    events = parse_calendar(page)
    print(f"Parsed {len(events)} events; "
          f"{events[0]['date']} -> {events[-1]['date']}")

    cache = load_geocache()
    print(f"Geocode cache: {len(cache)} known addresses/venues")

    for e in events:
        lat = lng = None
        if e["address"]:
            lat, lng = geocode(e["address"], cache)
        if lat is None and e["venue"]:
            lat, lng = cache.get("venue::" + e["venue"].lower(), (None, None))
        e["lat"], e["lng"] = lat, lng
        if lat is None:
            print(f"  no coords: {e['venue']} | {e['address']}", file=sys.stderr)

    mapped = sum(1 for e in events if e.get("lat"))
    print(f"Geocoded: {mapped}/{len(events)} have coordinates")

    out = os.path.join(HERE, "events.json")
    json.dump(events, open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"Wrote {out}")

if __name__ == "__main__":
    main()
