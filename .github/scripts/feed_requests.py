"""Turns each Firestore feed request into a pull request and notifies Telegram.

Private data (name, email, details) goes to Telegram only, never to the public repository.
"""
import hashlib, html, json, os, re, subprocess, sys, time, urllib.request
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import firebase_admin
from firebase_admin import auth, credentials, firestore

from apply_requests import key

CATEGORIES = ["Astronomy", "Biology", "Biotechnology", "Chemistry", "Earth Science", "Ecology",
              "Environmental Science", "General Science", "Genetics", "Health", "Marine Science",
              "Mathematics", "Medicine", "Physics", "Psychology", "Space Science", "Technology",
              "Urban Studies"]
MAX_OPEN = 3  # open pull requests allowed per account


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def clean(value, limit):
    """One line, no control characters, limited length."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(value)).split())[:limit]


def https(value):
    u = urlparse(value)
    return u.scheme == "https" and "." in (u.hostname or "") and not any(c.isspace() for c in value)


def fetch_start(url):
    req = urllib.request.Request(url, headers={"User-Agent": "DailyScience/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read(65536).decode("utf-8", "replace"), r.headers.get_content_type()


def check_feed(url):
    """Returns (feed_type, note for the maintainer)."""
    try:
        head, _ = fetch_start(url)
    except Exception as e:
        return "rss2", f"could not be opened ({type(e).__name__}), check by hand"
    if re.search(r"<rss[\s>]", head):
        return "rss2", "OK (RSS 2.0)"
    if re.search(r"<feed[\s>]", head):
        return "atom", "OK (Atom)"
    return "rss2", "does not look like RSS 2.0 or Atom, check by hand"


def code(uid):  # must match siteCode() in Verify.kt
    return "ds-" + hashlib.sha256(f"daily-science:{uid}".encode()).hexdigest()[:16]


def host_of(url):
    return (urlparse(url).hostname or "").removeprefix("www.")


def page(url, host, problems):
    """Text of an https page. Tries three times and records why it failed."""
    reason = ""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DailyScience/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                if urlparse(r.geturl()).scheme != "https" or host_of(r.geturl()) != host:
                    problems.append(f"{url} redirected to {r.geturl()}")
                    return ""
                return r.read(524288).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""
            reason = f"HTTP {e.code}"
        except Exception as e:
            reason = type(e).__name__
        time.sleep(5 * (attempt + 1))
    problems.append(f"{url} failed: {reason}")
    return ""


def ownership(uid, website, feed):
    """Returns (verified, note). The app's own result is never trusted."""
    host, root, token = host_of(website), f"https://{urlparse(website).hostname}", code(uid)
    problems = []
    home = page(f"{root}/", host, problems)
    owns = token in page(f"{root}/.well-known/daily-science.txt", host, problems).split() or any(
        "daily-science" in tag and token in tag for tag in re.findall(r"<meta\b[^>]*>", home, re.I))
    if not owns:
        why = "; ".join(problems) or f"homepage loaded, {len(home)} characters"
        return False, f"NOT VERIFIED (code {token} not found on {host}; {why})"
    if feed and not (host_of(feed) == host or host_of(feed).endswith("." + host)):
        links = {urljoin(root, html.unescape(x)).rstrip("/") for x in re.findall(r"""href=["']([^"']+)""", home)}
        if feed.rstrip("/") not in links:
            return False, f"NOT VERIFIED ({host} is owned, but the feed is elsewhere and the homepage does not link to it)"
    return True, f"VERIFIED ({host})"


def slug(name, website):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return (s or re.sub(r"[^a-z0-9]+", "-", urlparse(website).hostname.lower()).strip("-"))[:60]


def build(d, feeds, now):
    """Returns (public request, title, notes). Raises ValueError when the data is not acceptable."""
    if d.get("type") == "remove":
        entry = next((f for f in feeds if f["id"] == d.get("feed_id")), None)
        if not entry or entry["id"] == "bioscience":
            raise ValueError("unknown feed")
        status = d.get("action")
        if status not in ("deprecated", "paused"):
            raise ValueError("unknown action")
        verb = "Remove" if status == "deprecated" else "Pause"
        return ({"action": "status", "feed_id": entry["id"], "status": status},
                f"{verb} feed: {entry['name']}", [f"Website: {entry['website_url']}"])
    if d.get("type") != "add":
        raise ValueError("old app version or unknown request type")
    name = clean(d.get("name", ""), 80)
    website, feed, logo = (str(d.get(k, "")).strip() for k in ("website", "feed", "logo"))
    cats = [c for c in CATEGORIES if c in d.get("categories", [])]
    language, country = str(d.get("language", "")), str(d.get("country", ""))
    poll, most = d.get("poll"), d.get("max")
    if not name or not cats:
        raise ValueError("name or category is missing")
    if not (https(website) and https(feed) and (not logo or https(logo))) or max(map(len, (website, feed, logo))) > 300:
        raise ValueError("URLs must be https")
    if not re.fullmatch("[a-z]{2}", language) or not re.fullmatch("[A-Z]{2}", country):
        raise ValueError("bad language or country")
    if type(poll) is not int or not 15 <= poll <= 180 or type(most) is not int or not 1 <= most <= 1000:
        raise ValueError("number out of range")
    listed = next((f for f in feeds if key(f["feed_url"]) == key(feed)), None)
    update = bool(listed) and listed.get("status") == "active"
    if update and (listed["id"] == "bioscience" or host_of(listed["website_url"]) != host_of(website)):
        raise ValueError("this feed is already listed")
    feed_type, feed_note = check_feed(feed)
    notes = [f"Feed check: {feed_note}"]
    if listed and host_of(listed["website_url"]) != host_of(website):
        notes.append(f"Warning: previously listed under {listed['website_url']}")
    if logo:
        try:
            ok = fetch_start(logo)[1].startswith("image/")
        except Exception:
            ok = False
        notes.append(f"Logo check: {'OK' if ok else 'not reachable or not an image'}")
    entry = {
        "id": slug(name, website), "name": name, "website_url": website, "logo_url": logo,
        "feed_url": feed, "feed_type": feed_type, "status": "active", "categories": cats,
        "language": language, "country": country,
        "submission": {"submitted_by": "daily-science-app", "approved_at": now, "pr_number": 0},
        "ingestion": {"poll_interval_minutes": poll, "max_items_per_fetch": most,
                      "allow_full_text_scrape": d.get("full") is True, "require_canonical_link": d.get("canonical") is not False},
    }
    return {"action": "add", "entry": entry}, f"{'Update' if update else 'Add'} feed: {name}", notes


def check_pending(request, branches, owner, verified):
    """Refuses a second request while one for the same feed waits for review."""
    for b in branches:
        try:
            other = json.loads(run("git", "show", f"origin/{b}:requests/{b.removeprefix('request/')}.json"))
        except (subprocess.CalledProcessError, ValueError):
            continue
        same_owner = b.startswith(f"request/{owner}-")
        if request["action"] == "add" and other["action"] == "add":
            proven = other["entry"]["submission"].get("ownership_verified")
            same = key(other["entry"]["feed_url"]) == key(request["entry"]["feed_url"])
            # an unverified request from someone else must not block the real owner
            duplicate = same and (same_owner or proven or not verified)
        else:
            duplicate = same_owner and other == request
        if duplicate:
            raise ValueError("a request for this feed is already waiting for review")


def open_pr(branch, path, request, title, notes):
    found = json.loads(run("gh", "pr", "list", "--head", branch, "--state", "all", "--json", "url"))
    if found:
        return found[0]["url"]

    def save(message):
        os.makedirs("requests", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(request, f, indent=2, ensure_ascii=False)
            f.write("\n")
        run("git", "add", path)
        run("git", "commit", "-m", message)
        run("git", "push", "--force", "origin", branch)

    run("git", "checkout", "-f", "-B", branch, "origin/main")
    try:
        save(title)
        body = ("Sent from the Daily Science app. **Merge to approve, close to reject.**\n\n"
                + "\n".join(f"- {n}" for n in notes)
                + f"\n\n```json\n{json.dumps(request, indent=2, ensure_ascii=False)}\n```")
        url = run("gh", "pr", "create", "--base", "main", "--head", branch,
                  "--title", title.replace("@", "(at)"), "--body", body)
        number = int(url.rsplit("/", 1)[1])
        if request["action"] == "add":
            request["entry"]["submission"]["pr_number"] = number
            save(f"Record PR number {number}")
        return url
    finally:
        run("git", "checkout", "-f", "main")


def account_note(uid, data):
    try:
        user = auth.get_user(uid)
        mail = user.email or "no email"
        note = f"Account: {mail} ({'verified' if user.email_verified else 'NOT verified'})"
        site = data.get("website", "")
        host = (urlparse(site).hostname or "").removeprefix("www.")
        domain = mail.rsplit("@", 1)[-1].lower()
        if host and user.email_verified:
            match = host == domain or host.endswith("." + domain)
            note += f"\nAccount domain matches website: {'yes' if match else 'NO, verify ownership'}"
        return note
    except Exception:
        return "Account: could not be checked"


def telegram(text):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    body = json.dumps({"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text[:4000],
                       "disable_web_page_preview": True}).encode()
    urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": "application/json"}), timeout=15)


def handle(doc):
    d = doc.to_dict()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open("feeds.json", encoding="utf-8") as f:
        feeds = json.load(f)["feeds"]
    owner = hashlib.sha256(doc.id.encode()).hexdigest()[:12]
    stamp = int(d["at"].timestamp())
    branch = f"request/{owner}-{stamp}"
    details = dict(d)
    if d.get("type") == "remove":
        entry = next((f for f in feeds if f["id"] == d.get("feed_id")), {})
        details["website"] = entry.get("website_url", "")
    who = (f"From: {d.get('first', '')} {d.get('last', '')}\nEmail: {d.get('email', '')}\n"
           f"{account_note(doc.id, details)}\nDetails: {d.get('details', '')}")
    try:
        open_prs = json.loads(run("gh", "pr", "list", "--state", "open", "--limit", "200", "--json", "headRefName"))
        mine = [p["headRefName"] for p in open_prs if p["headRefName"].startswith(f"request/{owner}-")]
        if branch not in mine and len(mine) >= MAX_OPEN:
            raise ValueError("this account already has too many open requests")
        request, title, notes = build(d, feeds, now)
        adding = request["action"] == "add"
        verified, note = ownership(doc.id, details.get("website", "").strip(),
                                   request["entry"]["feed_url"] if adding else "")
        notes.insert(0, f"Ownership: {note}")
        if adding:
            request["entry"]["submission"]["ownership_verified"] = verified
        if not verified:
            title = f"[UNVERIFIED] {title}"
        if "Update feed: " in title and not verified:
            raise ValueError("this feed is listed; only a verified owner can update it")
        pending = [p["headRefName"] for p in open_prs
                   if p["headRefName"].startswith("request/") and p["headRefName"] != branch]
        check_pending(request, pending, owner, verified)
    except ValueError as e:
        telegram(f"Feed request not accepted: {e}\n\n{who}\nFeed: {d.get('feed') or d.get('feed_id', '')}")
    else:
        url = open_pr(branch, f"requests/{owner}-{stamp}.json", request, title, notes)
        telegram(f"{title}\n\n{who}\n" + "\n".join(notes) + f"\n\nReview: {url}")
    doc.reference.delete()


def main():
    info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    firebase_admin.initialize_app(credentials.Certificate(info))
    run("git", "config", "user.name", "github-actions[bot]")
    run("git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    failed = False
    for doc in firestore.client().collection("feed_requests").limit(20).stream():
        try:
            handle(doc)
        except Exception as e:  # keep the request for the next run
            failed = True
            print(f"Request failed: {type(e).__name__}: {getattr(e, 'stderr', '') or ''}", file=sys.stderr)
            try:  # tell the maintainer why no pull request appeared
                telegram(f"Pull request NOT created, will retry.\n{type(e).__name__}: {(getattr(e, 'stderr', '') or '')[:600]}\nSee the Actions log.")
            except Exception:
                pass
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
