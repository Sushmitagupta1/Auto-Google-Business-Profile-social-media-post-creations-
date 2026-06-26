import json
from typing import Optional

import httpx
from app.config import settings


GBP_BASE = "https://mybusiness.googleapis.com/v4"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"

SCOPES = [
    "https://www.googleapis.com/auth/business.manage",
]


def build_oauth_url(state: str) -> str:
    if not settings.google_client_id or settings.google_client_id.startswith("your-client-id"):
        raise ValueError("GOOGLE_CLIENT_ID is not configured in .env")
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{OAUTH_AUTH_URL}?{query}"


async def exchange_code_for_token(code: str) -> Optional[dict]:
    data = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "grant_type": "authorization_code",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(OAUTH_TOKEN_URL, data=data)
    if resp.status_code == 200:
        return resp.json()
    return None


async def refresh_token(refresh_token_str: str, client_id: str = None, client_secret: str = None) -> Optional[dict]:
    data = {
        "client_id": client_id or settings.google_client_id,
        "client_secret": client_secret or settings.google_client_secret,
        "refresh_token": refresh_token_str,
        "grant_type": "refresh_token",
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(OAUTH_TOKEN_URL, data=data)
    if resp.status_code == 200:
        return resp.json()
    return None


async def get_location_name(location_id: str, access_token: str) -> Optional[str]:
    url = f"{GBP_BASE}/{location_id}"
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers=headers)
    if resp.status_code == 200:
        data = resp.json()
        return data.get("locationName") or data.get("businessName")
    return None


async def create_local_post(
    location_id: str,
    access_token: str,
    summary: str,
    topic_type: str = "STANDARD",
    cta_type: Optional[str] = None,
    cta_url: Optional[str] = None,
    media_key: Optional[str] = None,
    offer_coupon_code: Optional[str] = None,
    offer_redeem_url: Optional[str] = None,
    offer_terms: Optional[str] = None,
    event_title: Optional[str] = None,
    event_start: Optional[str] = None,
    event_end: Optional[str] = None,
) -> Optional[dict]:
    url = f"{GBP_BASE}/{location_id}/localPosts"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "languageCode": "en-US",
        "summary": summary,
        "topicType": topic_type,
    }

    if media_key:
        payload["media"] = [{"mediaKey": media_key}]

    if cta_type:
        payload["callToAction"] = {
            "actionType": cta_type,
            "url": cta_url or "",
        }

    if topic_type == "OFFER":
        offer_data = {}
        if offer_coupon_code:
            offer_data["couponCode"] = offer_coupon_code
        if offer_redeem_url:
            offer_data["redeemOnlineUrl"] = offer_redeem_url
        if offer_terms:
            offer_data["termsConditions"] = offer_terms
        if offer_data:
            payload["offer"] = offer_data

    if topic_type == "EVENT":
        if event_title and event_start:
            payload["event"] = {
                "title": event_title,
                "schedule": {
                    "startDate": event_start[:10],
                    "endDate": (event_end or event_start)[:10],
                },
            }

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)

    if resp.status_code == 200:
        return resp.json()
    else:
        return {"error": resp.status_code, "detail": resp.text}


async def upload_media(
    location_id: str,
    access_token: str,
    image_path: str,
    category: str = "ADDITIONAL",
) -> Optional[str]:
    import base64

    with open(image_path, "rb") as f:
        image_bytes = f.read()

    url = f"{GBP_BASE}/{location_id}/media"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "mediaFormat": "PHOTO",
        "sourceUrl": f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode()}",
        "category": {"displayCategory": category},
    }

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)

    if resp.status_code == 200:
        data = resp.json()
        return data.get("name")
    return None


async def get_valid_token(account) -> Optional[str]:
    """account can be a GoogleAccount model instance or an Outlet (for backward compat)."""
    if hasattr(account, "get_oauth_token"):
        token_data = account.get_oauth_token()
    elif hasattr(account, "google_account") and account.google_account:
        token_data = account.google_account.get_oauth_token()
    else:
        return None

    if not token_data:
        return None

    access_token = token_data.get("access_token")
    refresh_token_str = token_data.get("refresh_token")

    if not access_token:
        return None

    if not refresh_token_str:
        return access_token

    refreshed = await refresh_token(refresh_token_str)
    if refreshed and "access_token" in refreshed:
        new_token = {**token_data, **refreshed}
        if hasattr(account, "set_oauth_token"):
            account.set_oauth_token(new_token)
        elif hasattr(account, "google_account") and account.google_account:
            account.google_account.set_oauth_token(new_token)
        return refreshed["access_token"]

    return access_token


async def fetch_analytics(access_token: str, location_id: str, days: int = 7) -> dict:
    perf_base = "https://businessprofileperformance.googleapis.com/v1"
    url = f"{perf_base}/{location_id}:fetchDailyMetricsTimeSeries"
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}

    from datetime import date, timedelta
    end = date.today()
    start = end - timedelta(days=days)

    payload = {
        "dailyMetrics": [
            "BUSINESS_IMPRESSIONS",
            "WEBSITE_CLICKS",
            "CALL_CLICKS",
            "DIRECTION_REQUESTS",
        ],
        "dailyRange": {
            "startDate": {"year": start.year, "month": start.month, "day": start.day},
            "endDate": {"year": end.year, "month": end.month, "day": end.day},
        },
    }

    defaults = {"views": 0, "website_clicks": 0, "call_clicks": 0, "direction_requests": 0}

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)

    if resp.status_code != 200:
        return defaults

    data = resp.json()
    time_series = data.get("timeSeries", {}).get("timeSeriesRows", [])

    result = {"views": 0, "website_clicks": 0, "call_clicks": 0, "direction_requests": 0}

    for row in time_series:
        for metric in row.get("values", []):
            metric_type = metric.get("metric", "").split("/")[-1]
            value = metric.get("totalValue", {}).get("value", "0")
            try:
                val = int(float(value))
            except (ValueError, TypeError):
                val = 0
            if metric_type == "BUSINESS_IMPRESSIONS":
                result["views"] += val
            elif metric_type == "WEBSITE_CLICKS":
                result["website_clicks"] += val
            elif metric_type == "CALL_CLICKS":
                result["call_clicks"] += val
            elif metric_type == "DIRECTION_REQUESTS":
                result["direction_requests"] += val

    return result


async def fetch_reviews(access_token: str, location_id: str) -> list:
    url = f"{GBP_BASE}/{location_id}/reviews"
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers=headers)
    if resp.status_code != 200:
        return []
    data = resp.json()
    reviews = []
    for r in data.get("reviews", []):
        profile = r.get("reviewer", {}).get("profilePhoto", "")
        reviews.append({
            "name": r.get("reviewer", {}).get("displayName", "Anonymous"),
            "rating": r.get("starRating", "").split("/")[-1] or "0",
            "comment": r.get("comment", ""),
            "createTime": r.get("createTime", ""),
            "reviewId": r.get("reviewId", ""),
        })
    return reviews


async def fetch_local_posts(access_token: str, location_id: str) -> list:
    url = f"{GBP_BASE}/{location_id}/localPosts"
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, headers=headers)
    if resp.status_code != 200:
        return []
    data = resp.json()
    posts = []
    for p in data.get("localPosts", []):
        summary = p.get("summary", "")
        posts.append({
            "name": p.get("name", ""),
            "summary": summary[:200] if summary else "",
            "topicType": p.get("topicType", "STANDARD"),
            "createTime": p.get("createTime", ""),
            "languageCode": p.get("languageCode", ""),
        })
    return posts
