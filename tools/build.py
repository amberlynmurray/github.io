#!/usr/bin/env python3
"""Build the Amberlyn Murray static site from data/books.json and data/site.json.

Run from the repo root:  python3 tools/build.py
Output goes to the repo root (index.html, catalog/, books/<slug>/, about/), which
GitHub Pages serves as-is. To add a book: add an entry to data/books.json (and
optionally covers/<slug>.jpg), then rebuild and commit.
"""
import html, json, os, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = json.load(open(os.path.join(ROOT, "data", "site.json")))
books = json.load(open(os.path.join(ROOT, "data", "books.json")))
books.sort(key=lambda b: (b["published"], b["title"]), reverse=True)
e = html.escape
YEAR = dt.date.today().year


def amazon(asin):
    tag = site.get("amazon_tag")
    return f"https://www.amazon.com/dp/{asin}" + (f"?tag={tag}" if tag else "")


def cover(b, size="card"):
    path = f"covers/{b['slug']}.jpg"
    if os.path.exists(os.path.join(ROOT, path)):
        return f'<img class="cover {size}" src="/{path}" alt="Cover of {e(b["title"])}" loading="lazy">'
    return (f'<div class="cover {size} typeset" role="img" aria-label="Cover of {e(b["title"])}">'
            f'<span class="ts-series">{e(site["series"])}</span>'
            f'<span class="ts-title">{e(b["title"])}</span>'
            f'<span class="ts-author">{e(b["author"])}</span></div>')


def signup(heading="New releases, twice a week"):
    if not site.get("kit_form_action"):
        return ""
    return f"""
<section class="signup">
  <h2>{e(heading)}</h2>
  <p>Get an email when a new Classics Reimagined title comes out. No more than one email a week. Unsubscribe any time.</p>
  <form action="{e(site['kit_form_action'])}" method="post" data-sv-form="{e(site.get('kit_form_uid',''))}">
    <label class="sr" for="email">Email address</label>
    <input id="email" name="email_address" type="email" required placeholder="you@example.com">
    <button type="submit">Sign up</button>
  </form>
</section>"""


def page(title, body, desc=None, path=""):
    full = f"{title} | {site['site_name']}" if title != site["site_name"] else f"{site['site_name']} | {site['series']}"
    d = e(desc or site["tagline"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="https://{site['domain']}/{path}">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{d}">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<header class="top">
  <a class="brand" href="/">{e(site['site_name'])}</a>
  <nav><a href="/catalog/">Catalog</a><a href="/about/">About the series</a></nav>
</header>
<main>
{body}
</main>
<footer>
  <p>{e(site['series'])} by {e(site['site_name'])}. Contact: <a href="mailto:{site['contact_email']}">{site['contact_email']}</a></p>
  <p class="small">Books are sold on Amazon. Prices and availability are set by Amazon.</p>
</footer>
</body>
</html>
"""


def write(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(content)


def card(b):
    return (f'<a class="card" href="/books/{b["slug"]}/">{cover(b)}'
            f'<span class="c-title">{e(b["title"])}</span>'
            f'<span class="c-author">{e(b["author"])}</span></a>')


# Home
newest = books[:4]
home = f"""
<section class="hero">
  <p class="eyebrow">{e(site['series'])}</p>
  <h1>Classic novels, complete and readable</h1>
  <p class="lede">{e(site['tagline'])}</p>
  <p><a class="btn" href="/catalog/">Browse all {len(books)} titles</a></p>
</section>
{signup()}
<section>
  <h2>Newest releases</h2>
  <div class="grid">{''.join(card(b) for b in newest)}</div>
</section>
<section>
  <h2>What's in every edition</h2>
  <ul class="features">{''.join(f'<li>{e(x)}</li>' for x in site['edition_features'])}</ul>
</section>
"""
write("index.html", page(site["site_name"], home))

# Catalog with author filter
authors = sorted({b["author"] for b in books}, key=lambda a: a.split()[-1])
opts = "".join(f'<option value="{e(a)}">{e(a)}</option>' for a in authors)
cards = "".join(f'<div class="cwrap" data-author="{e(b["author"])}">{card(b)}</div>' for b in books)
catalog = f"""
<h1>Catalog</h1>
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
{signup()}
"""
write("catalog/index.html", page("Catalog", catalog, path="catalog/"))

# Book pages
for i, b in enumerate(books):
    others = [o for o in books if o["author"] == b["author"] and o["slug"] != b["slug"]]
    more = others or [o for o in books if o["slug"] != b["slug"]][:4]
    more_h = "More by " + b["author"] if others else "More in the series"
    body = f"""
<article class="book">
  <div class="b-cover">{cover(b, 'large')}</div>
  <div class="b-info">
    <p class="eyebrow">{e(site['series'])}</p>
    <h1>{e(b['title'])}</h1>
    <p class="by">By {e(b['author'])} (first published {e(b['first_published'])}), adapted by {e(site['site_name'])}</p>
    <p>{e(b['blurb'])}</p>
    <h2>Buy on Amazon</h2>
    <p class="buy">
      <a class="btn" href="{amazon(b['ebook'])}">Kindle eBook</a>
      <a class="btn" href="{amazon(b['paperback'])}">Paperback</a>
      <a class="btn" href="{amazon(b['hardcover'])}">Hardcover</a>
    </p>
    <h2>In this edition</h2>
    <ul class="features">{''.join(f'<li>{e(x)}</li>' for x in site['edition_features'])}</ul>
  </div>
</article>
{signup('Hear about the next one')}
<section>
  <h2>{e(more_h)}</h2>
  <div class="grid">{''.join(card(o) for o in more[:4])}</div>
</section>
"""
    write(f"books/{b['slug']}/index.html",
          page(b["title"], body, desc=f"{b['title']} by {b['author']}, complete in modern English. {b['blurb']}", path=f"books/{b['slug']}/"))

# About
about = f"""
<h1>About {e(site['series'])}</h1>
<p>{e(site['bio'])}</p>
<p>The series exists for readers who want the real book, not a summary, but find the original language slows them down. Names, plots and every chapter stay intact. Period details stay too, with notes that explain them.</p>
<h2>What's in every edition</h2>
<ul class="features">{''.join(f'<li>{e(x)}</li>' for x in site['edition_features'])}</ul>
<p>Questions or corrections: <a href="mailto:{site['contact_email']}">{site['contact_email']}</a></p>
{signup()}
"""
write("about/index.html", page("About the series", about, path="about/"))

# Thank-you page after signup (Kit form redirects here)
thanks = f"""
<h1>Check your email</h1>
<p>Thanks for signing up. We just sent a confirmation email. Click the link in it to start getting new release notices. If you don't see it in a few minutes, check your spam or promotions folder.</p>
<h2>While you wait</h2>
<div class="grid">{''.join(card(b) for b in books[:4])}</div>
<p><a class="btn" href="/catalog/">See all {len(books)} titles</a></p>
"""
write("thanks/index.html", page("Thanks for signing up", thanks, path="thanks/"))

# 404, CNAME, sitemap
write("404.html", page("Page not found", '<h1>Page not found</h1><p><a href="/catalog/">Go to the catalog</a></p>'))
write("CNAME", site["domain"] + "\n")
write(".nojekyll", "")
urls = ["", "catalog/", "about/"] + [f"books/{b['slug']}/" for b in books]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>https://{site['domain']}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: https://{site['domain']}/sitemap.xml\n")
print(f"Built {len(books)} book pages")
