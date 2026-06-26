import json
from typing import Optional

import httpx


FB_GRAPH_URL = "https://graph.facebook.com/v21.0"


async def post_to_facebook(page_id: str, page_token: str, message: str, image_path: Optional[str] = None) -> Optional[str]:
    if not page_id or not page_token:
        return None
    try:
        if image_path:
            import os
            url = f"{FB_GRAPH_URL}/{page_id}/photos"
            files = {"source": (os.path.basename(image_path), open(image_path, "rb"), "image/jpeg")}
            data = {"message": message[:63206], "access_token": page_token}
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, data=data, files=files)
            if resp.status_code == 200:
                return resp.json().get("id")
        else:
            url = f"{FB_GRAPH_URL}/{page_id}/feed"
            data = {"message": message[:63206], "access_token": page_token}
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, data=data)
            if resp.status_code == 200:
                return resp.json().get("id")
    except Exception:
        pass
    return None


async def post_to_instagram(ig_business_id: str, page_token: str, caption: str, image_path: Optional[str] = None) -> Optional[str]:
    if not ig_business_id or not page_token:
        return None
    try:
        if image_path:
            import os
            media_url = f"{FB_GRAPH_URL}/{ig_business_id}/media"
            with open(image_path, "rb") as f:
                import base64
                img_b64 = base64.b64encode(f.read()).decode()
            media_data = {
                "image_url": f"data:image/jpeg;base64,{img_b64}",
                "caption": caption[:2200],
                "access_token": page_token,
            }
            async with httpx.AsyncClient() as client:
                media_resp = await client.post(media_url, data=media_data)
            if media_resp.status_code != 200:
                return None
            creation_id = media_resp.json().get("id")
            if not creation_id:
                return None
            publish_url = f"{FB_GRAPH_URL}/{ig_business_id}/media_publish"
            pub_data = {"creation_id": creation_id, "access_token": page_token}
            async with httpx.AsyncClient() as client:
                pub_resp = await client.post(publish_url, data=pub_data)
            if pub_resp.status_code == 200:
                return pub_resp.json().get("id")
    except Exception:
        pass
    return None