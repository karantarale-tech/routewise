# Roads and Maps

## 1. Purpose

To define how to connect a road service, a map, an address search service, and traffic to RouteWise.

## 2. Scope

A RouteWise Manager or a system administrator does this during the setup, and when a service changes.

## 3. Before You Start

- Decide which road service fits your team. See the table in section 5.1.
- For Valhalla or OSRM, you need a server with Docker and enough memory for your region.
- For Google, you need a Google Cloud project with billing on.

## 4. Open the Page

- The road service and the map: guided setup, step **Map & roads**. See [Guided Setup](routewise-guided-setup.md).
- Traffic: guided setup, step **Traffic**.
- All fields: **RouteWise Settings**, tabs **Roads and map** and **Traffic**. See [RouteWise Settings](routewise-settings.md).

## 5. Procedure

### 5.1 Pick a Road Service

The road service gives the driving time and the distance between places, and the road lines on the map. RouteWise uses the same service for the plan, the arrival times, the map lines, and the directions in the technician app.

| Service | Cost | Limits | Trucks | Use it for |
|---|---|---|---|---|
| OpenRouteService | A free key | The free plan has daily limits, for example 500 matrix and 2,000 route requests a day. Check the current terms. | Truck profile | A small team with no server of its own |
| Valhalla | Free, your own server | None | Truck profile | Many technicians, trucks |
| OSRM | Free, your own server | None | No. One profile for each server. | Fast answers, one vehicle type |
| Google Maps | Paid after a small free amount | A monthly limit that you set | No. Trucks get car times. | Real road times and typical traffic |
| Estimates only | Free | None | No | Tests only |

RouteWise saves each road time for 30 days in the Redis cache. A second plan for the same places needs almost no requests.

When the road service does not answer, RouteWise uses straight-line estimates for the missing pairs. The plan shows **Partly estimated**, and the map shows dashed lines.

### 5.2 Connect OpenRouteService

1. Make a free account at openrouteservice.org and copy the API key.
2. Open the guided setup, step **Map & roads**.
3. Select **OpenRouteService**.
4. Type the key in **API key**.
5. Click **Test roads**.
6. Click **Next**.

To use your own OpenRouteService server, type its address in **Server URL** on the RouteWise Settings form.

### 5.3 Run Your Own Valhalla Server

1. Find your region in the OpenStreetMap extracts at download.geofabrik.de.
2. Start the server:

   ```
   docker run -dt -v $PWD/custom_files:/custom_files -p 127.0.0.1:8902:8002 \
     -e tile_urls=https://download.geofabrik.de/<region>-latest.osm.pbf \
     ghcr.io/valhalla/valhalla-scripted:latest
   ```

   The first start downloads the data and builds the tiles. This takes time and memory. A small region needs a few GB. A large country needs much more.
3. Open the guided setup, step **Map & roads**.
4. Select **Your own Valhalla server**.
5. Type `http://127.0.0.1:8902` in **Server URL**.
6. Click **Test roads**.

To plan more than about 50 places in one block, do these steps:

1. Raise `max_matrix_location_pairs` in `custom_files/valhalla.json`.
2. Restart the container.
3. Set the same number in **Matrix block size** in RouteWise Settings.

Valhalla listens on port 8002 in the container. A second Frappe bench often uses port 8002 too. The command maps Valhalla to port 8902 on your server. If 8902 is also busy, change only the first number of `-p`. Run `ss -ltn` to see the ports in use.

To update the map data, do these steps:

1. Delete the old tiles in `custom_files`.
2. Restart the container. It builds the tiles again.
3. In RouteWise Settings, click **Roads > Clear saved road times**.

### 5.4 Run Your Own OSRM Server

1. Download your region from download.geofabrik.de as `region.osm.pbf`.
2. In the folder of the file, prepare the data one time:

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

4. Open the guided setup, step **Map & roads**.
5. Select **Your own OSRM server**.
6. Type `http://127.0.0.1:5000` in **Server URL**.
7. Click **Test roads**.

`--max-table-size 100` allows a block of 50 by 50 places (2,500 pairs). If you raise it, for example to 200, set **Matrix block size** to the new number of pairs (10000).

One OSRM server serves one vehicle profile. With `car.lua`, trucks get car times. Use Valhalla if trucks must have their own roads.

To update the map data, run the three prepare steps with a new file, restart the server, and click **Roads > Clear saved road times**.

### 5.5 Connect Google Maps for Road Times

1. In Google Cloud, make a project and turn on billing.
2. Turn on the **Routes API**.
3. Make an API key. Limit it to the Routes API, and to the IP address of your server if you can.
4. In Google Cloud, set a daily quota for the key.
5. Open the guided setup, step **Map & roads**.
6. Select **Google Maps**.
7. Type the key in **Google API key**.
8. Set **Monthly limit (matrix elements)**. The default is 9,000. 0 means no limit.
9. Click **Test roads**.

How RouteWise uses Google:

- RouteWise asks for times without traffic. It adds its own traffic slow-downs, so traffic does not count two times.
- Google bills each matrix element: one origin to one destination. A day with 60 places uses about 3,600 elements the first time. Later plans use the saved answers.
- RouteWise counts the elements of each month. It stops at **Monthly limit (matrix elements)**. The setup page shows the count.
- One Google matrix request has at most 625 elements. **Matrix block size** can make the block smaller, not larger.
- By default, the route lines are straight and only the times come from Google. The plan shows **Times only**. When **Draw Google's route lines** is on, RouteWise draws Google's lines with "Route lines © Google". Read Google's terms and decide.
- RouteWise sends the Google key only to Google's own address. It never sends it to the **Server URL**.

### 5.6 Pick the Map

| Map | Cost | Notes |
|---|---|---|
| OpenFreeMap | Free | The default. Light styles: Positron, Liberty, Bright. Dark styles: Dark, Fiord. **Own map style URL** sets the style of your own tile server. |
| Google Maps | About 100,000 tiles a month are free, then paid | Roadmap, satellite, hybrid and terrain. Needs a separate browser key. |

To use Google's map, do these steps:

1. In Google Cloud, turn on the **Map Tiles API**.
2. Make a second API key for the map only. Limit it to the Map Tiles API and to your website address (HTTP referrers).
3. Open the guided setup, step **Map & roads**.
4. Under **Map**, select **Google Maps**.
5. Type the map key in **Google key for the map**.
6. Click **Test map**.
7. In Google Cloud, set a daily quota for the Map Tiles API.

Things to know:

- The map key goes to the browser, so every RouteWise user can see it. RouteWise refuses the same key as the routing key.
- The browser loads the tiles straight from Google. RouteWise does not store or proxy them.
- Each browser counts its tiles and reports the count. At **Monthly limit (map tiles)**, every map goes back to OpenFreeMap and shows a note. The count is rough and stops a little early.
- The map shows the Google attribution. To show the official logo, put it on your site and type its address in **Google logo image address (optional)**.
- The map and its settings are only for RouteWise staff and technicians. Portal users cannot use them.

### 5.7 Address Search

RouteWise looks up addresses on your server. The browser never calls a search service.

| **Geocoder** | Services in order |
|---|---|
| Automatic, with **Road Engine** OpenRouteService and a key | OpenRouteService, Photon, Nominatim |
| Automatic, other cases | Photon, Nominatim |
| OpenRouteService, Photon or Nominatim | The selected service, then Nominatim |

- **Own search server URL** sets the address of your own Photon or Nominatim server.
- RouteWise saves each answer for 7 days.
- Search-as-you-type (the setup page and the pin page) does not use the public Nominatim server. Its usage policy does not allow it. It uses the other services, or your own Nominatim server.
- When no service answers, the address stays **Not set**. The scheduled lookup tries again every 10 minutes.
- RouteWise looks up only the addresses of jobs, depots and technician homes.

### 5.8 Traffic

Road services give free-flow times. Traffic slows the drives at busy times.

| **Traffic** | How the slow-downs are set |
|---|---|
| Off | No slow-down. |
| Manual | You type periods and a factor for each. 1.3 means 30 % longer. |
| HERE typical traffic | RouteWise asks HERE for typical slow-downs, one time for each step of the working day. |
| Google typical traffic | The same, with your Google key. One update uses about 350 matrix elements, which count against the monthly limit. |

To update typical traffic, do these steps:

1. Open the guided setup, step **Traffic**.
2. Select **HERE typical traffic** or **Google typical traffic**.
3. Type the key.
4. Select the **Time step**.
5. Click **Update from HERE** or **Update from Google**.

RouteWise covers the time from 1 hour before the working day to 3 hours after it. It replaces the table with the answer and joins next steps with the same slow-down. It updates again at 03:00 on the 1st of each month.

How the planner uses traffic:

1. The planner uses the average slow-down of each working day.
2. RouteWise then times each route with the slow-down at each real clock time.
3. A job that does not fit after this check is taken out and placed again if possible.

The Dispatch screen shows a **Traffic** label, and the timeline shows the rush hours as bands.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| OpenRouteService refused the API key (...) | HTTP 401 or 403. The key is wrong, switched off, or over its limit. Check it on openrouteservice.org. |
| OpenRouteService daily limit reached. (...) | The free plan used its daily limit. RouteWise stops asking at once. Click **Redraw roads** the next day, or use your own server. |
| Google refused the request (...) | Check the key, that the Routes API is on for it, and that billing is on. |
| Google quota reached / Google daily quota reached | The Google quota of the key is used. Wait, or raise the quota in Google Cloud. |
| The monthly Google limit of (n) elements is used up (...) | **Monthly limit (matrix elements)** is reached. Raise it, or wait for the next month. |
| OSRM refused the request as too big. (...) | Raise `--max-table-size`, or lower **Matrix block size**. |
| Valhalla unreachable / OSRM unreachable | The server does not run, or the address is wrong. Start it, and check **Server URL**. |
| HERE refused the API key. (...) | Check the key, and that Matrix Routing is on for it. |
| Add at least two depots or jobs with a map pin before asking HERE. | Typical traffic needs sample places. Add depots or pinned jobs. |
| The Google map key is the same as the server key, so it was not used. | Type a separate key in **Google key for the map**. |
| The plan shows **Partly estimated** | The road service did not answer for some pairs. Click **Redraw roads** in the **...** menu when the service is back. |

## 7. Important Notes

- Valhalla and OSRM have no login. Do not open their ports to the internet.
- Do not use the public OSRM demo server `router.project-osrm.org`. Its terms do not allow regular use.
- Vehicle Type stores **Height (m)** and **Weight (t)**, but no road engine uses them yet.
- Typical traffic is not live traffic. It cannot know about an accident today.
- The traffic slow-downs apply to every depot.
