# GBP Auto Poster

Automate Google Business Profile posts with scheduled content publishing, multi-outlet management, and programmatic image generation. Cross-post to Facebook and Instagram.

> **Note:** This system uses **programmatic graphic design** (Pillow) for image creation, **not AI/LLM models**. Post body text is rendered via Jinja2 templating.

---

## Features

- **Google Business Profile Automation** — Schedule and auto-publish posts to GBP with offers, events, and standard updates
- **Multi-Outlet Management** — Organize outlets under companies; manage each outlet's posting schedule, templates, and branding
- **Post Templates** — Jinja2-based templating with preset styles (`default`, `offer_focused`, `event_style`, `short_simple`) and custom CTA types
- **Image Generation** — Auto-generates 720x720 promotional images with price, discount badge, date header, gradient overlays, and optional logo compositing
- **Cross-Platform Posting** — Publish to Facebook Page feed and Instagram Business in addition to GBP
- **Review Management** — Import GBP reviews, draft replies
- **Analytics Dashboard** — View post history, today's stats, and monthly calendar
- **APScheduler Integration** — Cron-based daily posting at configurable times with batched processing (5 posts, 30s delay between batches)
- **Google OAuth 2.0** — Secure token-based authentication with auto-refresh
- **Docker Support** — Ready-to-deploy Dockerfile and docker-compose.yml

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI (Python 3.12+) |
| ORM | SQLAlchemy 2.0 (async) |
| Database | SQLite via aiosqlite |
| Templates | Jinja2 (HTML + post body templates) |
| Scheduler | APScheduler (AsyncIOScheduler) |
| Image Processing | Pillow |
| HTTP Client | httpx |
| Auth | Google OAuth 2.0 |
| Build | PyInstaller (standalone .exe) |
| Deployment | Docker / Docker Compose |

---

## Quick Start

### 1. Clone & Configure

```bash
git clone https://github.com/Sushmitagupta1/Auto-Google-Business-Profile-social-media-post-creations-.git
cd Auto-Google-Business-Profile-social-media-post-creations-
```

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required configuration in `.env`:

| Variable | Description |
|----------|-------------|
| `GOOGLE_CLIENT_ID` | OAuth 2.0 Client ID from Google Cloud Console |
| `GOOGLE_CLIENT_SECRET` | OAuth 2.0 Client Secret |
| `GOOGLE_REDIRECT_URI` | Must be `http://localhost:8000/auth/callback` |
| `DEFAULT_POST_TIME` | Daily auto-post time in HH:MM format (default: `09:00`) |

### 2. Google Cloud Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project → Enable **My Business API** and **Business Profile Performance API**
3. Go to **APIs & Services → Credentials** → Create **OAuth 2.0 Client ID**
4. Application type: **Web application**
5. Add redirect URI: `http://localhost:8000/auth/callback`
6. Copy the Client ID and Client Secret into your `.env`

### 3. Install & Run

**Option A — Direct Python:**
```bash
pip install -r requirements.txt
python run.py
```
Opens at [http://localhost:8000](http://localhost:8000)

**Option B — Docker:**
```bash
docker compose up -d
```

**Option C — Standalone .exe (Windows):**
```bash
build_app.bat
```
Then run `dist\GBP Auto Poster\GBP Auto Poster.exe`

---

## Usage Guide

### 1. Create a Company
From the dashboard, click **Add Company** to group your business outlets.

### 2. Add an Outlet
Under a company, create an outlet with its name, timezone, accent color, and default post time.

### 3. Connect Google Account
Navigate to the outlet detail page and click **Connect Google** to initiate OAuth. Grant access to your Google Business Profile.

### 4. Create Templates (Optional)
Set up post body templates using Jinja2 syntax. Available variables: `outlet_name`, `title`, `description`, `price`, `original_price`, `discount_pct`, `day_name`, `date`.

Four built-in presets: `default`, `offer_focused`, `event_style`, `short_simple`.

### 5. Schedule a Post
Create a **Daily Special** with title, description, price, and post date. Optionally upload a source image to use as the background.

### 6. Auto-Posting
The scheduler runs daily at the configured `DEFAULT_POST_TIME` (default 09:00). It processes all pending specials for that day in batches of 5 with 30-second intervals. You can also manually trigger posts via the **Post Now** button.

### 7. Cross-Platform Posting
Connect Facebook Page and Instagram Business IDs in the outlet settings to enable cross-posting alongside GBP.

---

## API Endpoints

### Dashboard & Management
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Main dashboard with analytics |
| POST | `/companies/new` | Create company |
| POST | `/companies/{id}/edit` | Rename company |
| POST | `/companies/{id}/delete` | Delete company and outlets |

### Outlets
| Method | Path | Description |
|--------|------|-------------|
| GET | `/outlets/` | List all outlets |
| GET | `/outlets/new` | Create outlet form |
| POST | `/outlets/new` | Create outlet |
| GET | `/outlets/{id}` | Outlet detail page |
| POST | `/outlets/{id}/edit` | Update outlet |
| POST | `/outlets/{id}/post-now` | Quick-create and post |
| POST | `/outlets/{id}/post-existing/{sid}` | Re-post existing special |
| POST | `/outlets/{id}/import-gbp` | Import GBP data |

### Posts & Logs
| Method | Path | Description |
|--------|------|-------------|
| GET | `/outlets/{id}/specials` | List specials |
| GET | `/outlets/{id}/specials/new` | Create special form |
| POST | `/outlets/{id}/specials/new` | Create special |
| POST | `/outlets/{id}/specials/{sid}/upload-image` | Upload source image |
| POST | `/outlets/{id}/specials/{sid}/post` | Manually trigger post |
| GET | `/logs` | View post logs |

### Templates
| Method | Path | Description |
|--------|------|-------------|
| GET | `/outlets/{id}/templates` | List templates |
| GET | `/outlets/{id}/templates/new` | Create template form |
| POST | `/outlets/{id}/templates/new` | Create template |
| POST | `/templates/{id}/edit` | Update template |
| POST | `/templates/{id}/delete` | Delete template |

### Authentication
| Method | Path | Description |
|--------|------|-------------|
| GET | `/auth/google/{outlet_id}` | Initiate Google OAuth |
| GET | `/auth/callback` | OAuth callback |

---

## Database Models

| Model | Key Fields |
|-------|-----------|
| **Company** | `id`, `name`, outlets (1:M) |
| **Outlet** | `id`, `name`, `google_location_id`, `accent_color`, `post_time`, `timezone`, `is_active` |
| **GoogleAccount** | `id`, `email`, `oauth_token_json` |
| **Template** | `id`, `name`, `body_template` (Jinja2), `cta_type`, `topic_type` |
| **DailySpecial** | `id`, `title`, `description`, `price`, `original_price`, `post_date`, `status` |
| **PostLog** | `id`, `status`, `gbp_response`, `error_message` |
| **Review** | `id`, `reviewer_name`, `star_rating`, `comment`, `reply_draft` |

---

## Project Structure

```
app/
├── main.py                 # FastAPI app, lifespan, scheduler init
├── config.py               # Pydantic settings from .env
├── database/
│   ├── session.py          # Async SQLAlchemy engine
│   └── models.py           # All ORM models
├── routes/
│   ├── auth_routes.py      # Google OAuth flow
│   ├── dashboard.py        # Dashboard & CRUD
│   ├── outlets.py          # Outlet management
│   ├── posts.py            # Specials & logs
│   └── templates.py        # Template CRUD
├── services/
│   ├── company_service.py  # Company CRUD
│   ├── outlet_service.py   # Outlet CRUD
│   ├── template_service.py # Jinja2 body rendering
│   ├── image_service.py    # Pillow image generation
│   ├── gbp_service.py      # GBP API integration
│   ├── social_service.py   # Facebook/Instagram API
│   └── post_service.py     # Posting pipeline
├── scheduler/
│   └── jobs.py             # Daily cron job
├── schemas/
│   └── schemas.py          # Pydantic schemas
└── templates/              # Jinja2 HTML pages
```

---

## Building from Source

### Windows Executable
Run `build_app.bat` — it installs PyInstaller and packages the app into `dist\GBP Auto Poster\`. The standalone `.exe` can run on any Windows PC without Python installed.

> **Important:** Set Google OAuth credentials in `.env` **before** building.

### Docker Image
```bash
docker build -t gbp-auto-poster .
docker run -p 8000:8000 -v ./.env:/app/.env gbp-auto-poster
```

---

## License

MIT
