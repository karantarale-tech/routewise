# Roads, maps, and traffic

## Road services

The road service gives the driving time and distance between places, and the road lines for the map. RouteWise uses the same service for planning, for the arrival times, for the map lines, and for the technician's directions.

| Service | Cost | Limits | Trucks | Good for |
|---|---|---|---|---|
| OpenRouteService | Free key | 500 matrix and 2,000 route requests a day (free plan, check current terms) | Yes | A small team, no server of your own |
| Valhalla | Free, your own server | None | Yes, with height and weight | Many technicians, trucks |
| OSRM | Free, your own server | None | No, one profile per server | The fastest answers, one vehicle type |
| Google Maps | Paid after a small free amount | A monthly limit you set | No | Real times and typical traffic |
| Estimates only | Free | None | No | Testing only |

Setup steps for each service are in [Road services and map data](../self-hosting.md).

### Saved road times

RouteWise saves every road time it gets for 30 days. A second plan for the same places needs almost no requests. **RouteWise Settings > Roads > Clear saved road times** starts fresh, for example after new map data on your own server.

### When the road service fails

- RouteWise uses straight-line estimates for the missing pairs. The speed and the detour factor come from earlier real answers, refreshed each week.
- The plan shows **Partly estimated**, and the map shows dashed lines.
- When OpenRouteService reaches its daily limit, RouteWise stops asking at once. Use **Redraw roads** the next day.
- The setup page shows the result of the last road check.

### Google Maps

- Google bills each time and distance pair. RouteWise counts the pairs each month and stops at **Google monthly limit**.
- RouteWise asks Google for times without traffic, the cheaper kind. It adds its own rush-hour slow-downs.
- Route lines are straight unless **Draw Google routes** is on. Google's terms need its attribution on non-Google maps. Without the lines, the plan shows **Times only**.

## Map tiles

| Provider | Cost | Notes |
|---|---|---|
| OpenFreeMap | Free | Default. Light style Positron, Liberty, or Bright. Dark style Dark or Fiord. |
| Google Maps | A small free amount, then paid | Needs a browser key that is not the server key. RouteWise counts the tiles each month. At **Google tiles monthly limit**, every map falls back to OpenFreeMap. |

Every map shows the attribution of its provider.

## Address search

The setup page and the pin page search addresses with OpenRouteService, Photon, or Nominatim. **Automatic** picks one. Results are saved for seven days.

## Traffic

Road services give free-flow times. Traffic makes the plan match real rush hours.

| Mode | How the slow-downs are set |
|---|---|
| Off | No slow-down. |
| Manual | You enter time periods and a factor for each. 1.3 means 30 % longer. **Use typical rush hours** fills in a start. |
| HERE typical traffic | RouteWise asks HERE for typical slow-downs in steps of 30, 60, or 120 minutes. It repeats this on the 1st of each month at 03:00. |
| Google typical traffic | The same as HERE, with your Google key. |

How the planner uses traffic:

1. The planner uses the average slow-down of each technician's working day.
2. RouteWise then times every route with the factor at each real clock time.
3. A job that no longer fits after this check is taken out and placed again if possible.

Things to know:

- This is typical traffic, not live traffic.
- **Weekdays only** is on by default. On a weekend, drives take free-flow time.
- The factors apply to every depot.
- Dispatch shows a **Traffic** label, and the timeline shows the rush hours as hatched bands.
