# Pickle Physics — official site

Static site for **Pickle Physics**, the physics-simulation short channel
(YouTube / TikTok / Instagram) — usually daily 18:00 JST (any skipped day is
reported the next day). Live at **https://pickle.tkit.fyi/**.

Dark-lab neon look, no framework, no build step on the host: Cloudflare Pages
serves this repository's root as-is.

## What is here

```
index.html                  generated — do not hand-edit
404.html                    not-found page
robots.txt  sitemap.xml     SEO (sitemap is generated)
data/site.json              SINGLE SOURCE OF TRUTH (matches, fighters, champion)
templates/index.template.html   HTML shell with {{TOKENS}}
scripts/build.py            data/site.json -> index.html + sitemap.xml + manifest
scripts/make_assets.py      one-off icons / OGP card / thumbnail crops
assets/css/style.css        all styling
assets/js/app.js            hero arena animation, countdown, match filter
assets/img/                 icon set, OG image (1200x630), match thumbnails
assets/fonts/               self-hosted Space Grotesk (latin, variable)
```

## Updating after a new match (the daily loop)

1. Open `data/site.json`.
2. Prepend the new match to `matches` (newest first):

   ```json
   {
     "id": 4, "day": 4, "date": "2026-12-10",
     "title": "Match title",
     "winner": "gold",
     "result": null,
     "badges": ["New champion"],
     "note": "One line on the arena / rule.",
     "thumb": "assets/img/thumbs/day4.jpg",
     "links": { "youtube": "https://youtube.com/shorts/…", "tiktok": null, "instagram": null }
   }
   ```

3. Update `fighters` win counts and `days`, and `champion` if the crown moved.
4. Bump `site.updated` to the release date.
5. Optional: drop the video thumbnail into
   `assets/img/thumbs/` as a 9:16 540×960 JPEG
   (`python3 scripts/make_assets.py` crops `day1..day3` from 1280×720 sources).
6. Rebuild and publish:

   ```sh
   python3 scripts/build.py
   git add -A && git commit -m "Day 4: <title>" && git push
   ```

Cloudflare Pages redeploys `main` automatically. Nothing else to touch.

If a platform has no link for a match, leave it `null` — the button is skipped.

## Notes

- Everything on the page is rendered into `index.html`, so crawlers and
  no-JavaScript readers still get the full match archive.
- Colors: BLUE `#00e5ff`, VIOLET `#b388ff`, GOLD `#ffd600`, MINT `#00ffa3`, CYAN `#18e0ff`
  on `#070913`.
- Privacy: the site is published under the channel name **Pickle Physics**
  only. Keep personal details out of this repository.
