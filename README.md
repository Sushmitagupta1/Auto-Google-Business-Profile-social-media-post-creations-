# GBP Auto Poster

Automate Google Business Profile posts with scheduled content publishing, multi-outlet management, and AI-powered post generation.

## Features

- Schedule and auto-post to Google Business Profiles
- Manage multiple business outlets
- Draft, edit, and preview posts before publishing
- AI-generated post content and images
- Post analytics and history logs
- Docker support

## Setup

1. Copy `.env.example` to `.env` and fill in your Google OAuth credentials.
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python run.py` (opens at http://localhost:8000)

## Tech

FastAPI, SQLite, APScheduler, Google My Business API, Pillow, Docker.
