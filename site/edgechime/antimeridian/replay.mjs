// The two RFC 7946 boxes and route match the pinned Node replay.
import { buildGeographicZones } from 'https://cdn.jsdelivr.net/gh/pgg898200-ship-it/streamsieve@891581c5af80f5ae43b971ea9db55cc66794601c/edgechime/examples/antimeridian/zones.mjs';
import { EdgeChime } from 'https://cdn.jsdelivr.net/gh/pgg898200-ship-it/streamsieve@891581c5af80f5ae43b971ea9db55cc66794601c/edgechime/index.js';

const names = ['Fiji', 'companion'];
const zones = buildGeographicZones([[177, -20, -178, -16], [-178, -20, 177, -16]]);
const rectangles = new EdgeChime([[177, -20, 180, -16], [-180, -20, -178, -16], [-178, -20, 177, -16]]);
const route = [[176, -18], [177, -18], [179, -18], [-179, -18], [-178, -18],
  [180, -18], [-180, -18], [179, -18], [179, -16], [179, -20]];

// Display both halves in the same Leaflet world copy. Wrap before querying either index.
const locations = route.map(([lng, lat]) => L.latLng(lat, lng < 0 ? lng + 360 : lng));
const interactive = document.querySelector('#interactive');
interactive.hidden = false;
const map = L.map('map', { zoomControl: false, keyboard: false, dragging: false,
  doubleClickZoom: false, scrollWheelZoom: false, touchZoom: false, boxZoom: false,
  zoomSnap: 0, zoomAnimation: false, fadeAnimation: false });
function fitRoute() {
  map.fitBounds([[-20, 176], [-16, 182]], { padding: [25, 24], animate: false });
}
fitRoute();
map.on('resize', fitRoute);
L.rectangle([[-20, 177], [-16, 182]], { color: '#141619', weight: 2, fillOpacity: 0.06 }).addTo(map);
L.polyline([[-22, 180], [-14, 180]], { color: '#141619', weight: 1, dashArray: '4 5' }).addTo(map);
const point = L.circleMarker(locations[0], { radius: 7, color: '#141619', weight: 2,
  fillColor: '#315bff', fillOpacity: 1 }).addTo(map);
const status = document.querySelector('#status');
const step = document.querySelector('#step');
let position = 0;

function reset() {
  position = 0;
  point.setLatLng(locations[0]);
  const here = [];
  const { lng, lat } = locations[0].wrap();
  zones.at(lng, lat, id => here.push(names[id]));
  status.textContent = 'Start (176, −18) · inside ' + here.join(', ');
  step.disabled = false;
}
step.addEventListener('click', () => {
  const before = locations[position].wrap();
  position++;
  const after = locations[position].wrap();
  const events = [];
  zones.move(before.lng, before.lat, after.lng, after.lat, (id, entered) => {
    events.push((entered ? 'entered ' : 'left ') + names[id]);
  });
  // The raw split rectangles use [-180, 180) coordinates for the seam.
  const raw = rectangles.move(before.lng === 180 ? -180 : before.lng, before.lat,
    after.lng === 180 ? -180 : after.lng, after.lat, () => {});
  point.setLatLng(locations[position]);
  status.textContent = 'Move ' + position + ' to (' + route[position].join(', ') + ') · ' +
    raw + ' rectangle callbacks · ' + events.length + ' zone events' + (events.length ? ' · ' + events.join(', ') : '');
  step.disabled = position === route.length - 1;
});
document.querySelector('#reset').addEventListener('click', reset);
document.querySelector('#fallback').hidden = true;
reset();
