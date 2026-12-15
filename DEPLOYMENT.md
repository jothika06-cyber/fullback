# Render deployment

The Render Blueprint at [`render.yaml`](./render.yaml) creates a Django web
service, a private PostgreSQL database, and a persistent disk for complaint
photos. The database and media disk use paid Render plans; the disk keeps this
single-instance setup from losing uploaded files during deploys.

## Deploy

1. Push this project to a Git repository with `render.yaml` at its root and the
   Django project under `backend/`.
2. In Render, create a Blueprint from that repository.
3. When prompted, set `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to the
   full HTTPS origins of the frontend (comma-separated if there is more than
   one). Do not use wildcard origins.
4. If you add a custom API domain, set `DJANGO_ALLOWED_HOSTS` to include it.
   The Render-provided hostname is added automatically.
5. Wait for the first deployment to finish, then create an administrator from
   the service Shell with `python manage.py createsuperuser`.

Render generates `DJANGO_SECRET_KEY` and injects the PostgreSQL connection
string. The Blueprint collects static files during the build and applies
migrations before starting Gunicorn. HTTPS is terminated by Render; Django
trusts Render's forwarded HTTPS header and redirects HTTP requests.

## Complaint photos

Photos are stored on the persistent disk and are **not publicly served**. The
photo URL returned by the API requires an `Authorization: Bearer <access
token>` header. The resident who filed the complaint and managers can view it;
other residents receive 404. Frontend code must fetch the URL with its access
token (then display the returned image, for example via a browser object URL);
an ordinary `<img src="...">` request cannot attach the JWT header.

## API overview

All endpoints below require a bearer access token, except registration and token
issuance/refresh.

- `POST /api/register/` creates a resident account.
- `POST /api/token/` and `POST /api/token/refresh/` issue and refresh JWTs.
- `GET /api/me/` returns the signed-in user's name and role.
- `GET, POST /api/complaints/` lists the signed-in resident's reports or, for
  managers, all reports; `POST` creates a report. Lists support `search`,
  `category`, `status`, `ordering`, `page`, and `page_size` query parameters.
- `GET /api/complaints/summary/` returns total, status, and category counts for
  managers only.
- `PATCH /api/complaints/<id>/status/` lets managers update a report's status.
- `GET /media/complaint_photos/<path>` streams an authorized report photo.

Complaint submissions can include optional `latitude` and `longitude` values
together; the frontend can capture them with browser geolocation or accept
manual coordinates. Paginated complaint lists return `count`, `next`,
`previous`, and `results`.

Back up the PostgreSQL database and the media disk. Persistent disks are
instance-local and constrain horizontal scaling; move media to private object
storage before scaling the web service to multiple instances.

## Before production traffic

- Confirm the frontend origins and any custom API domain are correct in the
  service environment.
- Confirm the first deployment completes migrations and that an administrator
  can sign in.
- Test resident, manager, and unauthenticated access to complaint photos.
- Configure and verify backups for both PostgreSQL and uploaded photos.
