# Holo Atlas

A 3D hologram map for foldable phones covering the Seychelles, Cape Town and the Winelands, and Dubai, built from real satellite, elevation and building data.

## Open it

Open `index.html` through a web server (not by double-clicking the file). For a quick local test, run this from this folder:

```
python3 -m http.server 8000
```

then visit http://localhost:8000 in a browser.

## Hologram mode with face tracking

Tap the cube button to turn on Hologram mode. Where the browser allows the camera, the front camera follows your eyes and the map is redrawn from where your head is. Tap the small camera preview to switch cameras.

The camera only works when the page is served over HTTPS (or from localhost). It does not work inside the Claude app, which blocks the camera for pages. Without the camera, drag to peek around the map.

The `face/` folder holds the face detector (MediaPipe Tasks Vision 1.2.3, Apache 2.0) so tracking works without outside downloads.

## Data sources

- Satellite: Copernicus Sentinel-2 (ESA / EU); Victoria aerial: World Bank Drone4Development via OpenAerialMap (CC BY 4.0)
- Elevation: Copernicus GLO-30
- Buildings and Dubai roads: © Overture Maps Foundation and OpenStreetMap contributors (ODbL)
- Landmark text: Wikipedia (CC BY-SA 4.0); photos: Wikimedia Commons, each credited in the app
