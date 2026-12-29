# Integration Plan

1. Move the validated landmark catalog and pickup points into PostgreSQL/PostGIS.
2. Add a server-side proxy from Afubom Ride to the location search endpoint.
3. Replace booking text inputs with candidate selection and confirmation states.
4. Require explicit confirmation of a landmark and, where available, a pickup pin.
5. Preserve multiple pickup points and expose them only after verification.
6. Return ambiguity and no-match states instead of silent defaults.
7. Build admin verification tools for names, aliases, coordinates, and pickup points.
8. Test in staging with rider-reviewed examples before production.
9. Retain the existing booking form and manual location entry as a fallback if the service fails.

This standalone service must not be connected to the existing database until integration is explicitly approved.
