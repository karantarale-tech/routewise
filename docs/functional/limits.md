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

The equipment and stock features are not built. Their fields exist in the data model but are hidden: job materials, van warehouse, depot warehouse, the stock check, and the load list.

## Technician app

- Offline use and installing on the phone need HTTPS.
- Photos and signatures are not supported.

## Job sources

Jobs can be made from Sales Orders. Issues and Maintenance Visits are not supported as sources.

## Reports

There are no RouteWise reports or dashboards yet.

## Road services

- OSRM has one vehicle profile per server. Trucks get car times.
- The OpenRouteService free plan has daily limits. Saved road times keep the use low.
- RouteWise has not been tested against every real road service at scale. Test yours before you rely on it.
