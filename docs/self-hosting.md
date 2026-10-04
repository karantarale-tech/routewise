# Road services and map data

RouteWise needs a road service for real travel times. Pick one in the setup page.

## OpenRouteService

Use this for a small team and no server of your own.

1. Create a free account at openrouteservice.org and copy the API key.
2. Paste the key in the setup page and click **Test roads**.

The free plan has daily limits. At the time of writing, the limits are 500 matrix requests and 2,000 route requests a day. RouteWise saves every road time it gets, so a second plan for the same jobs needs almost no requests.

Check the current terms on the OpenRouteService website. Make sure they fit your business.

## Valhalla

Use this when you have many technicians, or when you do not want request limits.

1. Pick the region from the OpenStreetMap extracts at download.geofabrik.de.
2. Run the server:

   ```
   docker run -dt -v $PWD/custom_files:/custom_files -p 127.0.0.1:8002:8002 \
     -e tile_urls=https://download.geofabrik.de/<region>-latest.osm.pbf \
     ghcr.io/valhalla/valhalla-scripted:latest
   ```

   The first start downloads the data and builds the tiles. This takes time and memory. A small region needs a few GB. A large country needs much more.

3. Open the setup page, pick **Your own Valhalla server**, and enter `http://127.0.0.1:8002`.
4. Click **Test roads**.

To plan more than about 50 locations at once, raise `max_matrix_location_pairs` in `custom_files/valhalla.json`, then restart the container. Set the same number in RouteWise Settings.

Valhalla has no login. Do not open its port to the internet.

### Update the map data

1. Delete the old tiles in `custom_files`.
2. Restart the container. It builds the tiles again.
3. In RouteWise Settings, change **Road data version**. This clears the saved road times.

## Try the app without a road service

The folder `routewise/tests` has a small fake Valhalla server. It draws grid-like roads. It is for tests and demos only.

```
python -m routewise.tests.fake_valhalla 8765
```

Then enter `http://127.0.0.1:8765` as the Valhalla URL.

## Map tiles

The map uses free OpenFreeMap tiles. They need no key. To use your own tile server, enter its style URL in **RouteWise Settings > Tile style url override**.

## Address search

RouteWise looks up addresses on the server. With an OpenRouteService key, it uses that service. Without a key, it uses Photon and then Nominatim. These public services ask for light use. Set your own server in RouteWise Settings before you import many addresses.

## HTTPS

The technician app works offline and installs on a phone only on HTTPS. Use a certificate from Let's Encrypt or your own authority.
