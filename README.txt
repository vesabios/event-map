Berlin Experimental Music Map
=============================

Interactive map of experimental, improvised, and underground music events in Berlin.

Live: https://vesabios.github.io/event-map/

Files:
- index.html          - Landing page (redirects to map.html)
- map.html            - Main interactive map (single-file Leaflet + vanilla JS)
- berlin-venues.json  - 30 venues (source of truth; lat/lon geocoded via Nominatim)
- berlin-events.json  - Events Jul 9-26 2026, joined to venues by venue_id
- berlin-venue-details.json - Enrichment per venue: description, review quote,
                        links, photo URLs (researched from venue sites/press)
- berlin-event-details.json - Enrichment per event ("date|title" keys): event
                        description, event page URL, artists with blurbs + music links
- berlin-fallback-venues.json - Geocoded one-off venues referenced by name only
- berlin-data.js      - GENERATED from all of the above by geocode_venues.py; this
                        is what map.html actually loads (via <script> tag, so the
                        map works when opened directly from file:// - no server needed)
- geocode_venues.py   - Geocodes venue addresses via Nominatim, writes lat/lon back
                        into berlin-venues.json, and regenerates berlin-data.js.
                        Use --data-only to rebuild berlin-data.js without geocoding.
- resources_berlin.json - "Venues & Resources" overlay layer (loaded via fetch;
                        this one layer needs a local server to appear)
- scrape_berlin.py    - Legacy scraper for echtzeitmusik.de (events.json)
- generate_ics.py     - Builds .ics calendar files from event JSON

Running locally:
- Just open map.html - the event map works from file://.
- For the Venues & Resources overlay, serve the folder:
    python3 -m http.server 8741   ->  http://localhost:8741/map.html

Editing data:
1. Edit berlin-events.json / berlin-venues.json (and optionally the *-details.json)
2. Run: python3 geocode_venues.py --data-only   (rebuilds berlin-data.js instantly)
   Run without --data-only to re-geocode addresses too (~1s/venue, Nominatim limit)

Features:
- One pin per venue; clicking splits the view: map left, detail panel right
- Detail panel: venue description, press/review quote, photos, links, and per
  event: description, event page, artist blurbs with Bandcamp/SoundCloud links
- Genre filter (improv, experimental, sound-art, ...) and From/To date range
- "My trip" preset (TRIP const in map.html) and "This weekend" preset
- Pins color-coded by soonest event (yellow = soonest, green = latest)
- Events with no announced venue appear in a "Location TBA" panel (clickable)
- Venues & Resources overlay for Berlin

Built with Leaflet.js, OpenStreetMap/CARTO tiles, and Nominatim geocoding.
