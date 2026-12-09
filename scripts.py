"""Scripts for YOU to read and record (Nov 29).

The AI researches a tips topic (Google Search, so the tips are real and current), then writes a long-video script in
the same style as the long-video maker (Vexies-style: warning hook with stakes, numbered tips with links between them,
a mid-video subscribe joke, a heartfelt outro). Every part has:
  say    - the lines you read out loud
  record - the gameplay to capture for that part (what to show on screen while you say it)
plus a title, description with chapters, tags and the sources the tips came from.

Saved to the site (scripts.json on gh-pages) -> Long videos -> "Scripts to record".
Runs: once a day by itself (a new topic), or when you ask on the site ("script: <topic>" issue / workflow_dispatch).
Nothing posts. No money spent (Google's free AI quota).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = os.environ.get("GITHUB_REPOSITORY", "inballin15/Gtaclip-cloud")
GAME = os.environ.get("SCRIPT_GAME", "GTA 6")
KEEP = 30           # newest scripts kept on the site
WPS = 2.6           # a person reads about 2.6 words a second on camera


def log(m: str) -> None:
    print(f"[{time.strftime('%H:%M:%SZ', time.gmtime())}] {m}", flush=True)


def git(*a: str, inp: bytes | None = None, env: dict | None = None) -> str:
    r = subprocess.run(["git", *a], input=inp, capture_output=True, env={**os.environ, **(env or {})})
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[:400])
    return r.stdout.decode().strip()


def _models(key: str) -> list[str]:
    sys.path.insert(0, str(ROOT))
    try:
        import viral
        ms = list(viral.gemini_models(key, log))
    except Exception:  # noqa: BLE001
        ms = []
    ms = ms or ["gemini-3-flash-preview", "gemini-3.1-flash-lite-preview"]
    for extra in ("gemini-2.5-flash", "gemini-flash-latest"):   # (their free web-search limit is separate)
        if extra not in ms:
            ms.append(extra)
    return sorted(ms, key=lambda m: "lite" in m)


def _json_from(txt: str):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", txt, re.S) or re.search(r"(\{.*\})", txt, re.S)
    return json.loads(m.group(1)) if m else None


def ask(prompt: str, name: str, search: bool = True, tries: int = 6, no_fallback: bool = False):
    """One Gemini request with Google Search (so tips are real) -> (json, sources). Waits out 'busy' answers."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        log("no Gemini key")
        return None, []
    models = _models(key)
    for attempt in range(tries):
        wait = 0
        for model in models:
            body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}}
            if search:
                body["tools"] = [{"google_search": {}}]
            try:
                req = urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                    data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=240) as r:
                    res = json.loads(r.read())
                cand = res["candidates"][0]
                txt = "".join(p.get("text", "") for p in cand["content"]["parts"])
                src = []
                for ch in (cand.get("groundingMetadata") or {}).get("groundingChunks") or []:
                    w = ch.get("web") or {}
                    if w.get("uri"):
                        src.append({"title": w.get("title") or "", "url": w["uri"]})
                out = _json_from(txt)
                if out:
                    return out, src
                log(f"{name} ({model}): answer wasn't JSON")
            except urllib.error.HTTPError as e:
                d = ""
                try:
                    d = e.read().decode()[:1500]
                except Exception:  # noqa: BLE001
                    pass
                m = re.search(r'"retryDelay":\s*"(\d+)', d)
                if e.code in (429, 503):
                    wait = max(wait, int(m.group(1)) + 2 if m else 30)
                    if search and attempt >= 1 and not no_fallback:   # web search has its own (small) free limit
                        search = False
                        log(f"{name}: web search is at its free limit - writing from what the AI knows")
                    if "PerDay" in d:
                        log(f"{name}: today's free AI limit on {model}")
                if e.code == 400 and search and "tool" in d.lower():
                    search = False   # this model can't search: write from what it knows (sources stay empty)
                log(f"{name} ({model}): HTTP {e.code} {re.sub(r'\s+', ' ', d)[:160]}")
            except Exception as e:  # noqa: BLE001
                wait = max(wait, 15)
                log(f"{name} ({model}): {str(e)[:100]}")
        if not wait:
            break
        log(f"{name}: AI busy - waiting {min(wait, 120)}s")
        time.sleep(min(wait, 120))
    return None, []


UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def _get(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(2_000_000).decode("utf-8", "replace")


def _text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|nav|footer|header|noscript|svg)[^>]*>.*?</\1>", " ", html)
    t = re.sub(r"(?s)<[^>]+>", " ", html)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"&#39;|&rsquo;|&lsquo;", "'", t)
    t = re.sub(r"&quot;|&ldquo;|&rdquo;", '"', t)
    return re.sub(r"\s+", " ", t).strip()


def research(topic: str) -> list[dict]:
    """Our own web lookup (when the AI's search is at its free limit): search results -> the pages' text.
    Returns [{"title", "url", "text"}] - the script is written ONLY from these."""
    q = f"{GAME} {topic or 'tips and tricks'} guide"
    urls = []
    bad = ("youtube.com", "tiktok.com", "facebook.com", "instagram.com", "x.com/", "twitter.com", "bing.com", "duckduckgo.com",
           "microsoft.com", "google.com")

    def add(u, title):
        u = urllib.parse.unquote(re.search(r"uddg=([^&]+)", u).group(1)) if "uddg=" in u else u
        if u.startswith("http") and not any(b in u for b in bad) and u not in [x[0] for x in urls]:
            urls.append((u, _text(title)))
    for name, url, pat in (
            ("duckduckgo", "https://html.duckduckgo.com/html/?q=", r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>'),
            ("duckduckgo lite", "https://lite.duckduckgo.com/lite/?q=", r"<a[^>]+href=\"([^\"]+)\"[^>]*class='result-link'[^>]*>(.*?)</a>"),
            ("bing", "https://www.bing.com/search?setlang=en&q=", r'<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>')):
        try:
            h = _get(url + urllib.parse.quote(q))
            n0 = len(urls)
            for m in re.finditer(pat, h, re.S):
                add(m.group(1), m.group(2))
            log(f"{name}: {len(urls) - n0} results")
        except Exception as e:  # noqa: BLE001
            log(f"{name}: {str(e)[:80]}")
        if len(urls) >= 8:
            break
    try:   # the GTA wiki (fandom): open lookup service, facts about the game
        api = "https://gta.fandom.com/api.php?"
        j = json.loads(_get(api + urllib.parse.urlencode({"action": "query", "list": "search", "format": "json", "srlimit": 8,
                                                          "srsearch": f"Grand Theft Auto VI {topic or 'gameplay'}"})))
        hits = [h["title"] for h in j.get("query", {}).get("search", [])]
        log(f"GTA wiki: {len(hits)} pages")
        for t in hits[:6]:
            try:
                pj = json.loads(_get(api + urllib.parse.urlencode({"action": "parse", "page": t, "prop": "text", "format": "json",
                                                                   "redirects": 1})))
                body = _text(pj.get("parse", {}).get("text", {}).get("*", ""))
                urls.append(("https://gta.fandom.com/wiki/" + urllib.parse.quote(t.replace(" ", "_")), t, body))
            except Exception:  # noqa: BLE001
                pass
    except Exception as e:  # noqa: BLE001
        log(f"GTA wiki: {str(e)[:80]}")
    try:   # Reddit: what players are actually talking about
        j = json.loads(_get("https://www.reddit.com/r/GTA6/search.json?" + urllib.parse.urlencode(
            {"q": topic or "tips", "restrict_sr": 1, "sort": "top", "t": "month", "limit": 8})))
        for c in j.get("data", {}).get("children", []):
            d = c.get("data", {})
            body = (d.get("selftext") or "").strip()
            if len(body) > 200:
                urls.append(("https://www.reddit.com" + d.get("permalink", ""), d.get("title", ""), body))
    except Exception as e:  # noqa: BLE001
        log(f"reddit: {str(e)[:80]}")
    out = []
    for item in urls[:14]:
        if len(out) >= 7:
            break
        u, title = item[0], item[1]
        try:
            txt = item[2] if len(item) > 2 else _text(_get(u))
        except Exception:  # noqa: BLE001
            continue
        if not re.search(r"(?i)gta\s*(6|vi)|grand theft auto vi|leonida|vice city", txt) or len(txt) < 400:
            continue
        out.append({"title": title[:120], "url": u, "text": txt[:6000]})
    log(f"looked up {len(out)} pages for '{q}'")
    return out


# the 90-day plan's Tuesday guides (Playbook, Dec 7 2026), in order; the next one not written yet is picked
PLAN = ["fastest ways to make money right now", "best cars and where to find them", "hidden things and easter eggs in Leonida",
        "best settings for PS5 and Xbox", "beginner mistakes to avoid", "best properties and businesses to buy",
        "heist guide", "every weapon ranked", "online news and what's coming next", "how to lose a wanted level fast",
        "small details that make the game insane"]


def plan_topic(done: list[dict]) -> str:
    had = " | ".join((str(x.get("plan") or "") + " " + str(x.get("topic") or "")).lower() for x in done)
    for t in PLAN:
        if t not in had:
            return t
    return ""


def write(topic: str, done_titles: list[str]) -> dict | None:
    today = time.strftime("%B %d, %Y", time.gmtime())
    prompt = (
        f"Today is {today}. You write a YouTube TIPS & TRICKS script for {GAME} that the creator will READ OUT LOUD "
        "himself (voiceover) while showing gameplay he records. First SEARCH the web for what players are actually "
        f"searching for and struggling with in {GAME} right now, and for accurate, current tips (patch notes, guides, "
        "Reddit, wikis). Every tip must be real and correct for the current version - never invent prices, places, "
        "mechanics or numbers. If you are not sure something is true, leave it out.\n"
        + (f"TOPIC the creator wants: {topic}\n" if topic else
           "Pick the TOPIC yourself: the most searched, most useful one right now that a gameplay tips video can "
           "show (money, early game mistakes, hidden features, best cars/weapons, settings, missable things...).\n")
        + (("Don't repeat these earlier scripts: " + " | ".join(done_titles[:20]) + "\n") if done_titles else "")
        + "STYLE (copy the biggest GTA guide channels, e.g. Vexies): an INTRO whose first line is a warning with "
        f"stakes ('Do not start your next mission until you watch this' / 'Stop playing {GAME} until you know these'), "
        "then why it matters, then the promise with the exact count ('I'm going through N tips I wish I knew'), then "
        "a tease that it goes from something useful 'all the way to' the biggest one. Then 6-10 TIPS. Each tip's first "
        "line says its number with a link from the LAST tip's subject - a different link every time, never the same phrase twice ('Now that your cash is safe, tip number two...', 'Speaking of cars, number three...'). Strongest "
        "tip near the end, say it's the most important. ONCE, at the start of a tip about halfway through, a playful "
        "subscribe joke ('The biggest mistake you can make is not subscribing. Nah, I'm kidding - but subscribe "
        f"anyway, this channel covers everything {GAME}.'). OUTRO: a short heartfelt line + subscribe for more.\n"
        "WRITE FOR SPEAKING: casual, energetic, short sentences, 'you', contractions, numbers as words, no emojis, "
        "no stage directions inside the lines. 2-5 lines per tip, each line 8-24 words. Whole video 7-11 minutes.\n"
        "For EVERY part also write RECORD: exactly what gameplay to capture so the screen matches the words "
        "(where to go, what to do, what menu to open, what to show up close), 1-2 short sentences, practical.\n"
        f"TITLE like the top {GAME} guide channels: number + strong claim + one or two CAPS words + '({GAME})', max 70 "
        "characters, true to the script. THUMBNAIL: 2-4 big words + the moment to screenshot. DESCRIPTION: line 1 a short "
        f"urgent hook ending in '...', line 2 'The ULTIMATE {GAME} <topic> Guide (NO SPOILERS)' (only if no story "
        "spoilers), then one sentence. 6 tags.\n"
        "HOOK: the intro's first 2-3 lines must land the stakes inside the first 15 seconds of reading.\n"
        "CURIOSITY: about every 2 minutes of reading (every 2-3 tips) end a tip with one line that teases something "
        "coming later ('and the next one saves you the most money'), never a lie about what's coming.\n"
        "Also write: TITLES - 10 different title options, each under 60 characters, no clickbait the video doesn't "
        "deliver. THUMBNAILS - 3 concepts (the moment to screenshot, 3-4 word text, colors, emotion). 15 TAGS. "
        "3 HASHTAGS. SHORTS - 5 YouTube Shorts scripts cut from this script, each under 45 seconds read aloud (max 90 "
        "words): a hook of 2 seconds (max 6 words, no emoji), the main idea, and a last line that leads straight back "
        "into the hook so it loops.\n"
        "Answer with ONLY this JSON (no other text):\n"
        '{"topic": "", "title": "", "titles": [""], "thumbnail": {"text": "", "shot": ""}, '
        '"thumbnails": [{"shot": "", "text": "", "colors": "", "emotion": ""}], "description": "", "tags": [""], '
        '"hashtags": [""], "shorts": [{"hook": "", "say": ["line"], "loop": "last line"}], '
        '"parts": [{"kind": "intro|tip|outro", "n": 0, "title": "2-5 word on-screen title", '
        '"say": ["line", "line"], "record": "what to capture"}]}')
    out, src = ask(prompt, "writing the script (AI web search)", search=True, tries=2, no_fallback=True)
    if isinstance(out, dict) and out.get("parts") and src:
        return tidy(out, src)
    pages = research(topic)   # the AI's search is at its limit: look it up ourselves
    if len(pages) < 2:
        log("couldn't look up enough real tips right now - not writing a made-up script")
        return None
    srcs = "\n\n".join(f"SOURCE {i + 1} ({p['url']}): {p['text']}" for i, p in enumerate(pages))
    p2 = (prompt.replace("First SEARCH the web for what players are actually searching for and struggling with in "
                         f"{GAME} right now, and for accurate, current tips (patch notes, guides, Reddit, wikis).",
                         "Use ONLY the SOURCES below (current guides and player posts).")
          + "\nIMPORTANT: every tip, number, place and mechanic must come from the SOURCES. Don't add anything they "
          "don't say. If the sources only support 5 good tips, write 5.\n\nSOURCES:\n" + srcs)
    out, _ = ask(p2, "writing the script (from looked-up pages)", search=False)
    if not isinstance(out, dict) or not out.get("parts"):
        return None
    return tidy(out, [{"title": p["title"], "url": p["url"]} for p in pages])


def tidy(s: dict, src: list[dict]) -> dict:
    parts, n = [], 0
    for p in s.get("parts") or []:
        say = [re.sub(r"\s+", " ", str(x)).strip() for x in (p.get("say") or []) if str(x).strip()]
        if not say:
            continue
        kind = p.get("kind") if p.get("kind") in ("intro", "tip", "outro") else "tip"
        if kind == "tip":
            n += 1
        parts.append({"kind": kind, "n": n if kind == "tip" else 0, "title": str(p.get("title") or "").strip()[:40],
                      "say": say, "record": str(p.get("record") or "").strip()})
    # the count in the title / intro must match the tips (the AI often says 7 and writes 6)
    W = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
    def fixn(txt: str, cap: bool = False) -> str:
        def rep(m):
            w = m.group(0)
            if w.isdigit():
                return str(n) if 3 <= int(w) <= 15 else w
            if w.lower() in W[3:] and n < len(W):
                r = W[n]
                return r.upper() if w.isupper() else r.title() if w[0].isupper() else r
            return w
        return re.sub(r"\b(\d+|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b(?=\s+(?:\w+\s+){0,3}?(?:tips?|ways?|things?|mistakes?|secrets?|tricks?))",
                      rep, txt, flags=re.I)
    s["title"] = fixn(str(s.get("title") or ""))
    if s["title"].lower().count(GAME.lower()) > 1:   # "... in GTA 6 (GTA 6)" -> "... in GTA 6"
        s["title"] = re.sub(r"\s*\(" + re.escape(GAME) + r"\)\s*$", "", s["title"], flags=re.I)
    for p in parts:
        if p["kind"] == "intro":
            p["say"] = [fixn(x) for x in p["say"]]
    # chapters from the reading time
    t, ch = 0.0, []
    for p in parts:
        p["at"] = int(t)
        ch.append(f"{int(t // 60)}:{int(t % 60):02d} " + ("Intro" if p["kind"] == "intro" else "Outro" if p["kind"] == "outro"
                                                          else f"Tip #{p['n']} - {p['title']}"))
        t += sum(len(x.split()) for x in p["say"]) / WPS + 4   # + a few seconds of gameplay between parts
    desc = str(s.get("description") or "").strip()
    if ch and "Timestamps" not in desc:
        desc += "\n\nTimestamps:\n" + "\n".join(ch)
    seen, srcs = set(), []
    for x in src:
        if x["url"] not in seen:
            seen.add(x["url"])
            srcs.append(x)
    words = sum(len(x.split()) for p in parts for x in p["say"])
    return {"id": "s" + time.strftime("%Y%m%d%H%M", time.gmtime()), "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "game": GAME, "topic": str(s.get("topic") or "").strip(), "title": str(s.get("title") or "").strip()[:100],
            "thumbnail": s.get("thumbnail") or {}, "description": desc, "tags": [str(x) for x in (s.get("tags") or [])][:15],
            "titles": [str(x).strip() for x in (s.get("titles") or []) if str(x).strip() and len(str(x)) <= 70][:10],
            "thumbnails": [x for x in (s.get("thumbnails") or []) if isinstance(x, dict)][:3],
            "hashtags": ["#" + re.sub(r"[^\w]", "", str(x)) for x in (s.get("hashtags") or []) if str(x).strip()][:3],
            "shorts": [{"hook": str(x.get("hook") or "").strip()[:60], "say": [str(y).strip() for y in (x.get("say") or []) if str(y).strip()],
                        "loop": str(x.get("loop") or "").strip()} for x in (s.get("shorts") or []) if isinstance(x, dict) and x.get("say")][:5],
            "parts": parts, "tips": n, "words": words, "minutes": round(t / 60, 1), "sources": srcs[:12]}


def publish(entry: dict) -> None:
    for attempt in range(8):
        git("fetch", "-q", "--depth=1", "origin", "+gh-pages:refs/remotes/origin/gh-pages")
        base = git("rev-parse", "origin/gh-pages")
        try:
            cur = json.loads(git("show", "origin/gh-pages:scripts.json"))
        except Exception:  # noqa: BLE001
            cur = {"scripts": []}
        items = [x for x in cur.get("scripts", []) if x.get("id") != entry["id"] and x.get("sources")]   # never keep unsourced
        items.insert(0, entry)
        seen, uniq = set(), []   # Dec 9: one script per plan topic (the bug above left 3 "make money" ones)
        for x in items:
            if x.get("plan") and x["plan"] in seen:
                continue
            seen.add(x.get("plan")) if x.get("plan") else None
            uniq.append(x)
        items = uniq
        blob = git("hash-object", "-w", "--stdin", inp=json.dumps(
            {"updated": entry["made"], "scripts": items[:KEEP]}, indent=1, ensure_ascii=False).encode())
        idx = {"GIT_INDEX_FILE": "/tmp/idx-scripts"}
        Path("/tmp/idx-scripts").unlink(missing_ok=True)
        git("read-tree", base, env=idx)
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},scripts.json", env=idx)
        tree = git("write-tree", env=idx)
        c = git("-c", "user.name=gtaclip-bot", "-c", "user.email=gtaclip-bot@users.noreply.github.com",
                "commit-tree", tree, "-p", base, "-m", f"script {entry['id']}")
        try:
            git("push", "-q", "origin", f"{c}:refs/heads/gh-pages")
            log(f"on the site: {entry['title']}")
            return
        except RuntimeError as e:
            log(f"site changed, retrying ({attempt + 1}): {str(e)[:80]}")
            time.sleep(3 + 3 * attempt)
    raise RuntimeError("couldn't publish")


def main() -> None:
    topic = os.environ.get("SCRIPT_TOPIC", "").strip()
    try:   # Dec 9 bug: gh-pages wasn't fetched yet here, so this was always empty -> the same plan topic every day
        git("fetch", "-q", "--depth=1", "origin", "+gh-pages:refs/remotes/origin/gh-pages")
        allx = json.loads(git("show", "origin/gh-pages:scripts.json")).get("scripts", [])
    except Exception:  # noqa: BLE001
        allx = []
    done = [x.get("title", "") for x in allx]
    plan = "" if topic else plan_topic(allx)
    if plan:
        topic = plan
        log(f"next topic from the 90-day plan: {plan}")
    if os.environ.get("SCRIPT_LOCAL"):
        print(json.dumps(write(topic, done), indent=1)[:6000])
        return
    entry = write(topic, done)
    if entry and plan:
        entry["plan"] = plan
    if not entry:
        log("the AI couldn't write a script right now (busy or daily limit) - try again later")
        sys.exit(1)
    log(f"{entry['title']} - {entry['tips']} tips, ~{entry['minutes']} min, {len(entry['sources'])} sources")
    publish(entry)


if __name__ == "__main__":
    main()
