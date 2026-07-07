"""YouTube-related tools for video analysis."""

from __future__ import annotations


def get_video_metadata(video_id: str) -> dict[str, str]:
    """
    Get basic metadata for a YouTube video.

    Uses simple HTTP fetch when possible; falls back to minimal metadata.
    """
    import httpx

    url = f"https://www.youtube.com/watch?v={video_id}"
    try:
        with httpx.Client(follow_redirects=True) as client:
            resp = client.get(url, timeout=10)
            title = f"YouTube video {video_id}"
            if resp.status_code == 200:
                # Naive title extraction from HTML (no full oEmbed)
                text = resp.text
                if "<title>" in text:
                    start = text.find("<title>") + 7
                    end = text.find("</title>", start)
                    if end > start:
                        raw = text[start:end]
                        if " - YouTube" in raw:
                            raw = raw.split(" - YouTube")[0]
                        title = raw.strip() or title
            return {"title": title, "url": url, "type": "youtube", "video_id": video_id}
    except Exception:
        return {"title": f"YouTube video {video_id}", "url": url, "type": "youtube", "video_id": video_id}
