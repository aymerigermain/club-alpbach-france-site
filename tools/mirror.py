"""Mirror the Club Alpbach France Webflow staging site into a static folder.

Usage: python3 -I tools/mirror.py <output_dir> [extra paths to seed...]
Pages are saved as <path>.html (index.html for /), which GitHub Pages serves
at the extensionless URL. Assets from Webflow CDNs are saved under /assets/<host>/.
"""
import hashlib
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import deque

SITE = "https://clubalpbachfrance.webflow.io"
SITE_HOSTS = {"clubalpbachfrance.webflow.io", "www.clubalpbachfrance.fr", "clubalpbachfrance.fr"}
ASSET_HOSTS = {
    "cdn.prod.website-files.com",
    "uploads-ssl.webflow.com",
    "assets-global.website-files.com",
    "assets.website-files.com",
    "d3e54v103j8qbb.cloudfront.net",
}
UA = {"User-Agent": "Mozilla/5.0 (site-backup)"}
OUT = sys.argv[1]

asset_cache = {}
failed = []


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read(), r.headers.get("Content-Type", "")


def asset_local_path(url):
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(p.path)
    if p.query:
        root, ext = os.path.splitext(path)
        path = f"{root}-{hashlib.md5(p.query.encode()).hexdigest()[:8]}{ext}"
    safe = re.sub(r"[^A-Za-z0-9._/\-]", "_", path)
    return f"/assets/{p.netloc}{safe}"


def get_asset(url):
    url = url.replace("&amp;", "&")
    if url.startswith("//"):
        url = "https:" + url
    if url in asset_cache:
        return asset_cache[url]
    local = asset_local_path(url)
    asset_cache[url] = local
    try:
        _, data, ctype = fetch(url)
    except Exception as e:
        failed.append((url, str(e)))
        asset_cache[url] = url
        return url
    if local.endswith(".css") or "text/css" in ctype:
        text = data.decode("utf-8", "replace")
        text = rewrite_css(text, url)
        data = text.encode("utf-8")
    dest = os.path.join(OUT, local.lstrip("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return local


def rewrite_css(text, base):
    def repl(m):
        q = m.group(1) or ""
        raw = (m.group(2) if m.group(1) else m.group(4)).strip()
        if raw.startswith("data:"):
            return m.group(0)
        absu = urllib.parse.urljoin(base, raw)
        if urllib.parse.urlsplit(absu).netloc in ASSET_HOSTS:
            return f"url({q}{get_asset(absu)}{q})"
        return m.group(0)

    return re.sub(r"url\(\s*(['\"])(.*?)\1\s*\)|url\(()([^)'\"]+)\)", repl, text)


def is_asset(url):
    u = url.strip()
    if u.startswith("//"):
        u = "https:" + u
    return urllib.parse.urlsplit(u).netloc in ASSET_HOSTS


def rewrite_attr(m):
    name, val = m.group(1), m.group(2)
    if name == "srcset":
        parts = []
        for item in re.split(r",\s+", val):
            bits = item.strip().rsplit(" ", 1)
            url = bits[0]
            desc = (" " + bits[1]) if len(bits) == 2 else ""
            parts.append((get_asset(url) if is_asset(url) else url) + desc)
        val = ", ".join(parts)
    elif name == "style":
        val = rewrite_css(val, SITE + "/")
    elif is_asset(val):
        val = get_asset(val.strip())
    return f' {name}="{val}"'


def rewrite_html(html):
    html = re.sub(r'\s(integrity|crossorigin)="[^"]*"', "", html)
    html = re.sub(r"\scrossorigin(?=[\s>])", "", html)
    html = re.sub(r'\s(src|href|content|srcset|data-src|poster|style)="([^"]*)"', rewrite_attr, html)
    html = re.sub(r"(<style[^>]*>)(.*?)(</style>)",
                  lambda m: m.group(1) + rewrite_css(m.group(2), SITE + "/") + m.group(3),
                  html, flags=re.S)
    html = html.replace(SITE, "")
    return html


LINK_RE = re.compile(r'href="([^"#]+)')


def page_file(path):
    path = path.rstrip("/")
    return "index.html" if path == "" else path.lstrip("/") + ".html"


def main():
    seeds = ["/"] + sys.argv[2:]
    seen = set(seeds)
    queue = deque(seeds)
    pages = []
    while queue:
        path = queue.popleft()
        try:
            status, data, ctype = fetch(SITE + path)
        except Exception as e:
            failed.append((path, str(e)))
            continue
        if "text/html" not in ctype:
            continue
        html = data.decode("utf-8", "replace")
        for href in LINK_RE.findall(html):
            href = href.replace("&amp;", "&")
            u = urllib.parse.urlsplit(urllib.parse.urljoin(SITE + path, href))
            if u.netloc not in SITE_HOSTS or u.scheme not in ("http", "https"):
                continue
            p = u.path.rstrip("/") or "/"
            if u.query:
                failed.append((p + "?" + u.query, "query link not mirrored"))
            if p not in seen and not os.path.splitext(p)[1]:
                seen.add(p)
                queue.append(p)
        html = rewrite_html(html)
        # internal absolute links to the custom domain become root-relative
        html = re.sub(r'href="https?://(www\.)?clubalpbachfrance\.fr(/[^"]*)?"',
                      lambda m: f'href="{m.group(2) or "/"}"', html)
        dest = os.path.join(OUT, page_file(path))
        os.makedirs(os.path.dirname(dest) or OUT, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(html)
        pages.append(path)
        print("page", path, flush=True)
    # 404 page
    try:
        _, data, _ = fetch(SITE + "/404")
    except urllib.error.HTTPError as e:
        data = e.read()
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
        f.write(rewrite_html(data.decode("utf-8", "replace")))
    print(f"\n{len(pages)} pages, {len(asset_cache)} assets")
    for item in failed:
        print("ISSUE", *item)


if __name__ == "__main__":
    main()
