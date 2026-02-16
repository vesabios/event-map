Experimental Music Map
======================

This is an interactive map showing experimental, improvised, and underground music events in Berlin and Paris.

Files:
- index.html - Landing page (redirects to map.html)
- map.html - Main interactive map
- events.json - Berlin events data (189 events)
- events_paris.json - Paris events data (1303 events)

Features:
- Toggle between Berlin and Paris
- Date range slider (today to 2 weeks ahead)
- Color-coded events by date (yellow=soon, green=distant)
- Genre labels on markers
- Basic French translation for Paris events
- Image support in popups

Data Sources:
- Berlin: echtzeitmusik.de
- Paris: agenda-informe.com

Built with Leaflet.js, OpenStreetMap, and Nominatim geocoding.