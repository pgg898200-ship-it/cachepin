# EdgeChime × Leaflet: crossing the date line inside one zone

A point moves from (179, -18) to (-179, -18), in (longitude, latitude) degrees. Both endpoints lie inside the five-degree Fiji bounding box in [RFC 7946 §5.2](https://datatracker.ietf.org/doc/html/rfc7946#section-5.2). Its companion box covers the other 355 degrees at the same latitudes.

## Replay with Node.js 18 or later

```sh
git clone https://github.com/pgg898200-ship-it/streamsieve.git
cd streamsieve
git checkout --detach 891581c5af80f5ae43b971ea9db55cc66794601c
cd edgechime
node examples/antimeridian/demo.mjs
node --test examples/antimeridian/zones.test.mjs
```

The demo starts at (176, -18) inside the companion box and prints this final line:

```text
{ moves: 9, rawCallbacks: 12, logicalCallbacks: 8, differingMoves: 2 }
```

On moves 3 and 7, the point crosses between the two pieces of the Fiji box. Forwarding every rectangle callback would give each move one spurious leave and one enter. Mapping both pieces to their original zone ID suppresses those four callbacks. The counts exclude the initial membership check.

| Destination (longitude, latitude) | Raw callbacks | Zone events | Membership changes |
| --- | ---: | ---: | --- |
| (177, -18) | 2 | 2 | Enter Fiji, leave companion |
| (179, -18) | 0 | 0 | None |
| (-179, -18) | 2 | 0 | None |
| (-178, -18) | 2 | 2 | Leave Fiji, enter companion |
| (180, -18) | 2 | 2 | Enter Fiji, leave companion |
| (-180, -18) | 0 | 0 | None |
| (179, -18) | 2 | 0 | None |
| (179, -16) | 1 | 1 | Leave Fiji |
| (179, -20) | 1 | 1 | Enter Fiji |

## Input and limits

Pass static, positive-area 2D boxes as `[west, south, east, north]`. A box with west greater than east wraps across the date line. For Leaflet, wrap both sampled positions with `latlng.wrap()`, then call `zones.move(old.lng, old.lat, next.lng, next.lat, callback)`. Each callback receives the original box index and a boolean enter/leave flag. Longitudes 180 and -180 refer to the same position.

West and south edges are included. East and north edges are excluded. This checks membership at the two samples. Polygon interiors, geodesic intersections, intermediate crossings and altitude require separate handling.

[Install in a Leaflet page](https://github.com/pgg898200-ship-it/streamsieve/blob/ee138b023071e32a528062e07785fbd4692652c2/edgechime/examples/antimeridian/README.md#track-a-leaflet-marker-in-a-wrapped-world) · [Interactive geographic replay](https://pgg898200-ship-it.github.io/cachepin/edgechime/antimeridian/) · [Cartesian zone explorer on Hugging Face](https://huggingface.co/spaces/pgg-engineering/edgechime)
