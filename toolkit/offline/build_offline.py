"""Build offline PWA shell + print packet from dated card text.

No network at runtime. The stale warning is baked into every page:
offline copies age, so review-by travels with the content.
"""
from __future__ import annotations

import html
import json
from datetime import date

MANIFEST = {
    "name": "WSTARC deadline cards", "short_name": "WSTARC",
    "start_url": ".", "display": "standalone",
    "background_color": "#fdfdf8", "theme_color": "#14508c",
    "description": "Free Oregon deadline cards. Not legal advice.",
}

SERVICE_WORKER = """const CACHE='wstarc-cards-v1';
const ASSETS=['./','./index.html','./manifest.webmanifest'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS))));
self.addEventListener('fetch',e=>e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request))));
"""


def build_html(cards: list[dict], review_by: str, today: date | None = None) -> str:
    today = today or date.today()
    expired = date.fromisoformat(review_by) < today
    banner = ("EXPIRED: re-verify deadlines, amounts, and phones before relying."
              if expired else f"Review by {review_by}: re-verify after that date.")
    sections = "\n".join(
        f'<section aria-labelledby="card-{i}"><h2 id="card-{i}">'
        f'{html.escape(c["title"])}</h2><pre>{html.escape(c["body"])}</pre></section>'
        for i, c in enumerate(cards))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WSTARC deadline cards (offline)</title>
<link rel="manifest" href="manifest.webmanifest">
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:auto;padding:1rem;line-height:1.55}}
pre{{white-space:pre-wrap;font:inherit}}.warn{{background:#fff3cd;padding:1rem}}
@media print{{body{{max-width:none}}section{{break-inside:avoid}}a{{color:#000}}}}
@media (prefers-color-scheme:dark){{body{{background:#101820;color:#eef3f7}}.warn{{background:#3a2f10}}}}
</style></head><body><main>
<h1>WSTARC deadline cards</h1>
<p class="warn">{html.escape(banner)} Emergency: call 911.
General information, not legal advice.</p>
{sections}
</main><script>if('serviceWorker' in navigator){{navigator.serviceWorker.register('sw.js');}}</script>
</body></html>
"""


def build_packet(cards: list[dict], review_by: str,
                 today: date | None = None) -> dict[str, str]:
    return {"index.html": build_html(cards, review_by, today),
            "manifest.webmanifest": json.dumps(MANIFEST, indent=2) + "\n",
            "sw.js": SERVICE_WORKER}
