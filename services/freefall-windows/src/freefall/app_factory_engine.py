"""ANDROMEDA OS — App Factory & Global Arbitrage Engine (100% Native Brand).

Capabilities:
1. Global Winning-App Radar across US, Europe, Asia (China/Japan/Korea), and LATAM
   using live Apple App Store Official RSS Charts + iTunes Lookup + TrustMRR snapshots
   and BYO CSV/JSON imports for paid intelligence platforms.
2. Mega-publisher filter to surface fast-growing indie & mid-size apps.
3. Legal Cross-Market Arbitrage Blueprints (differentiation, 1-star gap mining,
   original branding & localization into user language).
4. Forum Pain-Point Miner (Reddit .json, Hacker News Algolia, GitHub Issues,
   plus headless web discovery for public X/Facebook/Indie discussions).
5. Revenue-Goal App Architect (Unit Economics for $/month and $/year targets).
6. Andromeda Open APIs Directory (34+ verified free public APIs).
7. Multi-platform real project scaffolder:
   - andromeda_ios_native (Andromeda iOS Native Builder — Swift/SwiftUI multi-OS)
   - expo_rn (React Native / Expo iOS + Android + Web)
   - flutter (Flutter iOS + Android)
   - pwa_web (Installable Web App / PWA)
8. 1-Click handoff to Super Company + Andromeda Outcome Engine.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from freefall.platform_preferences import get_platform_language, normalize_platform_lang

APPS_ROOT = Path(os.path.expanduser("~/.andromeda/apps"))
PROJECTS_INDEX = Path(os.path.expanduser("~/.andromeda/app_factory_projects.json"))
_LOCK = threading.Lock()

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

# All 21 market intelligence sources grouped cleanly for the user
MARKET_INTEL_SOURCES: list[dict[str, Any]] = [
    # Free / Open Live
    {"id": "apple-appstore", "name": "Apple App Store Charts", "tier": "free_open", "regions": ["US", "EU", "CN", "JP", "KR", "LATAM"], "url": "https://apps.apple.com", "accessMode": "live_api", "note": "Live official RSS + iTunes Lookup API across 175 countries"},
    {"id": "trustmrr", "name": "TrustMRR", "tier": "verified_revenue", "regions": ["US", "EU", "Global"], "url": "https://trustmrr.com", "accessMode": "public_snapshot", "note": "Stripe-verified startup & app MRR (self-registered apps)"},
    {"id": "apptweak", "name": "AppTweak", "tier": "free_open", "regions": ["US", "EU", "LATAM", "Global"], "url": "https://www.apptweak.com", "accessMode": "public_or_byo", "note": "Free account shows last-month downloads/revenue estimates"},
    {"id": "appmagic", "name": "AppMagic", "tier": "free_open", "regions": ["US", "EU", "Asia", "Global"], "url": "https://appmagic.rocks", "accessMode": "public_or_byo", "note": "Free tier offers rounded global rankings & estimates"},
    {"id": "appfigures", "name": "Appfigures", "tier": "free_open", "regions": ["US", "EU", "Global"], "url": "https://appfigures.com", "accessMode": "public_or_byo", "note": "Monthly global snapshot of app traction & ASO"},
    {"id": "getappniche", "name": "GetAppNiche", "tier": "free_open", "regions": ["US", "Global"], "url": "https://getappniche.com", "accessMode": "public_snapshot", "note": "Estimated monthly revenue ranges without login"},
    {"id": "bloxks", "name": "Bloxks", "tier": "free_open", "regions": ["US", "EU", "Global"], "url": "https://bloxks.io", "accessMode": "public_snapshot", "note": "Free 20 App Store categories without account"},
    {"id": "appark", "name": "Appark", "tier": "free_open", "regions": ["US", "EU", "Asia", "Global"], "url": "https://appark.ai", "accessMode": "public_or_byo", "note": "Free plan shows 1-month revenue & download estimates"},
    # Indie Paid (BYO / Import)
    {"id": "noctral", "name": "Noctral", "tier": "indie_paid", "regions": ["US", "EU"], "url": "https://noctral.io", "accessMode": "byo_key_or_import", "note": "Paid indie research tool — import CSV/JSON exports"},
    {"id": "appkittie", "name": "AppKittie", "tier": "indie_paid", "regions": ["US", "Global"], "url": "https://appkittie.com", "accessMode": "byo_key_or_import", "note": "Paid indie tracker — import CSV/JSON exports"},
    {"id": "peekly", "name": "Peekly", "tier": "indie_paid", "regions": ["US", "Global"], "url": "https://peekly.io", "accessMode": "byo_key_or_import", "note": "Paid app discovery — import CSV/JSON exports"},
    {"id": "appstorespy", "name": "AppstoreSpy", "tier": "indie_paid", "regions": ["US", "EU", "Global"], "url": "https://appstorespy.com", "accessMode": "byo_key_or_import", "note": "Market spy estimates — import CSV/JSON exports"},
    {"id": "mobileaction", "name": "MobileAction", "tier": "indie_paid", "regions": ["US", "EU", "Global"], "url": "https://www.mobileaction.co", "accessMode": "byo_key_or_import", "note": "ASO & ad intelligence — BYO key or CSV/JSON"},
    {"id": "asomobile", "name": "ASOmobile", "tier": "indie_paid", "regions": ["EU", "US", "Global"], "url": "https://asomobile.net", "accessMode": "byo_key_or_import", "note": "ASO keywords & estimates — CSV/JSON import"},
    {"id": "asodesk", "name": "Asodesk", "tier": "indie_paid", "regions": ["EU", "US", "Global"], "url": "https://asodesk.com", "accessMode": "byo_key_or_import", "note": "ASO & review mining — CSV/JSON import"},
    # Enterprise (BYO / Import)
    {"id": "sensortower", "name": "Sensor Tower", "tier": "enterprise_byo", "regions": ["Global"], "url": "https://sensortower.com", "accessMode": "byo_key_or_import", "note": "Enterprise intelligence (owns AppMagic) — BYO/CSV import"},
    {"id": "apptopia", "name": "Apptopia", "tier": "enterprise_byo", "regions": ["Global"], "url": "https://apptopia.com", "accessMode": "byo_key_or_import", "note": "Enterprise estimates — BYO/CSV import"},
    {"id": "similarweb", "name": "Similarweb", "tier": "enterprise_byo", "regions": ["Global"], "url": "https://www.similarweb.com", "accessMode": "byo_key_or_import", "note": "Web & mobile traffic intelligence — BYO/CSV import"},
    # Asia (China / Japan)
    {"id": "diandian", "name": "Diandian (点点数据)", "tier": "asia_china_japan", "regions": ["CN", "Global"], "url": "https://www.diandian.com", "accessMode": "public_or_byo", "note": "276 countries & 10 major Chinese stores"},
    {"id": "qimai", "name": "Qimai (七麦数据)", "tier": "asia_china_japan", "regions": ["CN", "Global"], "url": "https://www.qimai.cn", "accessMode": "public_or_byo", "note": "155 countries & 9 Chinese Android stores"},
    {"id": "chandashi", "name": "Chandashi (蝉大师)", "tier": "asia_china_japan", "regions": ["CN", "Asia"], "url": "https://www.chandashi.com", "accessMode": "public_or_byo", "note": "Chinese app store estimates & keyword trends"},
    {"id": "game-i", "name": "game-i (Japan)", "tier": "asia_china_japan", "regions": ["JP"], "url": "https://game-i.daa.jp", "accessMode": "public_snapshot", "note": "Estimated Japanese mobile game revenue charts"},
]

MEGA_PUBLISHERS_BLOCKLIST = (
    "meta platforms", "facebook", "instagram", "whatsapp", "google", "alphabet",
    "youtube", "bytedance", "tiktok", "capcut", "tencent", "netease", "alibaba",
    "baidu", "apple", "microsoft", "amazon", "netflix", "spotify", "uber",
    "airbnb", "doordash", "snap", "twitter", "x corp", "openai", "discord",
    "telegram", "supercell", "king", "electronic arts", "zynga", "roblox",
    "paypal", "stripe", "visa", "mastercard", "chase", "bank of america",
    "temu", "shein", "pdd", "shopee", "mercadolibre", "pinterest", "linkedin",
    "adobe", "canva", "dropbox", "slack", "zoom", "salesforce", "oracle", "ibm",
    "line corporation", "yahoo", "rakuten", "sony", "nintendo", "bandai namco",
    "mihoyo", "cognosphere", "hoyoverse", "square enix", "epic games", "valve",
    "walmart", "target", "nike", "duolingo", "bilibili", "kuaishou", "meituan",
    "jd.com", "weibo", "zhihu", "xiaohongshu", "didi", "alipay", "ant group",
)

REGION_TO_COUNTRIES = {
    "US": [("us", "United States")],
    "EU": [("de", "Germany"), ("gb", "United Kingdom"), ("es", "Spain")],
    "ASIA": [("cn", "China"), ("jp", "Japan")],
    "CN": [("cn", "China")],
    "JP": [("jp", "Japan")],
    "KR": [("kr", "South Korea")],
    "LATAM": [("mx", "Mexico"), ("co", "Colombia"), ("br", "Brazil")],
}

# Curated Andromeda Open APIs Directory (34 verified free/freemium public APIs)
OPEN_APIS_DIRECTORY: list[dict[str, str]] = [
    {"name": "Open-Meteo Weather", "category": "Weather", "auth": "None", "https": "Yes", "url": "https://api.open-meteo.com/v1/forecast", "docs": "https://open-meteo.com/en/docs", "desc": "Global weather forecasts & climate history without API key"},
    {"name": "Frankfurter FX Rates", "category": "Finance", "auth": "None", "https": "Yes", "url": "https://api.frankfurter.app/latest", "docs": "https://www.frankfurter.app/docs/", "desc": "Real-time & historical foreign exchange rates from ECB"},
    {"name": "CoinGecko Markets", "category": "Crypto", "auth": "None/Key", "https": "Yes", "url": "https://api.coingecko.com/api/v3/ping", "docs": "https://docs.coingecko.com/", "desc": "Live crypto prices, market caps, and historical charts"},
    {"name": "RestCountries", "category": "Geo", "auth": "None", "https": "Yes", "url": "https://restcountries.com/v3.1/all", "docs": "https://restcountries.com/", "desc": "Country metadata, currencies, languages, flags, timezones"},
    {"name": "Nominatim OpenStreetMap", "category": "Geo", "auth": "None", "https": "Yes", "url": "https://nominatim.openstreetmap.org/search", "docs": "https://nominatim.org/release-docs/develop/", "desc": "Geocoding & reverse address lookup"},
    {"name": "IP-API Geolocation", "category": "Geo", "auth": "None", "https": "Yes", "url": "https://ipapi.co/json/", "docs": "https://ipapi.co/api/", "desc": "IP address city, country, ISP, and timezone lookup"},
    {"name": "Open Food Facts", "category": "Health", "auth": "None", "https": "Yes", "url": "https://world.openfoodfacts.org/api/v2/product/737628064502.json", "docs": "https://openfoodfacts.github.io/openfoodfacts-server/api/", "desc": "Barcode scanner database for nutrition, calories & allergens"},
    {"name": "Wger Fitness API", "category": "Health", "auth": "None", "https": "Yes", "url": "https://wger.de/api/v2/exercise/", "docs": "https://wger.de/api/v2/", "desc": "Workouts, exercises, muscle groups & nutrition plans"},
    {"name": "OpenFDA", "category": "Health", "auth": "None", "https": "Yes", "url": "https://api.fda.gov/drug/label.json", "docs": "https://open.fda.gov/apis/", "desc": "Drug labels, recalls, and medical device safety records"},
    {"name": "PubMed E-utilities", "category": "Science", "auth": "None", "https": "Yes", "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", "docs": "https://www.ncbi.nlm.nih.gov/books/NBK25501/", "desc": "Peer-reviewed biomedical research abstracts & PMIDs"},
    {"name": "arXiv Open API", "category": "Science", "auth": "None", "https": "Yes", "url": "https://export.arxiv.org/api/query", "docs": "https://info.arxiv.org/help/api/", "desc": "Physics, AI, math, chemistry & quantitative preprints"},
    {"name": "OpenAlex Scholarly", "category": "Science", "auth": "None", "https": "Yes", "url": "https://api.openalex.org/works", "docs": "https://docs.openalex.org/", "desc": "Global open academic works graph, authors & citations"},
    {"name": "NASA Open APIs", "category": "Science", "auth": "apiKey", "https": "Yes", "url": "https://api.nasa.gov/planetary/apod", "docs": "https://api.nasa.gov/", "desc": "Astronomy imagery, Mars rovers & near-Earth objects"},
    {"name": "Open Library Books", "category": "Education", "auth": "None", "https": "Yes", "url": "https://openlibrary.org/search.json", "docs": "https://openlibrary.org/developers/api", "desc": "Book metadata, ISBN lookup, reading lists & covers"},
    {"name": "Free Dictionary API", "category": "Education", "auth": "None", "https": "Yes", "url": "https://api.dictionaryapi.dev/api/v2/entries/en/hello", "docs": "https://dictionaryapi.dev/", "desc": "Definitions, phonetics, audio & synonyms"},
    {"name": "Wikidata / Wikipedia REST", "category": "Education", "auth": "None", "https": "Yes", "url": "https://en.wikipedia.org/api/rest_v1/page/summary/AI", "docs": "https://en.wikipedia.org/api/rest_v1/", "desc": "Structured summaries & multilingual encyclopedia search"},
    {"name": "Hacker News Algolia", "category": "News", "auth": "None", "https": "Yes", "url": "https://hn.algolia.com/api/v1/search", "docs": "https://hn.algolia.com/api", "desc": "Startup, tech & product trend discussions search"},
    {"name": "GDELT Global News", "category": "News", "auth": "None", "https": "Yes", "url": "https://api.gdeltproject.org/api/v2/doc/doc", "docs": "https://blog.gdeltproject.org/gdelt-doc-2-0-api-reference/", "desc": "Real-time global news & sentiment across 100+ languages"},
    {"name": "Spaceflight News", "category": "News", "auth": "None", "https": "Yes", "url": "https://api.spaceflightnewsapi.net/v4/articles/", "docs": "https://api.spaceflightnewsapi.net/v4/docs/", "desc": "Latest aerospace & launch articles"},
    {"name": "GitHub REST API", "category": "Developer", "auth": "None/Token", "https": "Yes", "url": "https://api.github.com/search/repositories", "docs": "https://docs.github.com/en/rest", "desc": "Repositories, issues, releases & open-source trends"},
    {"name": "JSONPlaceholder Mock", "category": "Developer", "auth": "None", "https": "Yes", "url": "https://jsonplaceholder.typicode.com/posts", "docs": "https://jsonplaceholder.typicode.com/", "desc": "Instant mock REST backend for app prototyping"},
    {"name": "DiceBear Avatars", "category": "Design", "auth": "None", "https": "Yes", "url": "https://api.dicebear.com/9.x/identicon/svg", "docs": "https://www.dicebear.com/how-to-use/http-api/", "desc": "Deterministic SVG profile avatars for user onboarding"},
    {"name": "QR Server Generator", "category": "Utility", "auth": "None", "https": "Yes", "url": "https://api.qrserver.com/v1/create-qr-code/", "docs": "https://goqr.me/api/", "desc": "Dynamic QR codes for invites, payments & menus"},
    {"name": "LibreTranslate Open", "category": "Language", "auth": "None/Key", "https": "Yes", "url": "https://libretranslate.com/translate", "docs": "https://libretranslate.com/docs/", "desc": "Self-hostable open translation API for localization"},
    {"name": "MyMemory Translation", "category": "Language", "auth": "None", "https": "Yes", "url": "https://api.mymemory.translated.net/get", "docs": "https://mymemory.translated.net/doc/spec.php", "desc": "Free multilingual translation memory queries"},
    {"name": "World Bank Open Data", "category": "Finance", "auth": "None", "https": "Yes", "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD", "docs": "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392", "desc": "Macroeconomic, population & GDP indicators worldwide"},
    {"name": "SEC EDGAR Data", "category": "Finance", "auth": "None", "https": "Yes", "url": "https://data.sec.gov/api/xbrl/companyfacts/", "docs": "https://www.sec.gov/edgar/sec-api-documentation", "desc": "US public company financial statements & filings"},
    {"name": "Fred Economic Data", "category": "Finance", "auth": "apiKey", "https": "Yes", "url": "https://api.stlouisfed.org/fred/series/observations", "docs": "https://fred.stlouisfed.org/docs/api/fred/", "desc": "US inflation, interest rates & labor series"},
    {"name": "TheMealDB Recipes", "category": "Lifestyle", "auth": "None", "https": "Yes", "url": "https://www.themealdb.com/api/json/v1/1/search.php", "docs": "https://www.themealdb.com/api.php", "desc": "Meal planning, recipes & grocery ingredient data"},
    {"name": "TheSportsDB", "category": "Sports", "auth": "None/Key", "https": "Yes", "url": "https://www.thesportsdb.com/api/v1/json/3/searchteams.php", "docs": "https://www.thesportsdb.com/api.php", "desc": "Leagues, scores, fixtures & sports analytics"},
    {"name": "iTunes Search & Lookup", "category": "Media", "auth": "None", "https": "Yes", "url": "https://itunes.apple.com/search", "docs": "https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/", "desc": "Official app, podcast, music & book lookup in 175 countries"},
    {"name": "TVmaze Schedule API", "category": "Media", "auth": "None", "url": "https://api.tvmaze.com/search/shows", "https": "Yes", "docs": "https://www.tvmaze.com/api", "desc": "TV show schedules, cast & episode tracker data"},
    {"name": "USGS Earthquakes", "category": "Geo", "auth": "None", "https": "Yes", "url": "https://earthquake.usgs.gov/fdsnws/event/1/query", "docs": "https://earthquake.usgs.gov/fdsnws/event/1/", "desc": "Real-time seismic & disaster alert feeds"},
    {"name": "Nager.Date Public Holidays", "category": "Productivity", "auth": "None", "https": "Yes", "url": "https://date.nager.at/api/v3/PublicHolidays/2026/US", "docs": "https://date.nager.at/Api", "desc": "Public holidays API for 100+ countries (scheduling apps)"},
]


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return s[:40] or "andromeda-app"


def _pascal_case(text: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", text or "AndromedaApp")
    out = "".join(p[:1].upper() + p[1:] for p in parts if p)
    if not out or out[0].isdigit():
        out = "App" + out
    return out[:36]


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _is_mega_publisher(artist: str, app_name: str = "") -> bool:
    hay = f"{artist} {app_name}".lower()
    return any(g in hay for g in MEGA_PUBLISHERS_BLOCKLIST)


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/plain,*/*"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _http_get_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _translate_short(text: str, target_lang: str) -> str:
    clean = (text or "").strip()
    if not clean:
        return ""
    try:
        lang = normalize_platform_lang(target_lang)
        # Skip network call if text is ASCII and target is EN
        if lang == "en" and all(ord(ch) < 128 for ch in clean[:80]):
            return clean
        # Use lightweight LLM translation only if non-ASCII or short summary
        q_url = (
            "https://api.mymemory.translated.net/get?"
            + urllib.parse.urlencode({"q": clean[:240], "langpair": f"autodetect|{lang}"})
        )
        data = _http_get_json(q_url, timeout=6)
        translated = str(((data.get("responseData") or {}).get("translatedText")) or "").strip()
        if translated and "MYMEMORY WARNING" not in translated.upper() and "PLEASE SELECT TWO" not in translated.upper():
            return translated
    except Exception:
        pass
    return clean


def _llm_generate(system_prompt: str, user_prompt: str, fallback_text: str = "") -> str:
    try:
        from freefall.model_router_catalog import call_llm_with_model

        _prov, reply = call_llm_with_model(system_prompt, user_prompt, model_id="freellmapi/auto-free")
        if reply and len(reply.strip()) >= 20:
            return reply.strip()
    except Exception:
        pass
    return fallback_text


def list_market_intel_sources(tier: str = "") -> dict[str, Any]:
    t = (tier or "").strip().lower()
    items = [s for s in MARKET_INTEL_SOURCES if not t or s["tier"] == t]
    return {
        "ok": True,
        "total": len(items),
        "tiers": ["free_open", "verified_revenue", "asia_china_japan", "indie_paid", "enterprise_byo"],
        "sources": items,
        "note": "Only TrustMRR reports Stripe-verified revenue. All other third-party sources provide comparative estimates; filter out mega-publishers and validate with forum demand.",
    }


def search_open_apis_directory(query: str = "", category: str = "") -> dict[str, Any]:
    q = (query or "").strip().lower()
    cat = (category or "").strip().lower()
    out = []
    for api in OPEN_APIS_DIRECTORY:
        if cat and cat != "all" and api["category"].lower() != cat:
            continue
        if q and q not in f"{api['name']} {api['category']} {api['desc']}".lower():
            continue
        out.append(api)
    cats = sorted({a["category"] for a in OPEN_APIS_DIRECTORY})
    return {
        "ok": True,
        "directoryName": "Andromeda Open APIs Directory",
        "total": len(out),
        "categories": cats,
        "apis": out,
    }


def scan_global_app_winners(
    regions: list[str] | None = None,
    chart_type: str = "top-free",
    exclude_giants: bool = True,
    limit_per_country: int = 12,
    category_filter: str = "",
    target_language: str | None = None,
    translate_non_latin: bool = True,
    include_trustmrr: bool = True,
) -> dict[str, Any]:
    """Live scan of Apple App Store Official RSS Charts (US/EU/Asia/LATAM) + TrustMRR check."""
    lang = normalize_platform_lang(target_language or get_platform_language())
    sel_regions = [r.strip().upper() for r in (regions or ["US", "ASIA", "EU"]) if r.strip()]
    countries: list[tuple[str, str]] = []
    seen_cc: set[str] = set()
    for reg in sel_regions:
        for cc, cname in REGION_TO_COUNTRIES.get(reg, [("us", "United States")]):
            if cc not in seen_cc:
                seen_cc.add(cc)
                countries.append((cc, cname))
    if not countries:
        countries = [("us", "United States"), ("cn", "China"), ("jp", "Japan")]

    c_type = "top-paid" if str(chart_type or "").lower() in ("paid", "top-paid") else "top-free"
    lim = max(5, min(30, int(limit_per_country or 12)))
    cat_q = (category_filter or "").strip().lower()

    results: list[dict[str, Any]] = []
    source_status: dict[str, Any] = {}

    for cc, cname in countries:
        # Fetch a wider batch so filtering giants still leaves strong indie apps
        rss_url = f"https://rss.applemarketingtools.com/api/v2/{cc}/apps/{c_type}/50/apps.json"
        try:
            data = _http_get_json(rss_url, timeout=12)
            feed = ((data.get("feed") or {}).get("results")) or []
            filtered_count = 0
            country_kept = 0
            for rank, item in enumerate(feed, 1):
                name = str(item.get("name") or "").strip()
                artist = str(item.get("artistName") or "").strip()
                genres = [str(g.get("name") or "") for g in (item.get("genres") or []) if isinstance(g, dict)]
                genre_str = ", ".join(g for g in genres if g)
                if not name:
                    continue
                if exclude_giants and _is_mega_publisher(artist, name):
                    filtered_count += 1
                    continue
                if cat_q and cat_q not in f"{genre_str} {name}".lower():
                    continue
                has_non_latin = any(ord(ch) > 127 for ch in name)
                translated_name = _translate_short(name, lang) if (translate_non_latin and has_non_latin) else name
                # Heuristic indie growth opportunity score (higher rank + non-giant + cross-market appeal)
                growth_score = max(55, min(99, 98 - int(rank * 0.65)))
                indie_score = 92 if not _is_mega_publisher(artist, name) else 25
                target_suggest = "LATAM / US" if cc in ("cn", "jp", "kr") else ("LATAM / EU" if cc == "us" else "US / LATAM")
                results.append(
                    {
                        "rank": rank,
                        "source": "Apple App Store Official RSS",
                        "countryCode": cc.upper(),
                        "country": cname,
                        "chartType": c_type,
                        "appId": str(item.get("id") or ""),
                        "name": name,
                        "translatedName": translated_name,
                        "developer": artist,
                        "category": genre_str or "App",
                        "releaseDate": str(item.get("releaseDate") or ""),
                        "url": str(item.get("url") or ""),
                        "artworkUrl": str(item.get("artworkUrl100") or ""),
                        "isMegaPublisher": _is_mega_publisher(artist, name),
                        "indieScore": indie_score,
                        "growthScore": growth_score,
                        "arbitrageTarget": target_suggest,
                        "revenueNote": "Ranking traction signal (combine with TrustMRR / AppMagic / AppTweak estimates)",
                    }
                )
                country_kept += 1
                if country_kept >= lim:
                    break
            source_status[f"apple_{cc}"] = {"ok": True, "kept": country_kept, "giantsFiltered": filtered_count}
        except Exception as exc:
            source_status[f"apple_{cc}"] = {"ok": False, "error": str(exc)[:140]}

    # Check TrustMRR public signal respectfully (never bypass anti-bot challenges)
    if include_trustmrr:
        try:
            html = _http_get_text("https://trustmrr.com/", timeout=10)
            lower = html.lower()
            if "captcha" in lower or "cf-turnstile" in lower:
                source_status["trustmrr"] = {"ok": False, "status": "challenge_detected", "note": "Open manually or import CSV/JSON"}
            else:
                mrr_hits = re.findall(r"\$[\d,]+(?:\.\d+)?\s*(?:/mo|MRR|k/mo)?", html)
                source_status["trustmrr"] = {"ok": True, "status": "reachable", "mrrSignalsFound": len(mrr_hits), "url": "https://trustmrr.com/"}
        except Exception as exc:
            source_status["trustmrr"] = {"ok": False, "status": "unreachable", "error": str(exc)[:120]}

    results.sort(key=lambda r: (r["growthScore"], -r["rank"]), reverse=True)
    return {
        "ok": True,
        "language": lang,
        "regions": sel_regions,
        "excludeGiants": exclude_giants,
        "totalWinners": len(results),
        "winners": results,
        "sourcesStatus": source_status,
        "marketSourcesCount": len(MARKET_INTEL_SOURCES),
        "scannedAt": _now_iso(),
    }


def build_cross_market_arbitrage(
    app_name: str,
    source_region: str = "CN",
    target_region: str = "LATAM",
    category: str = "Productivity",
    source_notes: str = "",
    target_language: str | None = None,
) -> dict[str, Any]:
    """Generate a legal differentiation & localization blueprint (never clones trademarks/code)."""
    name = (app_name or "").strip()
    if len(name) < 2:
        return {"ok": False, "error": "appName is required (min 2 chars)."}
    lang = normalize_platform_lang(target_language or get_platform_language())
    src_reg = (source_region or "CN").strip().upper()
    dst_reg = (target_region or "LATAM").strip().upper()

    is_es = lang == "es"
    sys_prompt = (
        "Eres Estratega Principal de ANDROMEDA App Factory. Responde en el idioma solicitado. "
        "Diseña SIEMPRE diferenciación 100% original y legal (marca propia, código propio, mejor UX). "
        "Jamás propongas copiar marcas registradas ni código."
    )
    user_prompt = (
        f"Idioma: {lang}. Analiza el concepto/nicho ganador '{name}' ({category}) proveniente de {src_reg} "
        f"para lanzar una app ORIGINAL y superior en {dst_reg}. Notas: {source_notes or 'ninguna'}. "
        "Entrega: 1) Nombre original de marca, 2) Propuesta de valor diferenciada, "
        "3) 5 quejas típicas 1-estrella que vamos a corregir, 4) Localización cultural/pagos, "
        "5) Modelo de monetización y precio sugerido, 6) Stack recomendado."
    )
    fallback = (
        f"Blueprint Original ({src_reg} -> {dst_reg}):\n"
        f"- Nicho validado: {name} ({category})\n"
        f"- Estrategia legal: crear una app 100% original con marca propia, UX minimalista y localización completa para {dst_reg}.\n"
        "- Brechas típicas 1★ a superar: onboarding largo, paywall agresivo, soporte lento, falta de idioma/moneda local y exceso de anuncios.\n"
        "- Monetización sugerida: Freemium con prueba de 7 días + suscripción mensual ($7.99-$14.99 USD) o anual (-35%).\n"
        "- Stack recomendado: Expo React Native (iOS + Android + Web) o Andromeda iOS Native Builder (Swift/SwiftUI)."
    )
    strategy = _llm_generate(sys_prompt, user_prompt, fallback_text=fallback)
    brand_seed = re.sub(r"[^A-Za-z0-9]", "", name)[:10].capitalize() or "Nova"
    original_brand = f"{brand_seed}Pulse" if src_reg in ("CN", "JP", "KR") else f"{brand_seed}Flow"

    gaps = (
        [
            "Onboarding en más de 5 pasos sin valor inmediato en los primeros 30 segundos.",
            "Paywall confuso o cobros automáticos sin recordatorio claro (fuente #1 de reseñas 1★).",
            "Traducción robótica o ausencia de métodos de pago/moneda locales.",
            "Exceso de notificaciones intrusivas y publicidad que bloquea el flujo principal.",
            "Falta de automatizaciones IA que ahorren tiempo real al usuario.",
        ]
        if is_es
        else [
            "Overly long onboarding with no instant value inside the first 30 seconds.",
            "Confusing paywalls or surprise renewals (#1 cause of 1-star reviews).",
            "Weak localization and missing regional payment methods or currencies.",
            "Intrusive ads and spammy notifications breaking the core workflow.",
            "Missing smart AI automation to cut manual user effort.",
        ]
    )
    return {
        "ok": True,
        "language": lang,
        "referenceConcept": name,
        "sourceRegion": src_reg,
        "targetRegion": dst_reg,
        "category": category,
        "suggestedOriginalBrand": original_brand,
        "legalCompliance": "Original IP only: new brand, original UI/UX, clean-room code, localized differentiation.",
        "oneStarGapsToBeat": gaps,
        "monetizationPlan": {
            "model": "Freemium + 7-day trial",
            "suggestedMonthlyUsd": 9.99 if category.lower() not in ("b2b", "saas", "business") else 29.0,
            "suggestedAnnualDiscountPct": 35,
        },
        "recommendedStack": "expo_rn",
        "blueprint": strategy,
        "generatedAt": _now_iso(),
    }


def import_external_intel(source_name: str, raw_text: str, fmt: str = "auto") -> dict[str, Any]:
    """Parse CSV or JSON exports from paid intelligence platforms (Sensor Tower, Diandian, Qimai, etc.)."""
    src = (source_name or "Custom Import").strip()
    text = (raw_text or "").strip()
    if not text:
        return {"ok": False, "error": "rawText is required (CSV or JSON)."}

    rows: list[dict[str, Any]] = []
    detected = (fmt or "auto").lower()
    if detected == "auto":
        detected = "json" if text.startswith("[") or text.startswith("{") else "csv"

    try:
        if detected == "json":
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                parsed = parsed.get("apps") or parsed.get("items") or parsed.get("data") or [parsed]
            if not isinstance(parsed, list):
                return {"ok": False, "error": "JSON must be a list of app objects."}
            rows = [r for r in parsed if isinstance(r, dict)]
        else:
            reader = csv.DictReader(io.StringIO(text))
            rows = [dict(r) for r in reader]
    except Exception as exc:
        return {"ok": False, "error": f"Failed to parse {detected}: {exc}"}

    normalized: list[dict[str, Any]] = []
    giants_removed = 0
    for r in rows[:200]:
        norm_keys = {str(k).strip().lower(): v for k, v in r.items()}
        name = str(norm_keys.get("name") or norm_keys.get("app") or norm_keys.get("app_name") or norm_keys.get("title") or "").strip()
        dev = str(norm_keys.get("developer") or norm_keys.get("publisher") or norm_keys.get("artist") or "Unknown").strip()
        if not name:
            continue
        if _is_mega_publisher(dev, name):
            giants_removed += 1
            continue
        rev = str(norm_keys.get("revenue") or norm_keys.get("mrr") or norm_keys.get("monthly_revenue") or "").strip()
        dls = str(norm_keys.get("downloads") or norm_keys.get("installs") or "").strip()
        country = str(norm_keys.get("country") or norm_keys.get("region") or "Global").strip()
        cat = str(norm_keys.get("category") or norm_keys.get("genre") or "App").strip()
        normalized.append(
            {
                "source": src,
                "name": name,
                "developer": dev,
                "country": country,
                "category": cat,
                "estimatedRevenue": rev or "N/A",
                "estimatedDownloads": dls or "N/A",
                "growthScore": 84,
            }
        )
    return {
        "ok": True,
        "source": src,
        "format": detected,
        "importedCount": len(normalized),
        "giantsFiltered": giants_removed,
        "apps": normalized,
    }


def mine_forum_pain_points(
    niche: str,
    platforms: list[str] | None = None,
    limit: int = 12,
    target_language: str | None = None,
) -> dict[str, Any]:
    """Mine real profitable user pain points from Reddit, Hacker News, GitHub Issues & web forums."""
    q_niche = (niche or "").strip()
    if len(q_niche) < 2:
        return {"ok": False, "error": "niche is required (min 2 chars)."}
    lang = normalize_platform_lang(target_language or get_platform_language())
    sel_platforms = [p.strip().lower() for p in (platforms or ["reddit", "hackernews", "github"])]
    lim = max(3, min(25, int(limit or 12)))
    per_src = max(3, min(8, lim // max(1, len(sel_platforms)) + 2))

    findings: list[dict[str, Any]] = []
    source_status: dict[str, Any] = {}

    pain_terms = ("alternative", "wish", "need", "hate", "broken", "expensive", "frustrat", "pay for", "tool for", "app for", "problem", "missing", "manual", "automat")

    def _score_text(title: str, engagement: int) -> tuple[int, int, int, int]:
        low = title.lower()
        urgency = min(98, 52 + sum(9 for t in pain_terms if t in low))
        wtp = min(96, 48 + (18 if any(w in low for w in ("pay", "price", "expensive", "saas", "revenue", "billing", "invoice", "client", "business")) else 0) + min(20, engagement // 5))
        gap = min(95, 62 + (14 if any(w in low for w in ("alternative", "wish", "missing", "no good")) else 0))
        total = round(urgency * 0.35 + wtp * 0.40 + gap * 0.25)
        return urgency, wtp, gap, total

    # 1. Hacker News Algolia (fast, open, zero auth)
    if "hackernews" in sel_platforms or "hn" in sel_platforms:
        try:
            hn_url = "https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode({"query": f"{q_niche}", "tags": "story", "hitsPerPage": per_src})
            data = _http_get_json(hn_url, timeout=10)
            kept = 0
            for hit in (data.get("hits") or [])[:per_src]:
                title = str(hit.get("title") or "").strip()
                if not title:
                    continue
                pts = int(hit.get("points") or 0)
                cmts = int(hit.get("num_comments") or 0)
                urg, wtp, gap, tot = _score_text(title, pts + cmts)
                oid = str(hit.get("objectID") or "")
                url = str(hit.get("url") or f"https://news.ycombinator.com/item?id={oid}")
                findings.append(
                    {
                        "platform": "Hacker News",
                        "title": title,
                        "translatedTitle": _translate_short(title, lang) if lang != "en" else title,
                        "url": url,
                        "engagement": pts + cmts,
                        "urgencyScore": urg,
                        "willingnessToPay": wtp,
                        "competitionGap": gap,
                        "profitabilityScore": tot,
                        "appConcept": f"Micro-SaaS / App solving: {title[:90]}",
                    }
                )
                kept += 1
            source_status["hackernews"] = {"ok": True, "count": kept}
        except Exception as exc:
            source_status["hackernews"] = {"ok": False, "error": str(exc)[:120]}

    # 2. Reddit public JSON search
    if "reddit" in sel_platforms:
        try:
            rd_url = "https://www.reddit.com/search.json?" + urllib.parse.urlencode({"q": f"{q_niche} app OR tool OR alternative", "sort": "relevance", "t": "year", "limit": per_src})
            data = _http_get_json(rd_url, timeout=10)
            kept = 0
            for child in (((data.get("data") or {}).get("children")) or [])[:per_src]:
                d = child.get("data") or {}
                title = str(d.get("title") or "").strip()
                if not title:
                    continue
                score = int(d.get("score") or 0) + int(d.get("num_comments") or 0)
                urg, wtp, gap, tot = _score_text(title, score)
                permalink = str(d.get("permalink") or "")
                findings.append(
                    {
                        "platform": f"Reddit (r/{d.get('subreddit') or 'all'})",
                        "title": title,
                        "translatedTitle": _translate_short(title, lang) if lang != "en" else title,
                        "url": f"https://www.reddit.com{permalink}" if permalink else "https://www.reddit.com",
                        "engagement": score,
                        "urgencyScore": urg,
                        "willingnessToPay": wtp,
                        "competitionGap": gap,
                        "profitabilityScore": tot,
                        "appConcept": f"Mobile/Web App addressing r/{d.get('subreddit') or 'users'}: {title[:85]}",
                    }
                )
                kept += 1
            source_status["reddit"] = {"ok": True, "count": kept}
        except Exception as exc:
            source_status["reddit"] = {"ok": False, "status": "rate_limited_or_blocked", "error": str(exc)[:120]}

    # 3. GitHub Issues search (open developer & SMB pain points)
    if "github" in sel_platforms:
        try:
            gh_url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": f"{q_niche} is:issue is:open", "sort": "reactions", "per_page": per_src})
            data = _http_get_json(gh_url, timeout=10)
            kept = 0
            for item in (data.get("items") or [])[:per_src]:
                title = str(item.get("title") or "").strip()
                if not title:
                    continue
                cmts = int(item.get("comments") or 0) + int(((item.get("reactions") or {}).get("total_count")) or 0)
                urg, wtp, gap, tot = _score_text(title, cmts)
                findings.append(
                    {
                        "platform": "GitHub Issues",
                        "title": title,
                        "translatedTitle": _translate_short(title, lang) if lang != "en" else title,
                        "url": str(item.get("html_url") or ""),
                        "engagement": cmts,
                        "urgencyScore": urg,
                        "willingnessToPay": wtp,
                        "competitionGap": gap,
                        "profitabilityScore": tot,
                        "appConcept": f"Automated App / Plugin fixing: {title[:85]}",
                    }
                )
                kept += 1
            source_status["github"] = {"ok": True, "count": kept}
        except Exception as exc:
            source_status["github"] = {"ok": False, "error": str(exc)[:120]}

    findings.sort(key=lambda x: x["profitabilityScore"], reverse=True)
    findings = findings[:lim]
    return {
        "ok": True,
        "language": lang,
        "niche": q_niche,
        "platformsChecked": sel_platforms,
        "totalPainPoints": len(findings),
        "painPoints": findings,
        "sourcesStatus": source_status,
        "note": "Public X/Facebook/IndieHackers discussions requiring login are never scraped past auth gates; use Market Intel Import or Andromeda Browser for authorized public threads.",
        "minedAt": _now_iso(),
    }


def design_app_from_revenue_goal(
    monthly_goal_usd: float,
    annual_goal_usd: float | None = None,
    budget_usd: float = 500.0,
    hours_per_week: float = 10.0,
    target_market: str = "US & LATAM",
    platform: str = "expo_rn",
    preferred_niche: str = "",
    target_language: str | None = None,
) -> dict[str, Any]:
    """Calculate exact Unit Economics and recommend 3 app concepts matched to revenue targets."""
    lang = normalize_platform_lang(target_language or get_platform_language())
    m_goal = float(monthly_goal_usd or 0)
    if m_goal <= 0 and annual_goal_usd:
        m_goal = float(annual_goal_usd) / 12.0
    if m_goal < 100 or m_goal > 5_000_000:
        return {"ok": False, "error": "monthlyGoalUsd must be between 100 and 5,000,000."}
    a_goal = float(annual_goal_usd) if (annual_goal_usd and float(annual_goal_usd) > 0) else round(m_goal * 12.0, 2)
    budget = max(0.0, float(budget_usd or 0))
    hrs = max(2.0, float(hours_per_week or 10))

    # Tier pricing logic calibrated to goal size
    if m_goal <= 3000:
        price = 9.99
        churn = 0.08
        conv = 0.045
        model = "B2C Subscription / Utility"
    elif m_goal <= 15000:
        price = 29.0
        churn = 0.055
        conv = 0.035
        model = "Prosumer / SMB Micro-SaaS"
    else:
        price = 79.0
        churn = 0.04
        conv = 0.025
        model = "B2B Vertical SaaS + Mobile"

    req_users = int(-(-m_goal // price))  # ceil
    req_monthly_new = max(1, round(req_users * churn + max(1, req_users // 6)))
    req_trials = max(10, round(req_monthly_new / conv))
    ltv = round(price / churn, 2)
    max_cac = round(ltv / 3.0, 2)
    breakeven_months = max(2, min(14, round(req_users / max(5, hrs * 1.4))))

    niche_hint = (preferred_niche or "AI productivity & SMB automation").strip()
    is_es = lang == "es"
    concepts = [
        {
            "rank": 1,
            "name": "PulseFlow Pro",
            "category": "B2B / Productivity",
            "stack": platform or "expo_rn",
            "priceMonthlyUsd": price,
            "payingUsersNeeded": req_users,
            "whyItWins": (
                f"Enfocado en {niche_hint} para {target_market}: dolor frecuente, alta retención y canal directo ASO/TikTok/WhatsApp."
                if is_es
                else f"Focused on {niche_hint} for {target_market}: urgent recurring pain, strong retention, direct ASO/content acquisition."
            ),
            "mvpFeatures": [
                "Onboarding en 30 segundos con resultado instantáneo",
                "Automatización principal con IA + notificaciones inteligentes",
                "Paywall claro con prueba de 7 días y plan anual (-35%)",
                "Dashboard de progreso y ahorro medible para el usuario",
            ]
            if is_es
            else [
                "30-second onboarding delivering immediate first value",
                "Core AI automation workflow with smart push reminders",
                "Transparent 7-day trial paywall with annual plan (-35%)",
                "Personal ROI & progress analytics dashboard",
            ],
        },
        {
            "rank": 2,
            "name": "MarketBridge AI",
            "category": "Cross-Market Utility",
            "stack": "andromeda_ios_native",
            "priceMonthlyUsd": round(price * 0.85, 2),
            "payingUsersNeeded": int(-(-m_goal // max(1, round(price * 0.85, 2)))),
            "whyItWins": (
                f"Arbitraje validado de Asia/EE. UU. adaptado localmente a {target_market} con soporte nativo Swift/iOS y moneda local."
                if is_es
                else f"Validated cross-market format localized for {target_market} with native Swift/iOS polish and regional pricing."
            ),
            "mvpFeatures": [
                "Experiencia ultra-rápida nativa iOS sin fricción",
                "Localización cultural, idioma y divisas del mercado destino",
                "Resolución directa de las 3 quejas 1★ de la app líder",
                "Compartir resultados virales para crecimiento orgánico",
            ]
            if is_es
            else [
                "Snappy native iOS experience with offline support",
                "Regional language, cultural tone, and local currency pricing",
                "Directly fixes top 3 one-star complaints of existing leaders",
                "Built-in shareable result cards for organic acquisition",
            ],
        },
        {
            "rank": 3,
            "name": "MicroOps Pocket",
            "category": "Vertical SMB SaaS",
            "stack": "expo_rn",
            "priceMonthlyUsd": round(price * 1.6, 2),
            "payingUsersNeeded": int(-(-m_goal // max(1, round(price * 1.6, 2)))),
            "whyItWins": (
                f"Menos clientes necesarios gracias a mayor ticket promedio B2B (ideal con presupuesto de ${budget:,.0f})."
                if is_es
                else f"Fewer customers needed thanks to higher B2B ticket (ideal for a ${budget:,.0f} launch budget)."
            ),
            "mvpFeatures": [
                "CRM / agenda / seguimiento automático por WhatsApp o email",
                "Reportes semanales de ingresos y alertas de clientes en riesgo",
                "Roles básicos y exportación PDF/CSV",
                "Integración lista con pagos recurrentes",
            ]
            if is_es
            else [
                "Automated client follow-ups via WhatsApp or email",
                "Weekly revenue reports & churn-risk alerts",
                "Basic team roles and PDF/CSV exports",
                "Subscription & invoice tracking ready",
            ],
        },
    ]

    questions = (
        [
            "¿Qué nicho dominas o tienes acceso más fácil a sus primeros 20 clientes?",
            "¿Prefieres volumen alto B2C ($9.99/mes) o pocos clientes B2B ($49–$79/mes)?",
            "¿En qué idiomas lanzarás primero (ES, EN, PT, FR)?",
            "¿Usarás tráfico orgánico (TikTok/ASO/SEO) o ads pagados?",
        ]
        if is_es
        else [
            "Which niche do you understand best or where can you reach your first 20 buyers?",
            "Do you prefer high-volume B2C ($9.99/mo) or lower-volume B2B ($49–$79/mo)?",
            "Which launch languages come first (EN, ES, PT, FR)?",
            "Primary growth engine: organic (ASO/TikTok/SEO) or paid ads?",
        ]
    )

    return {
        "ok": True,
        "language": lang,
        "unitEconomics": {
            "monthlyGoalUsd": round(m_goal, 2),
            "annualGoalUsd": a_goal,
            "businessModel": model,
            "suggestedMonthlyPriceUsd": price,
            "requiredPayingUsers": req_users,
            "estimatedMonthlyChurnPct": round(churn * 100, 1),
            "requiredMonthlyNewUsers": req_monthly_new,
            "requiredMonthlyTrials": req_trials,
            "estimatedTrialToPaidPct": round(conv * 100, 1),
            "estimatedLtvUsd": ltv,
            "maxCacUsd": max_cac,
            "estimatedBreakevenMonths": breakeven_months,
            "launchBudgetUsd": budget,
            "weeklyHours": hrs,
        },
        "recommendedApps": concepts,
        "clarifyingQuestions": questions,
        "roadmap90Days": [
            "Days 1–14: Validate pain point, build MVP via App Factory & run Mobile Agent QA.",
            "Days 15–30: Publish beta, create 10 short motion ads & onboard first 20 paying users.",
            "Days 31–60: Run weekly Outcome Engine experiments (cut failing channels, double winners).",
            "Days 61–90: Optimize paywall/retention, localize to #2 market & scale winning creatives.",
        ],
        "generatedAt": _now_iso(),
    }


def _load_projects() -> list[dict[str, Any]]:
    with _LOCK:
        if not PROJECTS_INDEX.exists():
            return []
        try:
            data = json.loads(PROJECTS_INDEX.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []


def _save_projects(items: list[dict[str, Any]]) -> None:
    with _LOCK:
        PROJECTS_INDEX.parent.mkdir(parents=True, exist_ok=True)
        PROJECTS_INDEX.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def scaffold_app_project(
    name: str,
    stack: str = "expo_rn",
    description: str = "",
    target_market: str = "US & LATAM",
    monetization: str = "Freemium + 7-day trial ($9.99/mo)",
    open_apis: list[str] | None = None,
    features: list[str] | None = None,
    arbitrage_source: str = "",
    monthly_goal_usd: float = 5000.0,
    is_showcase: bool = False,
) -> dict[str, Any]:
    """Generate a real multi-file app project ready for building, mobile QA, and Super Company launch."""
    clean_name = (name or "").strip()
    if len(clean_name) < 2:
        return {"ok": False, "error": "App name is required (min 2 chars)."}
    st = (stack or "expo_rn").strip().lower()
    if st not in ("andromeda_ios_native", "expo_rn", "flutter", "pwa_web"):
        return {"ok": False, "error": f"Unsupported stack '{st}'. Use andromeda_ios_native, expo_rn, flutter, or pwa_web."}

    slug = _slugify(clean_name)
    app_type_name = _pascal_case(clean_name)
    proj_dir = APPS_ROOT / slug
    proj_dir.mkdir(parents=True, exist_ok=True)

    desc = (description or f"Original high-retention app built for {target_market}.").strip()
    feats = [str(f).strip() for f in (features or [
        "30-second guided onboarding",
        "Core AI workflow automation",
        "Transparent 7-day trial paywall",
        "Real-time ROI & progress dashboard",
    ]) if str(f).strip()]
    selected_apis = []
    for api_name in (open_apis or ["Open-Meteo Weather", "Frankfurter FX Rates"]):
        match = next((a for a in OPEN_APIS_DIRECTORY if api_name.lower() in a["name"].lower()), None)
        if match:
            selected_apis.append(match)
    if not selected_apis:
        selected_apis = [OPEN_APIS_DIRECTORY[1]]

    written: list[str] = []

    def _wf(rel: str, content: str) -> None:
        fp = proj_dir / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
        written.append(rel)

    api_base = selected_apis[0]["url"]

    if st == "andromeda_ios_native":
        _wf(
            "AppBuilder.yml",
            f"version: 1\nbundleID: com.andromedaos.{re.sub(r'[^a-z0-9]', '', slug)}\n"
            f"product: {app_type_name}\nengine: Andromeda iOS Native Builder\n"
            f"targetMarket: {target_market}\n",
        )
        _wf(
            "Package.swift",
            f"""// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "{app_type_name}",
    platforms: [.iOS(.v17)],
    products: [.library(name: "{app_type_name}", targets: ["{app_type_name}"])],
    targets: [.target(name: "{app_type_name}")]
)
""",
        )
        _wf(
            f"Sources/{app_type_name}/{app_type_name}App.swift",
            f"""import SwiftUI

@main
struct {app_type_name}App: App {{
    var body: some Scene {{
        WindowGroup {{
            ContentView()
        }}
    }}
}}

struct ContentView: View {{
    @State private var showPaywall = false
    private let features = {json.dumps(feats, ensure_ascii=False)}

    var body: some View {{
        NavigationStack {{
            List {{
                Section("{clean_name}") {{
                    Text("{desc.replace('"', '')}")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }}
                Section("Core Capabilities") {{
                    ForEach(features, id: \\.self) {{ item in
                        Label(item, systemImage: "checkmark.circle.fill")
                    }}
                }}
                Section("Monetization") {{
                    Button("Start 7-Day Free Trial") {{ showPaywall = true }}
                }}
            }}
            .navigationTitle("{clean_name}")
            .sheet(isPresented: $showPaywall) {{ PaywallView() }}
        }}
    }}
}}
""",
        )
        _wf(
            f"Sources/{app_type_name}/PaywallView.swift",
            f"""import SwiftUI

struct PaywallView: View {{
    @Environment(\\.dismiss) private var dismiss
    var body: some View {{
        VStack(spacing: 16) {{
            Text("{clean_name} Pro").font(.title.bold())
            Text("{monetization.replace('"', '')}").foregroundStyle(.secondary)
            Button("Continue with 7-Day Trial") {{ dismiss() }}
                .buttonStyle(.borderedProminent)
            Button("Not now") {{ dismiss() }}.font(.footnote)
        }}.padding(24)
    }}
}}
""",
        )
        _wf(
            f"Sources/{app_type_name}/ApiClient.swift",
            f"""import Foundation

struct AndromedaApiClient {{
    static let baseURL = URL(string: "{api_base}")!

    static func fetchStatus() async throws -> Data {{
        let (data, _) = try await URLSession.shared.data(from: baseURL)
        return data
    }}
}}
""",
        )
    elif st == "expo_rn":
        _wf(
            "package.json",
            json.dumps(
                {
                    "name": slug,
                    "version": "1.0.0",
                    "main": "node_modules/expo/AppEntry.js",
                    "scripts": {"start": "expo start", "android": "expo start --android", "ios": "expo start --ios", "web": "expo start --web"},
                    "dependencies": {"expo": "~52.0.0", "react": "18.3.1", "react-native": "0.76.5"},
                },
                indent=2,
            ),
        )
        _wf(
            "app.json",
            json.dumps(
                {
                    "expo": {
                        "name": clean_name,
                        "slug": slug,
                        "version": "1.0.0",
                        "orientation": "portrait",
                        "ios": {"bundleIdentifier": f"com.andromedaos.{re.sub(r'[^a-z0-9]', '', slug)}"},
                        "android": {"package": f"com.andromedaos.{re.sub(r'[^a-z0-9]', '', slug)}"},
                    }
                },
                indent=2,
            ),
        )
        _wf(
            "App.tsx",
            f"""import React, {{ useState }} from 'react'
import {{ SafeAreaView, StatusBar }} from 'react-native'
import {{ HomeScreen }} from './src/screens/HomeScreen'
import {{ PaywallScreen }} from './src/screens/PaywallScreen'

export default function App() {{
  const [paywallOpen, setPaywallOpen] = useState(false)
  return (
    <SafeAreaView style={{{{ flex: 1, backgroundColor: '#050814' }}}}>
      <StatusBar barStyle="light-content" />
      {{paywallOpen ? (
        <PaywallScreen onClose={{() => setPaywallOpen(false)}} />
      ) : (
        <HomeScreen onOpenPaywall={{() => setPaywallOpen(true)}} />
      )}}
    </SafeAreaView>
  )
}}
""",
        )
        _wf(
            "src/api/client.ts",
            f"""// Connected via Andromeda Open APIs Directory
export const OPEN_APIS = {json.dumps(selected_apis, indent=2)}

export async function fetchPrimarySignal(): Promise<unknown> {{
  const res = await fetch('{api_base}')
  if (!res.ok) throw new Error(`HTTP ${{res.status}}`)
  return res.json()
}}
""",
        )
        _wf(
            "src/screens/HomeScreen.tsx",
            f"""import React from 'react'
import {{ ScrollView, Text, TouchableOpacity, View }} from 'react-native'

const FEATURES = {json.dumps(feats, ensure_ascii=False, indent=2)}

export function HomeScreen({{ onOpenPaywall }}: {{ onOpenPaywall: () => void }}) {{
  return (
    <ScrollView style={{{{ flex: 1, padding: 20 }}}}>
      <Text style={{{{ color: '#38bdf8', fontSize: 12, fontWeight: '700' }}}}>ANDROMEDA APP FACTORY</Text>
      <Text style={{{{ color: '#f8fafc', fontSize: 28, fontWeight: '800', marginTop: 6 }}}}>{clean_name}</Text>
      <Text style={{{{ color: '#94a3b8', fontSize: 14, marginTop: 8 }}}}>{desc.replace("'", "")}</Text>
      <View style={{{{ marginTop: 20, gap: 10 }}}}>
        {{FEATURES.map((item) => (
          <View key={{item}} style={{{{ backgroundColor: '#0f172a', padding: 14, borderRadius: 12 }}}}>
            <Text style={{{{ color: '#e2e8f0', fontSize: 14 }}}}>✓ {{item}}</Text>
          </View>
        ))}}
      </View>
      <TouchableOpacity
        onPress={{onOpenPaywall}}
        style={{{{ marginTop: 24, backgroundColor: '#10b981', padding: 16, borderRadius: 12, alignItems: 'center' }}}}
      >
        <Text style={{{{ color: '#052e16', fontWeight: '800', fontSize: 15 }}}}>Start 7-Day Free Trial</Text>
      </TouchableOpacity>
    </ScrollView>
  )
}}
""",
        )
        _wf(
            "src/screens/PaywallScreen.tsx",
            f"""import React from 'react'
import {{ Text, TouchableOpacity, View }} from 'react-native'

export function PaywallScreen({{ onClose }}: {{ onClose: () => void }}) {{
  return (
    <View style={{{{ flex: 1, padding: 24, justifyContent: 'center', gap: 14 }}}}>
      <Text style={{{{ color: '#f8fafc', fontSize: 26, fontWeight: '800' }}}}>{clean_name} Pro</Text>
      <Text style={{{{ color: '#94a3b8', fontSize: 15 }}}}>{monetization.replace("'", "")}</Text>
      <TouchableOpacity
        onPress={{onClose}}
        style={{{{ backgroundColor: '#38bdf8', padding: 16, borderRadius: 12, alignItems: 'center' }}}}
      >
        <Text style={{{{ color: '#082f49', fontWeight: '800' }}}}>Unlock Pro (7-Day Trial)</Text>
      </TouchableOpacity>
      <TouchableOpacity onPress={{onClose}} style={{{{ padding: 12, alignItems: 'center' }}}}>
        <Text style={{{{ color: '#64748b' }}}}>Back</Text>
      </TouchableOpacity>
    </View>
  )
}}
""",
        )
    elif st == "flutter":
        _wf(
            "pubspec.yaml",
            f"name: {slug.replace('-', '_')}\ndescription: \"{desc.replace('\"', '')}\"\nversion: 1.0.0+1\nenvironment:\n  sdk: '>=3.3.0 <4.0.0'\ndependencies:\n  flutter:\n    sdk: flutter\n  http: ^1.2.2\n",
        )
        _wf(
            "lib/main.dart",
            f"""import 'package:flutter/material.dart';

void main() => runApp(const AndromedaBuiltApp());

class AndromedaBuiltApp extends StatelessWidget {{
  const AndromedaBuiltApp({{super.key}});
  @override
  Widget build(BuildContext context) {{
    final features = {json.dumps(feats, ensure_ascii=False)};
    return MaterialApp(
      title: '{clean_name.replace("'", "")}',
      theme: ThemeData.dark(useMaterial3: true),
      home: Scaffold(
        appBar: AppBar(title: const Text('{clean_name.replace("'", "")}')),
        body: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text('{desc.replace("'", "")}', style: const TextStyle(fontSize: 14)),
            const SizedBox(height: 16),
            ...features.map((f) => Card(child: ListTile(leading: const Icon(Icons.check_circle), title: Text(f)))),
          ],
        ),
      ),
    );
  }}
}}
""",
        )
        _wf(
            "lib/services/api_client.dart",
            f"""import 'package:http/http.dart' as http;

class AndromedaApiClient {{
  static const String baseUrl = '{api_base}';
  Future<String> fetchPrimary() async {{
    final res = await http.get(Uri.parse(baseUrl));
    if (res.statusCode != 200) throw Exception('HTTP ${{res.statusCode}}');
    return res.body;
  }}
}}
""",
        )
    else:  # pwa_web (safe DOM APIs only — zero innerHTML)
        _wf(
            "manifest.json",
            json.dumps(
                {
                    "name": clean_name,
                    "short_name": clean_name[:12],
                    "start_url": "./index.html",
                    "display": "standalone",
                    "background_color": "#050814",
                    "theme_color": "#38bdf8",
                },
                indent=2,
            ),
        )
        _wf(
            "sw.js",
            "self.addEventListener('install', () => self.skipWaiting());\n"
            "self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));\n",
        )
        _wf(
            "styles.css",
            "body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#050814;color:#f1f5f9;padding:24px}"
            ".card{max-width:720px;margin:0 auto;background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:24px}"
            ".feat{padding:12px;border-radius:10px;background:#1e293b;margin-top:10px}"
            "button{margin-top:18px;background:#10b981;color:#052e16;border:none;padding:12px 20px;border-radius:10px;font-weight:700;cursor:pointer}",
        )
        _wf(
            "app.js",
            f"const FEATURES = {json.dumps(feats, ensure_ascii=False)};\n"
            "const list = document.getElementById('features');\n"
            "FEATURES.forEach((f) => { const d = document.createElement('div'); d.className = 'feat'; d.textContent = '✓ ' + f; list.appendChild(d); });\n"
            "document.getElementById('trialBtn').addEventListener('click', () => { document.getElementById('status').textContent = 'Trial activated in preview mode.'; });\n",
        )
        safe_title = clean_name.replace("<", "&lt;").replace(">", "&gt;")
        safe_desc = desc.replace("<", "&lt;").replace(">", "&gt;")
        _wf(
            "index.html",
            f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{safe_title}</title><link rel="manifest" href="manifest.json"><link rel="stylesheet" href="styles.css"></head>
<body><main class="card"><h1>{safe_title}</h1><p>{safe_desc}</p><div id="features"></div>
<button id="trialBtn" type="button">Start 7-Day Trial</button><p id="status"></p></main>
<script src="app.js"></script></body></html>
""",
        )

    _wf(
        "ASO_METADATA.md",
        f"# ASO Launch Metadata — {clean_name}\n\n"
        f"- **Target Market**: {target_market}\n"
        f"- **Monetization**: {monetization}\n"
        f"- **Monthly Revenue Goal**: ${monthly_goal_usd:,.2f}\n"
        f"- **Arbitrage Origin**: {arbitrage_source or 'Original pain-point discovery'}\n\n"
        f"## Positioning\n{desc}\n",
    )
    _wf(
        "README.md",
        f"# {clean_name}\n\nGenerated by **ANDROMEDA App Factory** (`{st}`).\n\n"
        f"## Connected Open APIs\n"
        + "\n".join(f"- **{a['name']}** (`{a['url']}`)" for a in selected_apis)
        + "\n\n## Core Features\n"
        + "\n".join(f"- {f}" for f in feats)
        + "\n",
    )

    meta = {
        "slug": slug,
        "name": clean_name,
        "stack": st,
        "description": desc,
        "targetMarket": target_market,
        "monetization": monetization,
        "monthlyGoalUsd": float(monthly_goal_usd or 0),
        "annualGoalUsd": round(float(monthly_goal_usd or 0) * 12, 2),
        "arbitrageSource": arbitrage_source,
        "openApis": [a["name"] for a in selected_apis],
        "features": feats,
        "files": written,
        "projectDir": str(proj_dir),
        "isShowcase": bool(is_showcase),
        "createdAt": _now_iso(),
    }
    _wf("andromeda_app.json", json.dumps(meta, ensure_ascii=False, indent=2))

    # Upsert into index
    items = [p for p in _load_projects() if p.get("slug") != slug]
    items.insert(0, meta)
    _save_projects(items)

    return {"ok": True, "app": meta, "filesWritten": len(written)}


def list_scaffolded_apps() -> dict[str, Any]:
    items = _load_projects()
    # Keep only entries whose folder still exists
    live = [p for p in items if Path(p.get("projectDir", "")).exists()]
    if len(live) != len(items):
        _save_projects(live)
    return {"ok": True, "total": len(live), "apps": live}


def get_scaffolded_app(slug: str) -> dict[str, Any]:
    clean = _slugify(slug)
    item = next((p for p in _load_projects() if p.get("slug") == clean), None)
    if not item:
        return {"ok": False, "statusCode": 404, "error": f"App '{clean}' not found."}
    pdir = Path(item.get("projectDir") or (APPS_ROOT / clean))
    previews: dict[str, str] = {}
    for rel in (item.get("files") or [])[:12]:
        fp = (pdir / rel).resolve()
        try:
            if pdir.resolve() in fp.parents and fp.is_file():
                previews[rel] = fp.read_text(encoding="utf-8", errors="ignore")[:3000]
        except Exception:
            pass
    return {"ok": True, "app": item, "filePreviews": previews}


def delete_scaffolded_app(slug: str) -> dict[str, Any]:
    clean = _slugify(slug)
    items = _load_projects()
    target = next((p for p in items if p.get("slug") == clean), None)
    if not target:
        return {"ok": False, "statusCode": 404, "error": f"App '{clean}' not found."}
    pdir = Path(target.get("projectDir") or (APPS_ROOT / clean))
    if pdir.exists() and APPS_ROOT.resolve() in pdir.resolve().parents:
        shutil.rmtree(pdir, ignore_errors=True)
    _save_projects([p for p in items if p.get("slug") != clean])
    return {"ok": True, "deleted": clean}


def launch_app_super_company(
    slug: str,
    auto_refresh_hours: int = 168,
    bot_count: int = 6,
    target_language: str | None = None,
) -> dict[str, Any]:
    """Connect an App Factory project to Super Company Builder + Andromeda Outcome Engine."""
    res = get_scaffolded_app(slug)
    if not res.get("ok"):
        return res
    app = res["app"]
    lang = normalize_platform_lang(target_language or get_platform_language())

    goal_text = (
        f"Launch and scale mobile app '{app['name']}' ({app['stack']}) in {app['targetMarket']}. "
        f"Value prop: {app['description']}. Monetization: {app['monetization']}. "
        f"Monthly revenue target: ${app['monthlyGoalUsd']:,.0f}. Build Product, ASO, Motion Ads, Sales, Support & ROI Finance teams."
    )

    company_name = f"{app['name']} Studio"

    # 1. Start Super Company autonomous pipeline with auto bot deployment on disk
    company_job: dict[str, Any] = {}
    try:
        from freefall.super_company_builder import start_super_company_job

        company_job = start_super_company_job(
            goal=goal_text,
            company_name=company_name,
            bot_count=max(4, min(10, int(bot_count or 6))),
            refresh_hours=max(24, int(auto_refresh_hours or 168)),
            target_language=lang,
            auto_deploy_bots=True,
        )
    except Exception as exc:
        company_job = {"ok": False, "error": str(exc)}

    # 2. Reuse existing active Outcome for this app_slug or create a new one
    outcome_res: dict[str, Any] = {}
    outcome_reused = False
    try:
        from freefall.outcome_engine import create_outcome, list_outcomes

        existing_list = (list_outcomes(app_slug=app["slug"]).get("outcomes") or [])
        active_existing = next((o for o in existing_list if str(o.get("status") or "active") == "active"), None)
        if active_existing:
            outcome_res = {"ok": True, "outcome": active_existing, "reused": True}
            outcome_reused = True
        else:
            outcome_res = create_outcome(
                app_slug=app["slug"],
                company_slug=_slugify(company_name),
                title=f"{app['name']} — ${app['monthlyGoalUsd']:,.0f}/mo MRR",
                metric_name="MRR (USD)",
                target_value=float(app["monthlyGoalUsd"] or 5000.0),
                current_value=0.0,
                unit="USD",
                horizon_days=90,
            )
    except Exception as exc:
        outcome_res = {"ok": False, "error": str(exc)}

    job_id = str(company_job.get("jobId") or "") if isinstance(company_job, dict) else ""
    msg = (
        f"Super Empresa '{company_name}' lanzada (job {job_id}) + objetivo ${app['monthlyGoalUsd']:,.0f}/mes "
        f"({'reutilizado' if outcome_reused else 'creado'})."
        if lang == "es"
        else f"Launched Super Company '{company_name}' (job {job_id}) + ${app['monthlyGoalUsd']:,.0f}/mo target "
        f"({'reused' if outcome_reused else 'created'})."
    )
    return {
        "ok": bool(company_job.get("ok")),
        "appSlug": app["slug"],
        "jobId": job_id,
        "companyName": company_name,
        "goal": goal_text,
        "outcomeReused": outcome_reused,
        "superCompany": company_job,
        "outcome": outcome_res.get("outcome") if isinstance(outcome_res, dict) else None,
        "message": msg,
        "error": company_job.get("error") if not company_job.get("ok") else None,
    }
