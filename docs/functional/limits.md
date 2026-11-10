# Limits

These are the things RouteWise does not do today.

## Planning

- A Route Plan covers one day at one depot. A technician belongs to one depot.
- A shift cannot cross midnight.
- A job has one time window. Several windows per job are not supported.
- Time off in the middle of a day is noted, but not planned around.
- A break can fall during a drive in the planner's model. The final timing shows the break between two stops.
- Typical traffic only. Live traffic is not used.
- Plan several days has no overnight stays, uses the first day's rush hours for the whole period, and cannot be cancelled from the screen.

## Equipment and stock

RouteWise does not check equipment or stock. It does not know what is in a van.

## Technician app

- Offline use and installing on the phone need HTTPS.
- The live position works only while the app is open. There is no location history.

## Job sources

Jobs can be made from Sales Orders. Issues and Maintenance Visits are not supported as sources.

## Customer updates

- The tracking page shows an arrival window. It has no map.
- The arrival window follows the plan and the **Running late** button. It does not follow the live position.

## Insights

- Insights compare planned and recorded arrival times. Driving time and distance are the planned values, because RouteWise does not record the driven route.
- There are no Desk reports.

## Road services

- OSRM has one vehicle profile per server. Trucks get car times.
- The OpenRouteService free plan has daily limits. Saved road times keep the use low.
- RouteWise has not been tested against every real road service at scale. Test yours before you rely on it.
