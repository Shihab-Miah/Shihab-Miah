#!/usr/bin/env python3
"""Generate an obsidian-sage GitHub stats & languages SVG card using real API data."""
import html
import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GH_USER", "Shihab-Miah")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
OUT_PATH = os.environ.get("OUT_PATH", "stats.svg")

LANG_COLORS = {
    "Python": "#86A873",
    "Kotlin": "#A78BFA",
    "TypeScript": "#60A5FA",
    "JavaScript": "#FBBF24",
    "HTML": "#F87171",
    "CSS": "#38BDF8",
    "Shell": "#34D399",
}

def api_get(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "shihab-stats-svg"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    own_repos = [r for r in repos if not r.get("fork") and not r.get("private")]

    total_stars = sum(r.get("stargazer_count", r.get("stargazers_count", 0)) for r in own_repos)
    total_forks = sum(r.get("forks_count", 0) for r in own_repos)
    followers = user.get("followers", 0)
    public_repos = len(own_repos)

    # Fetch merged PR count via search API
    try:
        pr_res = api_get(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr+is:merged")
        merged_prs = pr_res.get("total_count", 0)
    except Exception:
        merged_prs = 0

    # Aggregate language bytes across non-fork public repos
    lang_bytes = {}
    for r in own_repos:
        if r["name"] == USERNAME:
            continue
        try:
            langs = api_get(r["languages_url"])
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            pass

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]

    # Build stacked progress bar + legend rows
    bar_x, bar_y, bar_w, bar_h = 26, 152, 428, 11
    seg_svg = []
    cur_x = bar_x
    for idx, (lang, b) in enumerate(top_langs):
        pct = b / total_bytes
        seg_w = max(4.0, bar_w * pct) if idx < len(top_langs) - 1 else max(0.0, (bar_x + bar_w) - cur_x)
        color = LANG_COLORS.get(lang, "#94A39D")
        seg_svg.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{color}"/>')
        cur_x += seg_w

    legend_svg = []
    for i, (lang, b) in enumerate(top_langs):
        col = i % 3
        row = i // 3
        lx = 26 + col * 148
        ly = 182 + row * 22
        pct = (b / total_bytes) * 100
        color = LANG_COLORS.get(lang, "#94A39D")
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 15}" y="{ly}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11.5" fill="#DCE6DC">'
            f'{html.escape(lang)} <tspan fill="#8FA395">{pct:.1f}%</tspan></text>'
        )

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="222" viewBox="0 0 480 222" role="img" aria-label="{USERNAME} GitHub Stats">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B1110"/>
      <stop offset="100%" stop-color="#131E1A"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5.5"/>
    </clipPath>
  </defs>
  <rect x="1" y="1" width="478" height="220" rx="12" fill="url(#bg)" stroke="#738E5E" stroke-opacity="0.7" stroke-width="1.5"/>
  <text x="26" y="34" font-family="ui-sans-serif,system-ui,-apple-system,sans-serif" font-size="15.5" font-weight="700" fill="#F4F7F4">{USERNAME}</text>
  <text x="454" y="34" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#9EC998">auto-updated · {updated}</text>

  <line x1="26" y1="48" x2="454" y2="48" stroke="#738E5E" stroke-opacity="0.28" stroke-width="1"/>

  <g font-family="ui-sans-serif,system-ui,-apple-system,sans-serif">
    <text x="26" y="82" font-size="23" font-weight="700" fill="#9EC998">{public_repos}</text>
    <text x="26" y="100" font-size="11" fill="#9EB0A3">Original Repos</text>

    <text x="142" y="82" font-size="23" font-weight="700" fill="#F4F7F4">{merged_prs}</text>
    <text x="142" y="100" font-size="11" fill="#9EB0A3">Merged PRs</text>

    <text x="258" y="82" font-size="23" font-weight="700" fill="#F4F7F4">{total_stars}</text>
    <text x="258" y="100" font-size="11" fill="#9EB0A3">Stars Earned</text>

    <text x="372" y="82" font-size="23" font-weight="700" fill="#F4F7F4">{total_forks + followers}</text>
    <text x="372" y="100" font-size="11" fill="#9EB0A3">Forks + Followers</text>
  </g>

  <text x="26" y="140" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11.5" font-weight="600" fill="#B8C8BC">Top Languages (public non-fork code)</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5.5" fill="#1C2923"/>
  <g clip-path="url(#barClip)">
    {"".join(seg_svg)}
  </g>
  {"".join(legend_svg)}
</svg>
'''
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {OUT_PATH}: repos={public_repos} prs={merged_prs} stars={total_stars} top={[(k, round(v/total_bytes*100,1)) for k,v in top_langs]}")

if __name__ == "__main__":
    main()
