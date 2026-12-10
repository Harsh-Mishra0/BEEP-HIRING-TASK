"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}

_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "fbclid",
    "gclid",
}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    c = " ".join(city.strip().split())
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1


def _canonical_url(url):
    if not url:
        return ""
    parts = urlsplit(url.strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING_PARAMS
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(kept), ""))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city or same URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        k = (
            " ".join(j["company"].strip().lower().split()),
            " ".join(j["title"].strip().lower().split()),
            normalize_city(j["city"]).lower(),
        )
        u = _canonical_url(j.get("url"))
        if k in seen_keys or (u and u in seen_urls):
            continue
        seen_keys.add(k)
        if u:
            seen_urls.add(u)
        out.append(j)
    return out


def fresher_feed(jobs):
    # Filter freshers before deduplicating so a senior listing never shadows a fresher one.
    freshers = [dict(j, city=normalize_city(j["city"])) for j in jobs if is_fresher(j)]
    return dedupe(freshers)


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs by city/role/fresher status and return sorted newest first."""
    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = dedupe([dict(j, city=normalize_city(j["city"])) for j in jobs])

    if city and city.strip():
        target_city = normalize_city(city).lower()
        results = [j for j in results if j["city"].lower() == target_city]

    if role_contains and role_contains.strip():
        query = role_contains.strip().lower()
        results = [j for j in results if query in j["title"].lower()]

    return sorted(results, key=lambda j: j.get("posted_on", ""), reverse=True)


def export_feed(input_path="data/jobs.json", output_path="docs/jobs.json"):
    """Generate cleaned, fresher-only, newest-first JSON for the static frontend."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    feed = search(load(input_path), fresher_only=True)
    out.write_text(json.dumps(feed, indent=2) + "\n", encoding="utf-8")
    return feed


if __name__ == "__main__":
    exported = export_feed()
    print(f"Wrote {len(exported)} fresher jobs to docs/jobs.json")
