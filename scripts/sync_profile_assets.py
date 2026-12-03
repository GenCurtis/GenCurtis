#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sync_profile_assets.py — Self-contained generator for `GenCurtis/GenCurtis` dark/light SVGs.

Can run:
1. Offline from a cached GraphQL snapshot (`--calendar-json ...`) + local silk-triangle avatar (`assets/avatar-github.jpg`);
2. Online inside GitHub Actions using `GH_TOKEN` (`read:user` PAT includes anonymized private repo contributions!).
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import urllib.request
import xml.etree.ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "assets"

PALETTES: Dict[str, Dict[str, Any]] = {
    "dark": {
        "canvas": "#121118",
        "lattice": "#1C1A27",
        "surface": "#1B1A24",
        "border": "#2F2D3D",
        "ink": "#F8FAFC",
        "muted": "#9492A6",
        "accent": "#A39BF8",
        "accent_ring": "#4A427A",
        "sage": "#5CC98A",
        "slate_blue": "#7AA8E8",
        "heat": ["#1E1C2A", "#383066", "#5B4EA8", "#8175DC", "#B5AEFC"],
    },
    "light": {
        "canvas": "#F7F6FB",
        "lattice": "#EAE8F4",
        "surface": "#FFFFFF",
        "border": "#DCD9EA",
        "ink": "#181722",
        "muted": "#66647A",
        "accent": "#5E50B4",
        "accent_ring": "#C4BEF0",
        "sage": "#278552",
        "slate_blue": "#3B66AD",
        "heat": ["#E9E6F4", "#CBC3F2", "#9F93E6", "#7667CD", "#4D3EA3"],
    },
}

DISPLAY = "'Barlow Semi Condensed', 'Bahnschrift', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
SANS = "'Barlow', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif"
MONO = "'Cascadia Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
LEVEL_IDX = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def encode_data_uri(img_path: Path) -> str:
    raw = img_path.read_bytes()
    mime = "image/jpeg" if raw.startswith(b"\xff\xd8\xff") else "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def fetch_live_calendar(login: str, token: str) -> Dict[str, Any]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "GenCurtis-Profile-Sync",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL returned errors: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def render_banner_svg(theme: str, avatar_uri: str) -> str:
    p = PALETTES[theme]
    glow_op = "0.20" if theme == "dark" else "0.10"
    lat_op = "0.58" if theme == "dark" else "0.42"
    grid_op = "0.55" if theme == "dark" else "0.65"
    core_ray = "#F8FAFC" if theme == "dark" else "#5E50B4"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 192" width="1200" height="192" role="img">
  <title>Yu-Chao (Curtis) Wang — Ph.D. Student in AI &amp; Computer Graphics at Purdue University</title>
  <desc>Personal header strip matching yuchao-wang.netlify.app with silk-triangle emblem and animated 3D tetrahedron double-refraction light dispersion.</desc>
  <defs>
    <clipPath id="bannerClip">
      <rect x="0" y="0" width="1200" height="192" rx="20" />
    </clipPath>
    <clipPath id="avatarClip">
      <circle cx="50" cy="52" r="42" />
    </clipPath>
    <pattern id="ycBannerLattice" width="34" height="34" patternUnits="userSpaceOnUse">
      <rect width="34" height="34" fill="{p['canvas']}" />
      <rect x="2" y="2" width="30" height="30" rx="10" fill="{p['lattice']}" fill-opacity="{lat_op}" />
    </pattern>
    <radialGradient id="violetGlow" cx="82%" cy="50%" r="36%">
      <stop offset="0%" stop-color="{p['accent']}" stop-opacity="{glow_op}" />
      <stop offset="100%" stop-color="{p['canvas']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="inBeam" gradientUnits="userSpaceOnUse" x1="784" y1="138" x2="926" y2="82">
      <stop offset="0%" stop-color="{p['accent']}" stop-opacity="0.05" />
      <stop offset="100%" stop-color="{core_ray}" stop-opacity="0.95" />
    </linearGradient>
    <linearGradient id="innerWedge" gradientUnits="userSpaceOnUse" x1="926" y1="82" x2="1001" y2="92">
      <stop offset="0%" stop-color="{core_ray}" stop-opacity="0.34" />
      <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0.16" />
    </linearGradient>
    <linearGradient id="raySage" gradientUnits="userSpaceOnUse" x1="995" y1="84" x2="1158" y2="92">
      <stop offset="0%" stop-color="{p['sage']}" stop-opacity="0.92" />
      <stop offset="100%" stop-color="{p['sage']}" stop-opacity="0.08" />
    </linearGradient>
    <linearGradient id="rayBlue" gradientUnits="userSpaceOnUse" x1="999" y1="92" x2="1162" y2="122">
      <stop offset="0%" stop-color="{p['slate_blue']}" stop-opacity="0.95" />
      <stop offset="100%" stop-color="{p['slate_blue']}" stop-opacity="0.08" />
    </linearGradient>
    <linearGradient id="rayViolet" gradientUnits="userSpaceOnUse" x1="1003" y1="100" x2="1152" y2="154">
      <stop offset="0%" stop-color="{p['accent']}" stop-opacity="0.98" />
      <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0.10" />
    </linearGradient>
  </defs>
  <style>
    .disp {{ font-family: {DISPLAY}; }}
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    @keyframes prismBreath {{ 0%, 100% {{ stroke-opacity: 0.42; }} 45% {{ stroke-opacity: 0.95; }} }}
    @keyframes facetShimmer {{ 0%, 100% {{ fill-opacity: 0.08; }} 45% {{ fill-opacity: 0.19; }} }}
    .prism-edge {{ animation: prismBreath 3.6s ease-in-out infinite; }}
    .prism-facet {{ animation: facetShimmer 3.6s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .prism-edge, .prism-facet {{ animation: none; }}
    }}
  </style>

  <g clip-path="url(#bannerClip)">
    <rect width="1200" height="192" fill="url(#ycBannerLattice)" />
    <rect width="1200" height="192" fill="url(#violetGlow)" />
    <rect x="1" y="1" width="1198" height="190" rx="19" fill="none" stroke="{p['border']}" stroke-width="1.6" />

    <g transform="translate(34, 44)">
      <circle cx="50" cy="52" r="47" fill="none" stroke="{p['accent']}" stroke-width="1.8" class="prism-edge" />
      <circle cx="50" cy="52" r="43" fill="{p['surface']}" stroke="{p['accent_ring']}" stroke-width="1.4" />
      <image href="{avatar_uri}" x="8" y="10" width="84" height="84" preserveAspectRatio="xMidYMid slice" clip-path="url(#avatarClip)" />
    </g>

    <g transform="translate(148, 40)">
      <text x="0" y="40" class="disp" font-size="42" font-weight="800" fill="{p['ink']}" letter-spacing="-0.6">Yu-Chao (Curtis) Wang</text>
      <text x="0" y="76" class="sans" font-size="21.5" font-weight="600" fill="{p['accent']}">Ph.D. Student in AI &amp; Computer Graphics · Purdue University</text>
      <text x="0" y="109" class="mono" font-size="18.6" font-weight="500" fill="{p['muted']}">Human-in-the-Loop AI · GPU Rendering · Agentic Systems</text>
    </g>

    <g>
      <g stroke="{p['border']}" stroke-width="1.1" stroke-opacity="{grid_op}">
        <line x1="852" y1="140" x2="1126" y2="140" />
        <line x1="822" y1="154" x2="1148" y2="154" />
        <line x1="798" y1="168" x2="1168" y2="168" />
        <line x1="884" y1="140" x2="832" y2="168" />
        <line x1="944" y1="140" x2="922" y2="168" />
        <line x1="1004" y1="140" x2="1014" y2="168" />
        <line x1="1064" y1="140" x2="1106" y2="168" />
      </g>
      <line x1="906" y1="128" x2="1028" y2="124" stroke="{p['muted']}" stroke-width="1.2" stroke-dasharray="4 4" stroke-opacity="0.52" />
      <line x1="784" y1="138" x2="926" y2="82" stroke="url(#inBeam)" stroke-width="2.5" stroke-linecap="round" />
      <polygon points="966,24 906,128 968,150" fill="{p['accent']}" fill-opacity="0.12" stroke="{p['accent']}" stroke-width="1.9" stroke-linejoin="round" class="prism-facet" />
      <polygon points="966,24 968,150 1028,124" fill="{p['slate_blue']}" fill-opacity="0.08" stroke="{p['slate_blue']}" stroke-width="1.7" stroke-linejoin="round" />
      <polygon points="926,82 995,84 1003,100" fill="url(#innerWedge)" />
      <line x1="926" y1="82" x2="995" y2="84" stroke="{p['sage']}" stroke-width="1.7" stroke-opacity="0.85" />
      <line x1="926" y1="82" x2="999" y2="92" stroke="{p['slate_blue']}" stroke-width="1.8" stroke-opacity="0.88" />
      <line x1="926" y1="82" x2="1003" y2="100" stroke="{p['accent']}" stroke-width="2.0" stroke-opacity="0.95" />
      <line x1="995" y1="84" x2="1158" y2="92" stroke="url(#raySage)" stroke-width="2.3" stroke-linecap="round" />
      <line x1="999" y1="92" x2="1162" y2="122" stroke="url(#rayBlue)" stroke-width="2.4" stroke-linecap="round" />
      <line x1="1003" y1="100" x2="1152" y2="154" stroke="url(#rayViolet)" stroke-width="2.6" stroke-linecap="round" />
      <circle cx="926" cy="82" r="2.8" fill="{core_ray}" />
      <circle cx="995" cy="84" r="2.3" fill="{p['sage']}" />
      <circle cx="999" cy="92" r="2.3" fill="{p['slate_blue']}" />
      <circle cx="1003" cy="100" r="2.5" fill="{p['accent']}" />
      <circle cx="966" cy="24" r="2.6" fill="{p['accent']}" />
      <circle cx="906" cy="128" r="2.4" fill="{p['accent']}" />
      <circle cx="968" cy="150" r="2.5" fill="{p['slate_blue']}" />
      <circle cx="1028" cy="124" r="2.4" fill="{p['slate_blue']}" />

      <circle cx="784" cy="138" r="9" fill="{p['accent']}" fill-opacity="0.28" opacity="0">
        <animate attributeName="cx" values="784;926;926" keyTimes="0;0.34;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="138;82;82" keyTimes="0;0.34;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.02;0.10;0.32;0.35;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="784" cy="138" r="4.0" fill="{core_ray}" opacity="0">
        <animate attributeName="cx" values="784;926;926" keyTimes="0;0.34;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="138;82;82" keyTimes="0;0.34;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.02;0.10;0.32;0.35;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="926" cy="82" r="2.5" fill="none" stroke="{core_ray}" stroke-width="2.0" opacity="0">
        <animate attributeName="r" values="2.5;2.5;14.5;14.5" keyTimes="0;0.33;0.72;1" keySplines="0 0 1 1;0.16 1 0.3 1;0 0 1 1" calcMode="spline" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;0.88;0.32;0;0" keyTimes="0;0.33;0.36;0.52;0.72;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="stroke-width" values="2.0;2.0;0.55;0.55" keyTimes="0;0.33;0.72;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="926" cy="82" r="3.2" fill="{p['sage']}" opacity="0">
        <animate attributeName="cx" values="926;926;995;1158;1158" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="82;82;84;92;92" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;0.95;0.95;0;0" keyTimes="0;0.33;0.36;0.80;0.94;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="926" cy="82" r="3.4" fill="{p['slate_blue']}" opacity="0">
        <animate attributeName="cx" values="926;926;999;1162;1162" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="82;82;92;122;122" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;0.95;0.95;0;0" keyTimes="0;0.33;0.36;0.80;0.94;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="926" cy="82" r="8.5" fill="{p['accent']}" fill-opacity="0.30" opacity="0">
        <animate attributeName="cx" values="926;926;1003;1152;1152" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="82;82;100;154;154" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.33;0.36;0.80;0.94;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
      <circle cx="926" cy="82" r="3.9" fill="{p['accent']}" opacity="0">
        <animate attributeName="cx" values="926;926;1003;1152;1152" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="cy" values="82;82;100;154;154" keyTimes="0;0.34;0.56;0.94;1" dur="3.6s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.33;0.36;0.80;0.94;1" dur="3.6s" repeatCount="indefinite" />
      </circle>
    </g>
  </g>
</svg>
"""


def render_contributions_svg(calendar: Dict[str, Any], theme: str) -> str:
    p = PALETTES[theme]
    heat: List[str] = p["heat"]
    lat_op = "0.50" if theme == "dark" else "0.38"
    weeks = (calendar.get("weeks") or [])[-53:]
    total = int(calendar.get("totalContributions") or 0)
    all_days = [d for w in weeks for d in (w.get("contributionDays") or [])]
    active_days = sum(1 for d in all_days if int(d.get("contributionCount") or 0) > 0)
    peak_day = max((int(d.get("contributionCount") or 0) for d in all_days), default=0)

    cur_streak = max_streak = 0
    for d in all_days:
        if int(d.get("contributionCount") or 0) > 0:
            cur_streak += 1
            max_streak = max(max_streak, cur_streak)
        else:
            cur_streak = 0

    num_w = max(len(weeks), 1)
    cell = 16
    pitch = 20  # Exact 16x16 square cells + isotropic 4px horizontal & vertical gaps
    grid_w = num_w * pitch - (pitch - cell)
    x0 = max(34, (1200 - grid_w) // 2)
    y0 = 58

    rects: List[str] = []
    month_labels: List[str] = []
    last_month = None
    last_label_x = -999

    for wi, wk in enumerate(weeks):
        cx = x0 + wi * pitch
        days = wk.get("contributionDays") or []
        if days and len(days[0].get("date") or "") >= 10:
            dt = datetime.strptime(days[0]["date"][:10], "%Y-%m-%d")
            if dt.month != last_month:
                last_month = dt.month
                if cx - last_label_x >= 72 and cx <= x0 + grid_w - 300:
                    month_labels.append(
                        f'    <text x="{cx}" y="223" class="mono" font-size="19" fill="{p["muted"]}">{dt.strftime("%b")}</text>'
                    )
                    last_label_x = cx
        for d in days:
            cy = y0 + int(d.get("weekday") or 0) * pitch
            lvl = LEVEL_IDX.get(str(d.get("contributionLevel") or "NONE"), 0)
            if lvl == 0 and int(d.get("contributionCount") or 0) > 0:
                lvl = 1
            cls_attr = ' class="peak-cell"' if lvl == 4 else ""
            rects.append(
                f'    <rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="3.8" fill="{heat[lvl]}"{cls_attr} />'
            )

    leg_end_x = x0 + grid_w
    legend_parts = [
        f'    <text x="{leg_end_x - 194}" y="223" text-anchor="end" class="mono" font-size="19" fill="{p["muted"]}">Less</text>'
    ]
    for i, col in enumerate(heat):
        legend_parts.append(
            f'    <rect x="{leg_end_x - 182 + i * 22}" y="208" width="16" height="16" rx="3.8" fill="{col}" />'
        )
    legend_parts.append(
        f'    <text x="{leg_end_x}" y="223" text-anchor="end" class="mono" font-size="19" fill="{p["muted"]}">More</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 244" width="1200" height="244" role="img">
  <title>{total:,} GitHub Contributions in the Last Year — Yu-Chao (Curtis) Wang</title>
  <desc>53-week GitHub contribution calendar across public and private research repositories ({total:,} contributions, {active_days} active days, {max_streak}-day longest streak).</desc>
  <defs>
    <clipPath id="contribClip">
      <rect x="0" y="0" width="1200" height="244" rx="20" />
    </clipPath>
    <pattern id="ycContribLattice" width="34" height="34" patternUnits="userSpaceOnUse">
      <rect width="34" height="34" fill="{p['canvas']}" />
      <rect x="2" y="2" width="30" height="30" rx="10" fill="{p['lattice']}" fill-opacity="{lat_op}" />
    </pattern>
  </defs>
  <style>
    .disp {{ font-family: {DISPLAY}; }}
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    @keyframes peakPulse {{ 0%, 100% {{ fill-opacity: 0.86; }} 50% {{ fill-opacity: 1.0; }} }}
    .peak-cell {{ animation: peakPulse 4s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#contribClip)">
    <rect width="1200" height="244" fill="url(#ycContribLattice)" />
    <rect x="1" y="1" width="1198" height="242" rx="19" fill="none" stroke="{p['border']}" stroke-width="1.6" />

    <text x="{x0}" y="38" class="disp" font-size="24" font-weight="700" fill="{p['ink']}">{total:,} Contributions in the Last Year</text>
    <text x="{x0 + grid_w}" y="37" text-anchor="end" class="mono" font-size="19" fill="{p['muted']}">{active_days} Active Days · {max_streak}d Streak · Peak {peak_day}/d</text>

{chr(10).join(rects)}
{chr(10).join(month_labels)}
{chr(10).join(legend_parts)}
  </g>
</svg>
"""


def _read_previous_total(svg_file: Path) -> int:
    if not svg_file.is_file():
        return 0
    m = re.search(r"<title>([\d,]+)\s+GitHub Contributions", svg_file.read_text(encoding="utf-8", errors="ignore"))
    return int(m.group(1).replace(",", "")) if m else 0


def verify_square_heatmap_svg(svg_file: Path) -> int:
    root = ET.fromstring(svg_file.read_text(encoding="utf-8"))
    square_cells = 0
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "rect" and el.attrib.get("rx") == "3.8":
            w = float(el.attrib["width"])
            h = float(el.attrib["height"])
            if abs(w - h) > 1e-6:
                raise RuntimeError(f"{svg_file.name}: Non-square heatmap cell width={w} height={h}")
            square_cells += 1
    if square_cells < 300:
        raise RuntimeError(f"{svg_file.name}: Expected >=300 square day cells, found {square_cells}")
    return square_cells


def verify_smil_animations_svg(svg_file: Path) -> int:
    root = ET.fromstring(svg_file.read_text(encoding="utf-8"))
    anim_count = 0
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1].lower()
        if tag in {"animate", "animatetransform"}:
            anim_count += 1
            if "keyTimes" in el.attrib:
                kts = [float(t.strip()) for t in el.attrib["keyTimes"].split(";") if t.strip()]
                vals = [v.strip() for v in el.attrib.get("values", "").split(";")] if "values" in el.attrib else None
                if vals is not None and vals and vals[-1] == "":
                    vals = vals[:-1]
                calc_mode = (el.attrib.get("calcMode") or "linear").strip().lower()
                if vals is not None and len(kts) != len(vals):
                    raise RuntimeError(f"{svg_file.name}: keyTimes ({len(kts)}) != values ({len(vals)})")
                if any(t < 0.0 or t > 1.0 for t in kts) or any(kts[i] > kts[i + 1] for i in range(len(kts) - 1)):
                    raise RuntimeError(f"{svg_file.name}: Non-monotonic keyTimes={el.attrib['keyTimes']}")
                if calc_mode in {"linear", "spline"} and (abs(kts[0]) > 1e-6 or abs(kts[-1] - 1.0) > 1e-6):
                    raise RuntimeError(f"{svg_file.name}: Invalid SMIL keyTimes={el.attrib['keyTimes']} (must span 0..1)")
                if calc_mode == "spline":
                    splines = [s.strip() for s in (el.attrib.get("keySplines") or "").split(";") if s.strip()]
                    if len(splines) != len(kts) - 1:
                        raise RuntimeError(f"{svg_file.name}: Expected {len(kts) - 1} keySplines, got {len(splines)}")
    return anim_count


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default="GenCurtis")
    ap.add_argument("--calendar-json", type=Path, default=None)
    ap.add_argument("--contributions-only", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    if args.verify_only:
        for theme in ("dark", "light"):
            h_svg = ASSETS_DIR / f"header-{theme}.svg"
            c_svg = ASSETS_DIR / f"contributions-{theme}.svg"
            n_anim = verify_smil_animations_svg(h_svg)
            n_sq = verify_square_heatmap_svg(c_svg)
            print(f"[VERIFY] {theme}: {h_svg.name} ({n_anim} valid SMIL animations), {c_svg.name} ({n_sq} 16x16 square cells)")
        return

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not args.contributions_only:
        avatar_file = ASSETS_DIR / "avatar-github.jpg"
        if not avatar_file.is_file():
            raise FileNotFoundError(f"Missing brand emblem image: {avatar_file}")
        avatar_uri = encode_data_uri(avatar_file)
        for theme in ("dark", "light"):
            out_banner = ASSETS_DIR / f"header-{theme}.svg"
            out_banner.write_text(render_banner_svg(theme, avatar_uri), encoding="utf-8", newline="\n")
            verify_smil_animations_svg(out_banner)

    cal: Optional[Dict[str, Any]] = None
    if args.calendar_json and args.calendar_json.is_file():
        raw = json.loads(args.calendar_json.read_text(encoding="utf-8"))
        cal = raw.get("contributionsCollection", {}).get("contributionCalendar") or raw
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
        if token:
            cal = fetch_live_calendar(args.login, token)

    if cal:
        prev_total = _read_previous_total(ASSETS_DIR / "contributions-dark.svg")
        new_total = int(cal.get("totalContributions") or 0)
        if prev_total >= 200 and new_total < prev_total * 0.4:
            raise RuntimeError(
                f"Refusing to overwrite heatmap: new total ({new_total}) dropped >60% below previous ({prev_total}). "
                "Check that secret `CONTRIB_READ_TOKEN` (classic PAT with `read:user`) has not expired."
            )
        for theme in ("dark", "light"):
            out_svg = ASSETS_DIR / f"contributions-{theme}.svg"
            out_svg.write_text(render_contributions_svg(cal, theme), encoding="utf-8", newline="\n")
            cells_checked = verify_square_heatmap_svg(out_svg)

        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        msg = f"[OK] {now_utc} | {new_total:,} contributions (prev {prev_total:,}) | {cells_checked} 16x16 square cells verified"
        print(msg)
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_path:
            Path(summary_path).write_text(
                f"### Daily Contribution Heatmap Check ({now_utc})\n\n"
                f"- **Total Contributions (53w)**: `{new_total:,}` (previous snapshot: `{prev_total:,}`)\n"
                f"- **Grid Geometry**: `{cells_checked}` cells verified at `16×16` (`1:1` square, `4px` isotropic gap)\n",
                encoding="utf-8",
                newline="\n",
            )


if __name__ == "__main__":
    main()
