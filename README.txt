Experimental Music Map
======================

This is an interactive map showing experimental, improvised, and underground music events in Berlin and Paris.

Live: https://vesabios.github.io/event-map/

Files:
- index.html - Landing page (redirects to map.html)
- map.html - Main interactive map
- scrape_berlin.py - Scrapes echtzeitmusik.de into events.json (re-run to refresh)
- generate_ics.py - Builds .ics calendar files from the event JSON
- events.json - Berlin events data
- events_paris.json - Paris events data

Features:
- Toggle between Berlin and Paris
- From/To date range filter, with a "My trip" preset (see TRIP in map.html)
- Color-coded events by date (yellow=soon, green=distant)
- Venues & Resources layer for Berlin
- Basic French translation for Paris events
- Image support in popups

Refreshing the data:
- Berlin:  python scrape_berlin.py   (then: python generate_ics.py for the .ics)
- Geocoding reuses existing coordinates as a cache; only new venues hit Nominatim.

Data Sources:
- Berlin: echtzeitmusik.de
- Paris: agenda-informe.com

Built with Leaflet.js, OpenStreetMap, and Nominatim geocoding.