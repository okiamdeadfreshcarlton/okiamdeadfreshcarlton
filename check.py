"""Alerts when a signed ILLIT album on hello82 is in stock and may ship to Hungary."""
import html, json, os, re, sys, time, urllib.request

SHOP = "https://hello82.com"
STATE = "seen.json"

def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "illit-alert/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def all_products():
    for page in range(1, 101):
        batch = json.loads(get(f"{SHOP}/products.json?limit=250&page={page}"))["products"]
        if not batch:
            return
        yield from batch
        time.sleep(1)

def shipping(product, page_html):
    """Return 'no' (US only), 'yes' (says worldwide) or 'unknown'."""
    tags = product.get("tags", [])
    tags = tags if isinstance(tags, list) else tags.split(",")
    text = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(page_html)).split()).lower()
    if any(t.strip().lower() in ("u.s. only", "us only") for t in tags) or "ships to the u.s. only" in text:
        return "no"
    return "yes" if "ships worldwide" in text else "unknown"

def is_candidate(p):
    title = p["title"].lower()
    return "illit" in title and "signed" in title and any(v.get("available") for v in p["variants"])

def notify(title, message, link=None):
    headers = {"Title": title, "Priority": "high"}
    if link:
        headers["Click"] = link
    get(f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}", message.encode(), headers)

def main():
    if os.environ.get("TEST") == "true":
        notify("Test alert", "Your ILLIT alert can reach this phone.")
    try:
        with open(STATE) as f:
            seen = set(json.load(f))
    except FileNotFoundError:
        seen = set()
    products = list(all_products())
    if not any("illit" in p["title"].lower() for p in products):
        sys.exit("No ILLIT products found at all. The shop may have changed; check the script.")
    now = set()
    for p in filter(is_candidate, products):
        link = f"{SHOP}/products/{p['handle']}"
        ships = shipping(p, get(link))
        print(p["title"], "| ships to Hungary:", ships)
        if ships == "no":
            continue
        if p["handle"] not in seen:
            note = "Says it ships worldwide." if ships == "yes" else "Shipping unclear: check before buying."
            notify("Signed ILLIT album in stock", f"{p['title']}\n{note}", link)
        now.add(p["handle"])
    with open(STATE, "w") as f:
        json.dump(sorted(now), f)
    print(f"Checked {len(products)} products, {len(now)} possible match(es).")

if __name__ == "__main__":
    main()
