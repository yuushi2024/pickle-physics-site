#!/usr/bin/env python3
"""Render the Pickle Physics site from data/site.json.

Usage:
    python3 scripts/build.py

Reads:  data/site.json, templates/index.template.html
Writes: index.html, sitemap.xml, assets/site.webmanifest

Daily update = edit data/site.json (append the new match, update wins and
the champion), run this script, commit and push. Cloudflare Pages picks up
the push and republishes the site; no build step runs on Pages.
"""

from __future__ import annotations

import hashlib
import html
import json
import pathlib
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_URL = "https://pickle.tkit.fyi/"
OG_IMAGE = SITE_URL + "assets/img/og-pickle-physics.png"

MONTHS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def nice_date(iso: str) -> str:
    y, m, d = (int(part) for part in iso.split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"


def next_drop(data: dict) -> dict:
    """Next scheduled drop (Match N, date, 18:00 JST) from site.json or derived."""
    nd = data["site"].get("nextDrop")
    if nd:
        mid, dstr, t = nd["match"], nd["date"], nd.get("timeJst", "18:00")
    else:
        latest = sorted(data["matches"], key=lambda m: -m["id"])[0]
        y, mo, dd = (int(x) for x in latest["date"].split("-"))
        ndate = date(y, mo, dd) + timedelta(days=1)
        mid, dstr, t = latest["id"] + 1, ndate.isoformat(), "18:00"
    return {
        "id": mid,
        "date": dstr,
        "time": t,
        "full": f"Match {mid} · {nice_date(dstr)} · {t} JST",
        "short": f"Match {mid}",
    }


def load() -> dict:
    with (ROOT / "data" / "site.json").open(encoding="utf-8") as fh:
        return json.load(fh)


def color_of(data: dict, fighter_id: str) -> str:
    for fighter in data["fighters"]:
        if fighter["id"] == fighter_id:
            return fighter["color"]
    return "#00e5ff"


def name_of(data: dict, fighter_id: str) -> str:
    for fighter in data["fighters"]:
        if fighter["id"] == fighter_id:
            return fighter["name"]
    return fighter_id.upper()


def sorted_fighters(data: dict) -> list:
    order = {f["id"]: i for i, f in enumerate(data["fighters"])}
    return sorted(
        data["fighters"],
        key=lambda f: (-f["wins"], order[f["id"]]),
    )


def render_standings(data: dict) -> str:
    champion = data["champion"]["fighter"]
    top = max((f["wins"] for f in data["fighters"]), default=0) or 1
    rows = []
    for fighter in sorted_fighters(data):
        pct = round(fighter["wins"] / top * 100)
        crown = (
            '<span class="row__crown" aria-label="current champion">👑</span>'
            if fighter["id"] == champion
            else ""
        )
        wins = fighter["wins"]
        days = " · ".join(f"Day {d}" for d in fighter["days"]) or "No wins yet"
        rows.append(
            f"""        <div class="row" role="row" style="--c:{fighter['color']}">
          <span class="row__dot" aria-hidden="true"></span>
          <span class="row__id"><span class="row__name" role="cell">{esc(fighter['name'])}{crown}</span><span class="row__days">{esc(days)}</span></span>
          <span class="row__bar" aria-hidden="true"><i style="--w:{pct}%"></i></span>
          <span class="row__score" role="cell">{wins}<span> win{'s' if wins != 1 else ''}</span></span>
        </div>"""
        )
    return "\n".join(rows)


def render_match_card(data: dict, match: dict) -> str:
    champion = data["champion"]["fighter"]
    winner_id = match["winner"]
    color = color_of(data, winner_id)
    winner_name = name_of(data, winner_id)
    title = match["title"]
    youtube = (match.get("links") or {}).get("youtube") or ""
    others = [
        ("tiktok", "i-tiktok", "TikTok", "tt"),
        ("instagram", "i-ig", "Instagram", "ig"),
    ]

    pills = [
        f'<span class="pill">Winner · {esc(winner_name)}</span>'
    ]
    if match.get("result"):
        pills.append(
            f'<span class="pill pill--time">{esc(match["result"])}</span>'
        )
    for badge in match.get("badges") or []:
        label = badge
        if badge.lower() == "new champion":
            label = "👑 New champion"
        elif badge.lower() == "champion defended":
            label = "👑 Champion defended"
        pills.append(
            '<span class="pill pill--time">' + esc(label) + "</span>"
        )

    links = []
    if youtube:
        links.append(
            f'<a class="platform platform--yt" href="{esc(youtube)}" target="_blank" '
            f'rel="noopener"><svg aria-hidden="true"><use href="#i-yt"></use></svg>YouTube</a>'
        )
    for key, icon, label, modifier in others:
        url = (match.get("links") or {}).get(key)
        if url:
            links.append(
                f'<a class="platform platform--{modifier}" href="{esc(url)}" target="_blank" '
                f'rel="noopener"><svg aria-hidden="true"><use href="#{icon}"></use></svg>{label}</a>'
            )

    badge_text = f"Match {match['id']:02d}"
    play_href = youtube or next(
        (v for v in (match.get("links") or {}).values() if v), SITE_URL
    )

    return f"""      <article class="match" id="match-{match['id']}" data-winner="{esc(winner_id)}" style="--c:{color}">
        <div class="match__media">
          <img src="/{esc(match['thumb'])}" alt="Pickle Physics Match {match['id']} — {esc(title)} thumbnail" width="540" height="960" loading="lazy" decoding="async">
          <span class="match__badge{' match__badge--crown' if winner_id == champion else ''}">{esc(badge_text)}</span>
          <a class="match__play" href="{esc(play_href)}" target="_blank" rel="noopener" aria-label="Watch Match {match['id']} — {esc(title)}">
            <span><svg aria-hidden="true"><use href="#i-play"></use></svg></span>
          </a>
        </div>
        <div class="match__body">
          <p class="match__top"><span class="match__day">Day {match['day']}</span> · <time datetime="{esc(match['date'])}">{esc(nice_date(match['date']))}</time> · {esc(badge_text)}</p>
          <h3 class="match__title">{esc(title)}</h3>
          <p class="match__note">{esc(match.get('note', ''))}</p>
          <div class="match__result">
            {' '.join(pills)}
          </div>
          <div class="match__links">
            {' '.join(links)}
          </div>
        </div>
      </article>"""


def render_fighters(data: dict) -> str:
    champion = data["champion"]["fighter"]
    cards = []
    for fighter in sorted_fighters(data):
        if fighter["id"] == champion:
            tag = "👑 Champion"
        elif fighter["wins"] > 0:
            tag = "Former champion"
        else:
            tag = "Waiting for a win"
        days = ", ".join(f"Day {d}" for d in fighter["days"]) or "—"
        cards.append(
            f"""      <article class="fighter" style="--c:{fighter['color']}">
        <span class="fighter__orb" aria-hidden="true"></span>
        <h3 class="fighter__name">{esc(fighter['name'])}</h3>
        <div class="fighter__stats">
          <span><b>{fighter['wins']}</b>Wins</span>
          <span><b>{esc(days)}</b>Won on</span>
        </div>
        <span class="fighter__tag">{esc(tag)}</span>
      </article>"""
        )
    return "\n".join(cards)


def render_ticker(data: dict) -> str:
    items = []
    latest = data["matches"][0]
    items.append(
        f"Match {latest['id']:02d} · {name_of(data, latest['winner'])} wins"
        + (f" in {latest['result']}" if latest.get("result") else "")
    )
    items.append(f"👑 Champion · {name_of(data, data['champion']['fighter'])}")
    items.append("New match usually daily · 18:00 JST")
    for fighter in sorted_fighters(data):
        if fighter["wins"]:
            items.append(f"{fighter['name']} · {fighter['wins']} win{'s' if fighter['wins'] != 1 else ''}")
    items.append("Predictions in the comments")
    items.append("Vertical · physics only · no cuts")

    half = "".join(f"<span>{esc(item)}</span>" for item in items)
    return f'<span aria-hidden="true">{half}</span><span aria-hidden="true">{half}</span>'


def render_jsonld(data: dict) -> str:
    graph = [
        {
            "@type": "WebSite",
            "@id": SITE_URL + "#website",
            "url": SITE_URL,
            "name": "Pickle Physics",
            "description": "Short-form physics simulation battles, usually daily. Four neon spheres, one arena, a new match usually every day at 18:00 JST (any skipped day is reported the next day).",
            "inLanguage": ["en", "ja"],
            "publisher": {"@id": SITE_URL + "#organization"},
        },
        {
            "@type": "Organization",
            "@id": SITE_URL + "#organization",
            "name": "Pickle Physics",
            "url": SITE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": SITE_URL + "assets/img/icon-512.png",
                "width": 512,
                "height": 512,
            },
            "sameAs": [
                data["channels"]["youtube"],
                data["channels"]["tiktok"],
                data["channels"]["instagram"],
            ],
        },
        {
            "@type": "ItemList",
            "name": "Pickle Physics match archive",
            "itemListOrder": "https://schema.org/ItemListOrderDescending",
            "numberOfItems": len(data["matches"]),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "item": {
                        "@type": "CreativeWork",
                        "name": f"Match {m['id']:02d} — {m['title']}",
                        "url": (m.get("links") or {}).get("youtube") or SITE_URL,
                        "datePublished": m["date"],
                    },
                }
                for i, m in enumerate(sorted(data["matches"], key=lambda x: -x["id"]))
            ],
        },
    ]
    payload = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(payload, ensure_ascii=False, indent=2)


def asset_version() -> str:
    """Short hash of css+js so a deploy never serves a stale stylesheet."""
    digest = hashlib.sha1()
    for rel in ("assets/css/style.css", "assets/js/app.js"):
        digest.update((ROOT / rel).read_bytes())
    return digest.hexdigest()[:8]


def build_html(data: dict) -> str:
    template = (ROOT / "templates" / "index.template.html").read_text(encoding="utf-8")
    matches = sorted(data["matches"], key=lambda m: -m["id"])
    latest = matches[0]
    champion = data["champion"]
    champion_name = name_of(data, champion["fighter"])
    champion_wins = next(
        f["wins"] for f in data["fighters"] if f["id"] == champion["fighter"]
    )

    card_html = "\n".join(render_match_card(data, m) for m in matches)
    nd = next_drop(data)
    roster = " · ".join(f["name"] for f in data["fighters"])

    tokens = {
        "{{JSONLD}}": render_jsonld(data),
        "{{MATCH_COUNT}}": str(len(data["matches"])),
        "{{LATEST_MATCH_URL}}": (latest.get("links") or {}).get("youtube", SITE_URL),
        "{{LATEST_MATCH_LABEL}}": f"Match {latest['id']}",
        "{{CHAMPION_NAME}}": esc(champion_name),
        "{{CHAMPION_COLOR}}": esc(color_of(data, champion["fighter"])),
        "{{NEXT_DROP_FULL}}": esc(nd["full"]),
        "{{NEXT_DROP_SHORT}}": esc(nd["short"]),
        "{{NEXT_DROP_TIME}}": esc(nd["time"]),
        "{{ROSTER}}": esc(roster),
        "{{CHAMPION_NOTE}}": esc(champion["note"]),
        "{{CHAMPION_WINS}}": str(champion_wins),
        "{{CHAMPION_WINS_S}}": "" if champion_wins == 1 else "s",
        "{{CHAMPION_SINCE}}": esc(champion["since"]),
        "{{STANDINGS_ROWS}}": render_standings(data),
        "{{MATCH_CARDS}}": card_html,
        "{{FIGHTER_CARDS}}": render_fighters(data),
        "{{TICKER_ITEMS}}": render_ticker(data),
        "{{UPDATED}}": esc(nice_date(data["site"]["updated"])),
        "{{CHANNEL_YOUTUBE}}": esc(data["channels"]["youtube"]),
        "{{CHANNEL_TIKTOK}}": esc(data["channels"]["tiktok"]),
        "{{CHANNEL_INSTAGRAM}}": esc(data["channels"]["instagram"]),
        "{{ASSET_V}}": asset_version(),
    }

    out = template
    for key, value in tokens.items():
        out = out.replace(key, value)

    leftovers = [t for t in ("{{", "}}") if t in out]
    if leftovers:
        raise SystemExit("Unreplaced template tokens remain in index.html")
    return out


def build_sitemap(data: dict) -> str:
    lastmod = data["site"]["updated"] or date.today().isoformat()
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""


def build_manifest() -> dict:
    return {
        "name": "Pickle Physics",
        "short_name": "PicklePhysics",
        "description": "Physics simulation battles — a new match usually daily at 18:00 JST (any skip reported next day).",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#070913",
        "theme_color": "#070913",
        "icons": [
            {"src": "/assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }


def main() -> None:
    data = load()
    (ROOT / "index.html").write_text(build_html(data), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(build_sitemap(data), encoding="utf-8")
    (ROOT / "assets" / "site.webmanifest").write_text(
        json.dumps(build_manifest(), indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"built index.html, sitemap.xml, assets/site.webmanifest "
        f"({len(data['matches'])} matches, champion {data['champion']['fighter']})"
    )


if __name__ == "__main__":
    main()
