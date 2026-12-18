# Security and Privacy

## 1. Purpose

To define which data RouteWise sends to outside services, which data it shows in public, and how it keeps keys and proof files.

## 2. Scope

System administrators and data protection officers read this page before they turn on a service.

## 3. Before You Start

- Read the terms of each outside service that you turn on.
- Decide if your company may send addresses and positions to that service.

## 4. Open the Page

The settings that control the outside services are in RouteWise Settings, tabs **Roads and map**, **Traffic** and **Customers**. See [RouteWise Settings](routewise-settings.md).

## 5. Procedure

### 5.1 Know What Goes to Outside Services

| Data | Goes to | When |
|---|---|---|
| Address text of jobs, depots and technician homes | The address search service: OpenRouteService, Photon, Nominatim, or your own server | When RouteWise looks up a pin, and when a user searches on the setup page or the pin page |
| Map positions (latitude and longitude) of depots, jobs and homes | The road service: OpenRouteService, Valhalla, OSRM or Google | When RouteWise plans, draws routes, or tests the road service |
| Map positions of depots and open jobs (a small sample) | HERE or Google | When RouteWise updates typical traffic |
| The visible map area | OpenFreeMap or Google, from the browser of each user | When a page shows a map |
| Visit messages with the company name, the day and the window | The email server of the site, and the SMS gateway | When customer updates are on |

- Your server sends the address searches, road requests and traffic requests. The browser never calls these services.
- RouteWise looks up only the addresses of jobs, depots and technician homes. Other ERPNext addresses are never sent.
- With Valhalla, OSRM, or your own search server, the data stays on your servers.
- Nothing is sent to the author of RouteWise.

### 5.2 Know How Keys Are Kept

| Key | Where it is kept | Who sees it |
|---|---|---|
| **OpenRouteService API key** | Password field, encrypted | Nobody. The setup page shows only the last 4 characters. |
| **Google API key** | Password field, encrypted | Nobody. RouteWise sends it only to Google's own address. |
| **HERE API key** | Password field, encrypted | Nobody |
| **Google key for the map** | Plain field | Every RouteWise user. The browser needs it to load the map. |

To protect the map key, do these steps:

1. Make the map key a separate key from the routing key. RouteWise refuses the same key.
2. In Google Cloud, limit it to the Map Tiles API.
3. Limit it to your website address (HTTP referrers).
4. Set a daily quota.

The map tile count and the map settings are only for RouteWise staff and technicians. RouteWise refuses these requests from portal users.

### 5.3 Know What the Public Tracking Page Shows

The tracking page needs no login. Anyone with the link can open it.

| Shows | Does not show |
|---|---|
| The company name | The address |
| The day and the arrival window | The phone number |
| The first name of the technician | Other customers |
| The number of visits before this one | A map or a live position |
| The progress steps | |

- The link has a random code of 32 characters.
- The link stops working 7 days after the job date.
- An address that opens more than 30 tracking pages in a minute gets the "not active" page.
- Search engines are told not to index the page.

See [Customer Updates](routewise-customer-updates.md).

### 5.4 Know How the Live Position Is Kept

- The technician app sends the position at most every 30 seconds, only while the app is open, and only on the day of the route.
- RouteWise keeps only the last position, in the Redis cache, for 15 minutes.
- RouteWise stores no location history.
- The technician can refuse location access. The app works without it.

### 5.5 Know How Proof Is Kept

- Photos and signatures are private files, attached to the Service Job.
- Only users with access to the Service Job can open them.
- RouteWise accepts only JPEG and PNG pictures, checked by their content.

### 5.6 Know What Stays in the Cache

| Data | Kept for |
|---|---|
| Road times and road lines | 30 days |
| Address search answers | 7 days |
| Last technician position | 15 minutes |
| Compare plans results | 1 hour |
| Google element and tile counts of a month | 45 days |

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| The Google key for the map must be a different key from the Google API key. | Make a separate map key. |
| The Google map key is the same as the server key, so it was not used. | An old setting has the same key. Type a separate map key. |
| Only RouteWise users can use the map. | The user has no RouteWise role. |

## 7. Important Notes

- Choose a self-hosted road service and search server if addresses must not leave your servers.
- Customer messages contain a link to the tracking page. Anyone who gets the message can open it until it expires.
- Back up the private files. They hold the photos and signatures.
