#!/usr/bin/env python3
"""Build the Amberlyn Murray static site.

Run from the repo root:  python3 tools/build.py
Inputs:
  data/site.json            site settings, forms, nav
  data/books.json           Classics Reimagined titles ONLY (the weekly sync counts these)
  data/pell.json            The Father Pell Mysteries, one entry per book ("live" true once on sale)
  data/history/*.md         history pages (header, ---, body)
  data/pell-pages/*.md      series, cast, fact-and-fiction pages
  data/timeline.json        timeline 1887-1946; live Pell books are added automatically
  data/photos.json          archival photo credits (slug -> file, source, license, artist)
Output goes to the repo root, which GitHub Pages serves as-is.

Page markup in .md files: "## " headings, "- " lists, "> " aside box, blank-line paragraphs,
[[fig:slug|caption]] for a credited photo, [[books]] for the Pell reading order. Inline HTML links
are allowed; [text](url) links are converted.
"""
import html, json, os, re, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
site = J("data", "site.json")
books = J("data", "books.json")
books.sort(key=lambda b: (b["published"], b["title"]), reverse=True)
pell = sorted(J("data", "pell.json"), key=lambda b: b["number"])
photos = {p["slug"]: p for p in J("data", "photos.json")}
timeline = J("data", "timeline.json")
e = html.escape
YEAR = dt.date.today().year
PELL_FORM = site["pell_form_action"]
CLASSICS_FORM = site["kit_form_action"]

NAV = [("/", "Home"), ("/father-pell/", "Father Pell"), ("/history/", "History"),
       ("/history/timeline/", "Timeline"), ("/catalog/", "Classics"), ("/newsletter/", "Newsletter"), ("/about/", "About")]


def amazon(asin):
    tag = site.get("amazon_tag")
    return f"https://www.amazon.com/dp/{asin}" + (f"?tag={tag}" if tag else "")


def links(s):
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)


def inline(s):
    s = links(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


# ---------- photos ----------
def credit_line(p):
    who = p.get("artist") or p.get("credit_short") or "Unknown photographer"
    lic = p["license"]
    lic_h = f'<a href="{e(p["license_url"])}">{e(lic)}</a>' if p.get("license_url") else e(lic)
    return f'{e(who)}. {lic_h}. <a href="{e(p["source"])}">Source</a>'


def figure(slug, caption, cls="fig"):
    p = photos.get(slug)
    if not p:
        return ""
    return (f'<figure class="{cls}"><img src="/assets/img/history/{slug}.jpg" alt="{e(caption)}" loading="lazy" '
            f'width="{p["w"]}" height="{p["h"]}"><figcaption>{inline(e(caption))}'
            f'<span class="credit">{credit_line(p)}</span></figcaption></figure>')


# ---------- page markup ----------
def parse_md(path):
    raw = open(path, encoding="utf-8").read()
    head, body = raw.split("\n---\n", 1)
    meta = dict(l.split(": ", 1) for l in head.strip().splitlines())
    return meta, body.strip()


def render_body(body):
    out, lst = [], []
    for block in re.split(r"\n\s*\n", body):
        b = block.strip()
        if not b:
            continue
        lines = b.splitlines()
        if all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        elif b.startswith("## "):
            t = b[3:]
            out.append(f'<h2 id="{re.sub("[^a-z0-9]+", "-", t.lower()).strip("-")}">{e(t)}</h2>')
        elif b.startswith("> "):
            out.append(f'<aside class="inbooks">{inline(b[2:])}</aside>')
        elif b == "[[books]]":
            out.append(reading_order())
        elif all(l.startswith("[[fig:") for l in lines):
            figs = []
            for l in lines:
                m = re.match(r"\[\[fig:([a-z0-9-]+)\|(.+)\]\]", l)
                figs.append(figure(m.group(1), m.group(2)))
            out.append(f'<div class="figs n{len(figs)}">' + "".join(figs) + "</div>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


# ---------- shared pieces ----------
def signup_form(action, label, fid):
    return (f'<form class="kit" action="{e(action)}" method="post">'
            f'<label class="sr" for="{fid}">Email address</label>'
            f'<input id="{fid}" name="email_address" type="email" required placeholder="Your email address">'
            f'<button type="submit">{e(label)}</button></form>')


def pell_cover(b, size="card"):
    path = f"covers/pell/{b['slug']}.jpg"
    if os.path.exists(os.path.join(ROOT, path)):
        return f'<img class="cover {size}" src="/{path}" alt="Cover of {e(b["title"])}" loading="lazy">'
    return f'<div class="cover {size} typeset"><span class="ts-title">{e(b["title"])}</span></div>'


def sidebar():
    nxt = pell[0]
    live = [b for b in pell if b.get("live")]
    feature = live[-1] if live else nxt
    status = "Out now" if feature.get("live") else f"Coming {e(feature['release_label'])}"
    hist = "".join(f'<li><a href="/history/{s}/">{e(t)}</a></li>' for s, t in HISTORY_NAV)
    return f"""<aside class="side">
  <div class="sbox feature">
    <p class="kicker">{status}</p>
    <a href="/father-pell/{feature['slug']}/">{pell_cover(feature, 'side')}</a>
    <p class="stitle"><a href="/father-pell/{feature['slug']}/">{e(feature['title'])}</a></p>
    <p class="small">The Father Pell Mysteries, Book {feature['number']}</p>
  </div>
  <div class="sbox">
    <h3>Release-day emails</h3>
    <p class="small">One email when each new Father Pell book comes out.</p>
    {signup_form(PELL_FORM, "Sign up", "side-email")}
  </div>
  <div class="sbox">
    <h3>The history behind the books</h3>
    <ul class="slinks">{hist}<li><a href="/history/timeline/">Timeline, 1887 to 1946</a></li></ul>
  </div>
</aside>"""



def ga_tag():
    gid = site.get("ga_measurement_id")
    if not gid:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>\n'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{gid}');</script>")

def page(title, body, desc=None, path="", side=True, hero=None, wide=False):
    full = f"{title} | {site['site_name']}" if title != site["site_name"] else f"{site['site_name']} | Author of The Father Pell Mysteries"
    d = e(desc or site["tagline"])
    cur = "/" + path
    nav = "".join(
        f'<a href="{h}"{" class=on" if (h == "/" and cur == "/") or (h != "/" and cur.startswith(h) and not (h == "/history/" and cur.startswith("/history/timeline/"))) else ""}>{t}</a>'
        for h, t in NAV)
    hero_h = ""
    if hero and hero in photos:
        hero_h = f'<div class="hero-img" style="background-image:url(/assets/img/history/{hero}.jpg)" role="img" aria-label="{e(title)}"></div>'
    layout = f'<div class="wrap{" wide" if wide or not side else ""}"><main class="content">{body}</main>{sidebar() if side else ""}</div>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{ga_tag()}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="https://{site['domain']}/{path}">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{d}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fjalla+One&family=Noto+Serif:ital,wght@0,400;0,700;1,400&family=Noto+Sans:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="topbar"><div class="inner">
  <span class="tb-label">Father Pell release-day emails</span>
  {signup_form(PELL_FORM, "Subscribe", "top-email")}
</div></div>
<header class="mast">
  <p class="eyebrow">Author of <em>The Father Pell Mysteries</em> and <em>Classics Reimagined</em></p>
  <p class="name"><a href="/">Amberlyn Murray</a></p>
  <p class="tagline">{e(site['masthead_tagline'])}</p>
</header>
<nav class="mainnav" aria-label="Main">{nav}</nav>
{hero_h}
<div id="main"></div>
{layout}
<footer class="foot"><div class="inner">
  <p>Copyright {YEAR} Amberlyn Murray. Contact: <a href="mailto:{site['contact_email']}">{site['contact_email']}</a></p>
  <p class="small">Books are sold on Amazon. Prices and availability are set by Amazon. Historical photos are credited where they appear and on the <a href="/photo-credits/">photo credits</a> page. <a href="/privacy/">Privacy</a></p>
</div></footer>
</body>
</html>
"""


def write(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


# ---------- classics ----------
def cover(b, size="card"):
    path = f"covers/{b['slug']}.jpg"
    if os.path.exists(os.path.join(ROOT, path)):
        return f'<img class="cover {size}" src="/{path}" alt="Cover of {e(b["title"])}" loading="lazy">'
    return (f'<div class="cover {size} typeset" role="img" aria-label="Cover of {e(b["title"])}">'
            f'<span class="ts-series">{e(site["series"])}</span>'
            f'<span class="ts-title">{e(b["title"])}</span>'
            f'<span class="ts-author">{e(b["author"])}</span></div>')


def card(b):
    return (f'<a class="card" href="/books/{b["slug"]}/">{cover(b)}'
            f'<span class="c-title">{e(b["title"])}</span>'
            f'<span class="c-author">{e(b["author"])}</span></a>')


def classics_signup(heading="Classics Reimagined new releases"):
    return f"""<section class="signup">
  <h2>{e(heading)}</h2>
  <p>Get an email when a new Classics Reimagined title comes out. No more than one email a week. Unsubscribe any time.</p>
  {signup_form(CLASSICS_FORM, "Sign up", "classics-email")}
</section>"""


# ---------- Father Pell ----------
def pell_card(b):
    status = "Out now" if b.get("live") else f"Coming {e(b['release_label'])}"
    return (f'<a class="card pell" href="/father-pell/{b["slug"]}/">{pell_cover(b)}'
            f'<span class="c-title">Book {b["number"]}: {e(b["title"])}</span>'
            f'<span class="c-author">{e(b["season"])}. {status}</span></a>')


def reading_order():
    return '<div class="grid">' + "".join(pell_card(b) for b in pell) + "</div>"


def pell_signup(heading="Release-day emails"):
    return f"""<section class="signup">
  <h2>{e(heading)}</h2>
  <p>One email on the day each new Father Pell book comes out. Unsubscribe any time. <a href="/newsletter/">Details</a></p>
  {signup_form(PELL_FORM, "Sign up", "pell-email")}
</section>"""


HISTORY = []
for fn in ["shaw-island", "ferries", "san-juan-islands", "episcopal-church"]:
    m, b = parse_md(os.path.join(ROOT, "data", "history", fn + ".md"))
    HISTORY.append((fn, m, b))
HISTORY_NAV = [(s, m["nav"]) for s, m, _ in HISTORY]

# ---------- pages ----------
built = []

# Home
feature = pell[0]
hist_cards = "".join(
    f'<a class="hcard" href="/history/{s}/"><span class="hc-img" style="background-image:url(/assets/img/history/{m["hero"]}.jpg)"></span>'
    f'<span class="hc-title">{e(m["nav"])}</span><span class="hc-sum">{e(m["summary"])}</span></a>'
    for s, m, _ in HISTORY) + (
    '<a class="hcard" href="/history/timeline/"><span class="hc-img" style="background-image:url(/assets/img/history/hindenburg-1918.jpg)"></span>'
    '<span class="hc-title">Timeline, 1887 to 1946</span><span class="hc-sum">The world Father Pell lived in, year by year.</span></a>')
status = "Out now" if feature.get("live") else f"Coming {feature['release_label']}"
home = f"""
<section class="lead">
  <div class="lead-cover"><a href="/father-pell/{feature['slug']}/">{pell_cover(feature, 'large')}</a></div>
  <div class="lead-text">
    <p class="kicker">The Father Pell Mysteries, Book 1. {e(status)}</p>
    <h1>{e(feature['title'])}</h1>
    <p>{e(feature['blurb'][0])}</p>
    <p>{e(feature['blurb'][1])}</p>
    <p><a class="btn" href="/father-pell/{feature['slug']}/">Read more</a> <a class="btn ghost" href="/father-pell/">About the series</a></p>
  </div>
</section>
<section>
  <h2>The history behind the books</h2>
  <p>Every Father Pell novel is built on real history. These pages tell the true story of the island, the ferries, the region and the church Father Pell served.</p>
  <div class="hgrid">{hist_cards}</div>
</section>
{pell_signup()}
<section>
  <h2>Classics Reimagined</h2>
  <p>{e(site['tagline'])}</p>
  <div class="grid">{''.join(card(b) for b in books[:4])}</div>
  <p><a class="btn ghost" href="/catalog/">Browse all {len(books)} titles</a></p>
</section>
"""
write("index.html", page(site["site_name"], home, desc=site["home_description"], path="")); built.append("")

# Father Pell section
for fn, path in [("series", "father-pell/"), ("cast", "father-pell/cast/"), ("fact-and-fiction", "father-pell/fact-and-fiction/")]:
    m, b = parse_md(os.path.join(ROOT, "data", "pell-pages", fn + ".md"))
    body = f'<p class="crumbs"><a href="/father-pell/">The Father Pell Mysteries</a></p><h1>{e(m["title"])}</h1>{render_body(b)}{pell_signup()}'
    write(path + "index.html", page(m["title"], body, desc=m["summary"], path=path, hero=m.get("hero"))); built.append(path)

for b in pell:
    buy = ""
    if b.get("live") and b.get("ebook"):
        buy = ('<h2>Buy on Amazon</h2><p class="buy">'
               + "".join(f'<a class="btn" href="{amazon(b[k])}">{lab}</a>' for k, lab in
                         [("ebook", "Kindle eBook"), ("paperback", "Paperback"), ("hardcover", "Hardcover")] if b.get(k))
               + '</p><p class="small">The Kindle edition is enrolled in Kindle Unlimited.</p>')
    else:
        buy = f'<p class="release">On sale {e(b["release_label"])} in Kindle, paperback and hardcover. <a href="/newsletter/">Get an email on release day.</a></p>'
    nxt = f'<h2>Coming next</h2><p>{e(b["coming_next"])}</p>' if b.get("coming_next") and b.get("live") else ""
    body = f"""<p class="crumbs"><a href="/father-pell/">The Father Pell Mysteries</a></p>
<article class="book">
  <div class="b-cover">{pell_cover(b, 'large')}</div>
  <div class="b-info">
    <p class="kicker">Book {b['number']}. {e(b['season'])}</p>
    <h1>{e(b['title'])}</h1>
    <p class="by">{e(b['subtitle'])}, by Amberlyn Murray</p>
    {''.join(f'<p>{e(p)}</p>' for p in b['blurb'])}
    {buy}
    {nxt}
    <p><a href="/father-pell/fact-and-fiction/">What's real in this book</a></p>
  </div>
</article>
{pell_signup()}"""
    write(f"father-pell/{b['slug']}/index.html", page(b["title"], body, desc=f"{b['title']}: {b['subtitle']}. {b['blurb'][0]}",
                                                      path=f"father-pell/{b['slug']}/")); built.append(f"father-pell/{b['slug']}/")

# History
idx = f"""<h1>The History Behind the Books</h1>
<p>Father Pell is fictional. His world is not. These pages tell the real story of Shaw Island and the San Juans from the 1880s through the Second World War, with the sources for every page and archival photographs wherever they exist.</p>
<div class="hgrid">{hist_cards}</div>"""
write("history/index.html", page("History", idx, desc="The real history behind The Father Pell Mysteries.", path="history/", hero="royal-marines-1866")); built.append("history/")
for s, m, b in HISTORY:
    body = f'<p class="crumbs"><a href="/history/">History</a></p><h1>{e(m["title"])}</h1><p class="dek">{e(m["summary"])}</p>{render_body(b)}'
    write(f"history/{s}/index.html", page(m["title"], body, desc=m["summary"], path=f"history/{s}/", hero=m["hero"])); built.append(f"history/{s}/")

# Timeline
events = list(timeline["events"])
for b in pell:
    if b.get("live"):
        y = int(re.search(r"(19\d\d)", b["season"]).group(1))
        events.append({"y": y, "d": b["season"].split()[0], "c": "pell",
                       "t": f'<a href="/father-pell/{b["slug"]}/">Book {b["number"]}: {e(b["title"])}</a> takes place on Shaw Island.'})
events.sort(key=lambda x: x["y"])
cats = timeline["categories"]
filt = "".join(f'<label><input type="checkbox" value="{k}" checked> {e(v)}</label>' for k, v in cats.items() if k != "pell" or any(b.get("live") for b in pell))
rows, last = [], None
for ev in events:
    if ev["y"] != last:
        if last is not None:
            rows.append("</ol></section>")
        rows.append(f'<section class="tl-year" id="y{ev["y"]}"><h2>{ev["y"]}</h2><ol>')
        last = ev["y"]
    img = ""
    if ev.get("img") and ev["img"] in photos:
        img = figure(ev["img"], re.sub("<[^>]+>", "", ev["t"]), "fig tl-fig")
    txt = ev["t"] if ev["c"] == "pell" else e(ev["t"])
    rows.append(f'<li class="ev c-{ev["c"]}"><span class="tag">{e(cats[ev["c"]])}</span>'
                f'{f"<span class=when>{e(ev[chr(100)])}</span> " if ev.get("d") else ""}{txt}{img}</li>')
rows.append("</ol></section>")
decades = "".join(f'<a href="#y{y}">{y}s</a>' for y in range(1880, 1950, 10) if any(ev["y"] // 10 * 10 == y for ev in events))
tl = f"""<p class="crumbs"><a href="/history/">History</a></p>
<h1>Timeline, 1887 to 1946</h1>
<p class="dek">{e(timeline['intro'])}</p>
<div class="tl-tools"><div class="decades">Jump to: {decades}</div><div class="filters">Show: {filt}</div></div>
<div class="timeline">{''.join(rows)}</div>
<script>
document.querySelectorAll('.filters input').forEach(function (cb) {{
  cb.addEventListener('change', function () {{
    var on = Array.prototype.map.call(document.querySelectorAll('.filters input:checked'), function (x) {{ return x.value; }});
    document.querySelectorAll('.ev').forEach(function (li) {{
      var c = li.className.match(/c-(\\w+)/)[1];
      li.style.display = on.indexOf(c) > -1 ? '' : 'none';
    }});
  }});
}});
</script>"""
# fix decade anchors to first year present in each decade
for dec in range(1880, 1950, 10):
    ys = sorted({ev["y"] for ev in events if ev["y"] // 10 * 10 == dec})
    if ys:
        tl = tl.replace(f'href="#y{dec}"', f'href="#y{ys[0]}"')
write("history/timeline/index.html", page("Timeline, 1887 to 1946", tl, desc="Major world, Pacific Northwest and church events from 1887 to 1946, the years of The Father Pell Mysteries.", path="history/timeline/", side=False)); built.append("history/timeline/")

# Classics catalog (paths unchanged: the weekly sync checks /catalog/ and /books/<slug>/)
authors = sorted({b["author"] for b in books}, key=lambda a: a.split()[-1])
opts = "".join(f'<option value="{e(a)}">{e(a)}</option>' for a in authors)
cards = "".join(f'<div class="cwrap" data-author="{e(b["author"])}">{card(b)}</div>' for b in books)
catalog = f"""
<h1>Classics Reimagined</h1>
<p>{e(site['tagline'])}</p>
<p>{len(books)} titles, newest first. Every title is available as a Kindle eBook, paperback and hardcover.</p>
<p><label for="af">Author:</label>
<select id="af"><option value="">All authors</option>{opts}</select></p>
<div class="grid">{cards}</div>
<script>
document.getElementById('af').addEventListener('change', function () {{
  var v = this.value;
  document.querySelectorAll('.cwrap').forEach(function (el) {{
    el.style.display = (!v || el.dataset.author === v) ? '' : 'none';
  }});
}});
</script>
<h2>What's in every edition</h2>
<ul class="features">{''.join(f'<li>{e(x)}</li>' for x in site['edition_features'])}</ul>
{classics_signup()}
"""
write("catalog/index.html", page("Classics Reimagined Catalog", catalog, path="catalog/")); built.append("catalog/")

extras = J("data", "classics-extras.json")
TAG = site.get("amazon_tag")
DISCLOSE = '<p class="disclose">As an Amazon Associate I earn from qualifying purchases.</p>' if TAG else ""


def md_block(text):
    """Render the Amazon description text: '- ' lines become a list, other lines paragraphs."""
    out, items = [], []
    for line in [l.strip() for l in text.split("\n")]:
        if line.startswith("- "):
            items.append(f"<li>{e(line[2:])}</li>")
            continue
        if items:
            out.append(f'<ul class="features">{"".join(items)}</ul>'); items = []
        if line and line != "Read more":
            out.append(f"<p>{e(line)}</p>")
    if items:
        out.append(f'<ul class="features">{"".join(items)}</ul>')
    return "".join(out)


def buy_buttons(b):
    rel = ' rel="sponsored noopener"' if TAG else ' rel="noopener"'
    return (f'<p class="buy"><a class="btn"{rel} href="{amazon(b["ebook"])}">Kindle eBook</a> '
            f'<a class="btn"{rel} href="{amazon(b["paperback"])}">Paperback</a> '
            f'<a class="btn"{rel} href="{amazon(b["hardcover"])}">Hardcover</a></p>{DISCLOSE}')


for b in books:
    x = extras.get(b["slug"], {})
    others = [o for o in books if o["author"] == b["author"] and o["slug"] != b["slug"]]
    more = others or [o for o in books if o["slug"] != b["slug"]][:4]
    more_h = "More by " + b["author"] if others else "More in the series"
    if x.get("amazon_description"):
        about = md_block(x["amazon_description"])
    else:
        inc = x.get("includes") or site["edition_features"]
        about = (f"<p>{e(b['blurb'])}</p><p><strong>This modern English edition includes:</strong></p>"
                 f'<ul class="features">{"".join(f"<li>{e(i)}</li>" for i in inc)}</ul>')
    bio = "".join(f"<p>{e(p)}</p>" for p in x.get("bio", []))
    bio_h = f'<section class="xsec"><h2>About {e(b["author"])}</h2>{bio}<p class="note">From the short biography in this edition.</p></section>' if bio else ""
    smp = x.get("sample")
    if smp:
        items = "".join(f"<p>{e(i)}</p>" for i in smp["items"])
        what = "chapter notes" if smp["kind"] == "notes" else "closing essay"
        sample_h = (f'<section class="xsec sample"><h2>A look inside: the {what}</h2>'
                    f'<p class="kicker">{e(smp["label"])}</p><div class="excerpt">{items}</div></section>')
    else:
        sample_h = ""
    qs = x.get("questions", [])
    q_h = (f'<section class="xsec"><h2>Questions for discussion</h2><p class="kicker">A few of the questions in this edition</p>'
           f'<ol class="qs">{"".join(f"<li>{e(q)}</li>" for q in qs)}</ol></section>') if qs else ""
    body = f"""
<p class="crumbs"><a href="/catalog/">Classics Reimagined</a></p>
<article class="book">
  <div class="b-cover">{cover(b, 'large')}</div>
  <div class="b-info">
    <p class="kicker">{e(site['series'])}</p>
    <h1>{e(b['title'])}</h1>
    <p class="by">By {e(b['author'])} (first published {e(b['first_published'])}), adapted by {e(site['site_name'])}</p>
    <h2>Buy on Amazon</h2>
    {buy_buttons(b)}
    {about}
  </div>
</article>
{bio_h}
{sample_h}
{q_h}
<section class="xsec"><h2>Get your copy</h2>{buy_buttons(b)}</section>
{classics_signup('Hear about the next one')}
<section>
  <h2>{e(more_h)}</h2>
  <div class="grid">{''.join(card(o) for o in more[:4])}</div>
</section>
"""
    write(f"books/{b['slug']}/index.html",
          page(b["title"], body, desc=f"{b['title']} by {b['author']}, in modern English with notes, an author biography and discussion questions. {b['blurb']}", path=f"books/{b['slug']}/"))

# Newsletter
news = f"""<h1>Release-Day Emails</h1>
<p>Sign up and you'll get one email on the day each new Father Pell book comes out, with a link to the book and a short note about the history behind it. Two books a month are planned through September 2028.</p>
<p>A free Father Pell story for subscribers is in the works. You'll hear about it here first.</p>
{signup_form(PELL_FORM, "Sign me up", "news-email")}
<p class="small">After you sign up, check your inbox for a confirmation email and click the link in it. Your address is used only for these emails. It is never sold or shared, and every email has an unsubscribe link. See the <a href="/privacy/">privacy page</a>.</p>
<h2>Prefer the classics?</h2>
<p>Classics Reimagined has its own list, with one email when a new title comes out.</p>
{signup_form(CLASSICS_FORM, "Classics emails", "news-classics")}"""
write("newsletter/index.html", page("Newsletter", news, desc="Get one email on the day each new Father Pell book comes out.", path="newsletter/")); built.append("newsletter/")
write("newsletter/thanks/index.html", page("Check Your Email", """<h1>Check your email</h1>
<p>Thanks for signing up. We just sent you a confirmation email. Click the button in it to finish, and you're on the list. If it hasn't arrived in a few minutes, check your spam or promotions folder.</p>
<p>While you wait, read about the real <a href="/history/shaw-island/">Shaw Island</a> or browse the <a href="/history/timeline/">timeline</a>.</p>""", path="newsletter/thanks/"))
write("newsletter/confirmed/index.html", page("You're on the List", """<h1>You're on the list</h1>
<p>Thank you for confirming. You'll get one email on the day each new Father Pell book comes out.</p>
<p>Start with <a href="/father-pell/the-hatbox-from-harbin/">The Hatbox from Harbin</a>, or explore <a href="/history/">the history behind the books</a>.</p>""", path="newsletter/confirmed/"))

# Classics form redirect target (kept)
write("thanks/index.html", page("Thanks for Signing Up", f"""<h1>Check your email</h1>
<p>Thanks for signing up. We just sent a confirmation email. Click the link in it to start getting new release notices. If you don't see it in a few minutes, check your spam or promotions folder.</p>
<h2>While you wait</h2>
<div class="grid">{''.join(card(b) for b in books[:4])}</div>
<p><a class="btn" href="/catalog/">See all {len(books)} titles</a></p>""", path="thanks/"))

# About (pen-name bio only)
about = f"""<h1>About Amberlyn Murray</h1>
<p>{e(site['bio_pell'])}</p>
<p>{e(site['bio'])}</p>
<h2>About Classics Reimagined</h2>
<p>The series exists for readers who want the real book, not a summary, but find the original language slows them down. Names, plots and every chapter stay intact. Period details stay too, with notes that explain them.</p>
<ul class="features">{''.join(f'<li>{e(x)}</li>' for x in site['edition_features'])}</ul>
<p>Questions or corrections: <a href="mailto:{site['contact_email']}">{site['contact_email']}</a></p>"""
write("about/index.html", page("About", about, path="about/")); built.append("about/")

# Privacy
privacy = f"""<h1>Privacy</h1>
<p class="small">Last updated December 6, 2026</p>
<p>This page explains what this site collects and what happens to it.</p>
<h2>Email signups</h2>
<p>If you sign up for release-day emails, your email address goes to Kit, the email service that sends them. It is used only for those emails. It is never sold or shared. Every email has an unsubscribe link, and you can also ask to be removed by writing to <a href="mailto:{site['contact_email']}">{site['contact_email']}</a>.</p>
<h2>Site statistics</h2>
<p>This site uses Google Analytics to count visits and see which pages people read. Google Analytics sets cookies and receives information such as the pages you view, how you reached the site, your browser and device type, and your approximate location based on your IP address. The reports show totals, not names. Google handles this data under its own <a href="https://policies.google.com/privacy">privacy policy</a>. You can block it with your browser's cookie settings or with Google's <a href="https://tools.google.com/dlpage/gaoptout">opt-out browser add-on</a>.</p>
<h2>Amazon links</h2>
<p>Book links go to Amazon. As an Amazon Associate I earn from qualifying purchases. Amazon may set its own cookies when you follow those links, under Amazon's privacy notice.</p>
<h2>Fonts</h2>
<p>The site's fonts load from Google Fonts, so your browser connects to Google's servers to fetch them.</p>
<h2>Questions</h2>
<p>Write to <a href="mailto:{site['contact_email']}">{site['contact_email']}</a>.</p>"""
write("privacy/index.html", page("Privacy", privacy, desc="What amberlynmurray.com collects and how it is used.", path="privacy/", side=False)); built.append("privacy/")

# Photo credits
cr = "".join(f'<li><img src="/assets/img/history/{s}.jpg" alt="" loading="lazy"><span><strong>{e(p["title"])}</strong>'
             f'{(" (" + e(p["date"]) + ")") if p.get("date") else ""}. {credit_line(p)}.</span></li>' for s, p in sorted(photos.items()))
write("photo-credits/index.html", page("Photo Credits", f"""<h1>Photo Credits</h1>
<p>Historical photographs on this site come from public archives through Wikimedia Commons. Most are in the public domain. Photos under Creative Commons licenses are credited to their photographers and linked to their licenses as the licenses require.</p>
<ul class="credits">{cr}</ul>""", path="photo-credits/", side=False))

# 404, CNAME, sitemap
write("404.html", page("Page Not Found", '<h1>Page not found</h1><p><a href="/">Go to the home page</a> or <a href="/catalog/">the classics catalog</a>.</p>'))
write("CNAME", site["domain"] + "\n")
write(".nojekyll", "")
urls = built + [f"books/{b['slug']}/" for b in books] + ["newsletter/", "photo-credits/"]
urls = list(dict.fromkeys(urls))
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>https://{site['domain']}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: https://{site['domain']}/sitemap.xml\n")
print(f"Built {len(books)} book pages")
print(f"Built {len(pell)} Father Pell book pages, {len(HISTORY)} history pages, timeline with {len(events)} events")
