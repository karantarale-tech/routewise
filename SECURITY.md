# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| The newest release on `version-16` | Yes |
| Older releases | No |

## Report a Vulnerability

Do not open a public issue for a security problem.

1. On the repository, open **Security**, then click **Report a vulnerability**. Or send an email to karantarale.01@gmail.com.
2. Tell us the version, the steps to show the problem, and what an attacker can do.

You get an answer within 7 days. We fix the problem in a new release, and then publish an advisory. Tell us if you want your name in the advisory.

## Sensitive Parts

These parts need the most care. Reports about them are very welcome.

- **Public tracking page** (`/track/<token>`): open to guests. It must show only the visit of its token, and no address, phone number or position.
- **Whitelisted methods** in `routewise/api`: each one checks the role of the user, and a technician can change only their own published route.
- **Password fields**: the keys for OpenRouteService, Google and HERE. A key must go only to its own service, and never into a message, a log or a response.
- **Technician app**: the offline queue and the stored route on a shared phone.
- **Uploaded proof**: photos and signatures are private files of the site.
