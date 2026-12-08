# Put the JCI Toul Kork site online for free

Three parts, three free services:

| Part | Service | Folder |
|---|---|---|
| Database | Neon (Postgres) | - |
| Photos | Cloudinary | - |
| API (Django) | Render web service | Admin Portal/backend |
| Admin site | Cloudflare Pages | Admin Portal/frontend |
| Public site | Cloudflare Pages | User Portal |

Free plans change. Check each limit on the provider's site.
Render's free API sleeps after 15 minutes without visits; the first visit then takes about 30 seconds.

## 1. GitHub
Create two private repositories: `jci-admin` (the whole Admin Portal folder) and `jci-website` (the User Portal folder).
`.env`, `.venv`, `node_modules` and `media` are already ignored. Never commit a `.env` file.

## 2. Database (Neon)
Sign up at neon.tech, create a project, copy the connection string (starts with `postgresql://`). This is `DATABASE_URL`.

## 3. Photos (Cloudinary)
Sign up at cloudinary.com, open the dashboard and copy the "API environment variable" (starts with `cloudinary://`). This is `CLOUDINARY_URL`.

## 4. Fill the database once, from your computer
In `backend\.env` temporarily set `DATABASE_URL=...` and `CLOUDINARY_URL=...` (comment out the POSTGRES_* lines), then:

    python -m pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo
    python manage.py createsuperuser

Then remove those two lines again so local work uses your own database.

## 5. API (Render)
New > Web Service > pick `jci-admin`.
- Root directory: `backend`
- Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` (the migrate part creates new database columns on every deploy; without it, sign-in fails with a 500 after an update that adds fields)
- Start command: `gunicorn config.wsgi`
- Instance type: Free
Environment variables:

    DJANGO_DEBUG=0
    DJANGO_SECRET_KEY=<long random text>
    DATABASE_URL=<from Neon>
    CLOUDINARY_URL=<from Cloudinary>
    CORS_ALLOWED_ORIGINS=<the two Cloudflare addresses, comma separated, no trailing slash>
    ADMIN_FRONTEND_URL=<admin Cloudflare address>
    PUBLIC_SITE_URL=<public Cloudflare address>
    TELEGRAM_BOT_TOKEN=<new token>
    TELEGRAM_CHAT_ID=<group id>
    VISIT_INGEST_KEY=<a long random text; the website sends the same text with each visit, so nobody can fake the visitor numbers>

Visitor details: besides the country, the admin Visitors page shows city, region, continent, time zone, internet provider, device, browser, system, screen size, language, new or returning, where visitors came from, pages viewed, time on the website and clicks. Only counters are stored (table `website_visitstat`): no IP address, name or visitor ID. They need migration `website 0015`, so deploy the API first, then the website.

Visitor countries: the public website's Cloudflare Worker needs the same text as a secret. In Cloudflare, open the website Worker, then Settings, Variables and secrets, add a secret named `VISIT_INGEST_KEY` with the same value as on Render, and deploy. (The website's `wrangler.jsonc` has `keep_vars: true`, so later deploys from GitHub keep it. Without that line, every deploy deletes variables added in the dashboard. If the secret is ever missing, open `/visit?test=1` on the website to check.) Then switch "Show flags in the website footer" on under Settings in the admin.

Render gives the API an address like `https://jci-api.onrender.com`. Check `/api/public/content/` opens there.

## 6. Websites (Cloudflare Pages)
Workers & Pages > Create > Pages > connect GitHub. Make two projects:
- Public site: repo `jci-website`, build command `npm run build`, output folder `dist`, variable `VITE_API_URL=<Render address>`
- Admin site: repo `jci-admin`, root `frontend`, build command `npm run build`, output folder `dist`, variables `VITE_API_URL=<Render address>` and `VITE_PUBLIC_SITE_URL=<public address>`

`public/_redirects` is already in both so refreshing a page works.

## 7. Connect them
Go back to Render, set the three address variables to the real Cloudflare addresses, and let it redeploy.
Telegram links become clickable once they are real https addresses.
