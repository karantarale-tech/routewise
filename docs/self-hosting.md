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
   docker run -dt -v $PWD/custom_files:/custom_files -p 127.0.0.1:8902:8002 \
     -e tile_urls=https://download.geofabrik.de/<region>-latest.osm.pbf \
     ghcr.io/valhalla/valhalla-scripted:latest
   ```

   The first start downloads the data and builds the tiles. This takes time and memory. A small region needs a few GB. A large country needs much more.

3. Open the setup page, pick **Your own Valhalla server**, and enter `http://127.0.0.1:8902`.
4. Click **Test roads**.

To plan more than about 50 locations at once, raise `max_matrix_location_pairs` in `custom_files/valhalla.json`, then restart the container. Set the same number in RouteWise Settings.

Port 8002 is often used by a second Frappe bench (benches use 8000, 8001, 8002 and so on). The command above maps the port on your machine to 8902. The first number in `-p` is the port on your machine, so change only that one if 8902 is busy too. Check what is free with `ss -ltn`.

Valhalla has no login. Do not open its port to the internet.

### Update the map data

1. Delete the old tiles in `custom_files`.
2. Restart the container. It builds the tiles again.
3. In RouteWise Settings, change **Road data version**. This clears the saved road times.

## OSRM

OSRM is a good choice when you want the fastest answers and one vehicle type. It has no request limits.

1. Download your region from download.geofabrik.de as `region.osm.pbf`. For example, Texas is about 600 MB.
2. Prepare the data. Run these once, in the folder that holds the file:

   ```
   docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/region.osm.pbf
   docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-partition /data/region.osrm
   docker run -t -v $PWD:/data ghcr.io/project-osrm/osrm-backend osrm-customize /data/region.osrm
   ```

3. Start the server:

   ```
   docker run -d -p 127.0.0.1:5000:5000 -v $PWD:/data ghcr.io/project-osrm/osrm-backend \
     osrm-routed --algorithm mld --max-table-size 100 /data/region.osrm
   ```

4. Open the setup page, pick **Your own OSRM server**, and enter `http://127.0.0.1:5000`.
5. Click **Test roads**.

Things to know:

- One OSRM server serves one vehicle type, the one in its profile (`car.lua` above). Technicians with a truck use the same server, so their times are car times. Use Valhalla if trucks must have their own roads.
- `--max-table-size 100` is the default. It allows a block of 50 by 50 locations. If you raise it (for example, to 200, which allows 100 by 100 locations), set **Max matrix pairs** in RouteWise Settings to the new number of pairs (10000).
- OSRM has no login. Do not open its port to the internet.
- Do not use the public demo server `router.project-osrm.org`. Its terms do not allow regular use.
- To update the map data, run the three prepare steps again with a new file, restart the server, and change **Road data version** in RouteWise Settings.

## Google Maps

Google gives real road times and typical traffic. It is not free: you need a Google Cloud billing account with a card, and only a small amount is free each month. Check the current prices and the free amount on Google's pricing page.

1. In Google Cloud, create a project and turn on billing for it.
2. Turn on the **Routes API**. (Turn on the **Roads API** too only if you want the optional "nearest road" check.)
3. Create an API key. Limit the key to the Routes API, and to your server's IP address if you can.
4. In Google Cloud, set a daily quota for the key. This is your second safety net.
5. Open the setup page, pick **Google Maps**, paste the key, and click **Test roads**.

How RouteWise uses it:

- **Road times.** RouteWise asks for times without traffic, which is the cheapest kind of request. It adds its own traffic slow-downs (see Traffic in the user guide), so traffic is not counted twice.
- **What costs money.** Google bills each matrix element (one origin to one destination). A day with 60 places is about 3,600 elements the first time. RouteWise saves every answer, so later plans ask for far less.
- **Monthly limit.** RouteWise counts the elements it asks for, and stops at the **Monthly limit** (9,000 by default). This keeps you in the free amount. It shows the count on the setup page. Set 0 for no limit.
- **Route lines.** By default the map shows straight lines, and only the times come from Google. This is because Google's terms ask for Google's name next to its routes on a map that is not a Google map. If you turn on **Draw Google's route lines**, RouteWise shows "Route lines © Google". Read Google's terms and decide for yourself.
- **Trucks.** Google gives car times. Technicians with a truck use the same times.

Google can also give typical traffic (**Traffic > Google typical traffic**). It uses the same key. One update uses about 350 matrix elements, which count against the monthly limit.

### Google map tiles

By default the map comes from OpenFreeMap, which is free with no limits. You can show Google's map instead. It has satellite, hybrid and terrain views. About 100,000 map tiles a month are free, then it is paid. Check the current prices on Google's pricing page.

1. In Google Cloud, turn on the **Map Tiles API** for your project.
2. Create a **second** API key just for the map. Limit it to the Map Tiles API and to your website address (HTTP referrers). Do not use the key you use for routing.
3. Open the setup page, go to **Map and roads**, pick **Google Maps** under **Map**, paste the map key, and click **Test map**.
4. Set a daily quota for the Map Tiles API in Google Cloud. This is your second safety net.

Things to know:

- **The map key is public.** The map loads in each user's browser, so every logged-in user can see this key. That is why it must be a separate key with limits. RouteWise refuses to save the same key as your routing key, and never sends the routing key to a browser.
- **Nothing is stored on your server.** Google's terms do not allow caching or proxying tiles. The browser loads them straight from Google and follows Google's cache rules.
- **Monthly limit.** Each browser counts the tiles it loads and reports the count. At the **Monthly limit (map tiles)** (90,000 by default) every map goes back to OpenFreeMap by itself, and a note says so. The count is rough: it counts tiles the browser cache may have answered, so it stops a little early.
- **Attribution.** Google asks for its logo and its data copyright, in full, on its map. RouteWise shows "Google Maps" and the copyright text in the corner. To show the official logo, download it from Google's brand resources, put it on your site, and enter its address in **Google logo image address**.
- **Dark mode** uses a dark style for the roadmap view. Satellite, hybrid and terrain have no dark style.
- **Route lines.** Google's terms for its route lines are separate from its map tiles. See Route lines above.

## Try the app without a road service

The folder `routewise/tests` has a small fake Valhalla, OSRM and Google server. It draws grid-like roads. It is for tests and demos only.

```
python -m routewise.tests.fake_valhalla 8765
```

Then enter `http://127.0.0.1:8765` as the Valhalla URL, or as the OSRM URL.

## Map tiles

The map uses free OpenFreeMap tiles. They need no key. To use your own tile server, enter its style URL in **RouteWise Settings > Tile style url override**.

## Address search

RouteWise looks up addresses on the server. With an OpenRouteService key, it uses that service. Without a key, it uses Photon and then Nominatim. These public services ask for light use. Set your own server in RouteWise Settings before you import many addresses.

## HTTPS

The technician app works offline and installs on a phone only on HTTPS. Use a certificate from Let's Encrypt or your own authority.
