import os, zipfile, re, glob
from datetime import datetime
from xml.etree import ElementTree as ET
from urllib.parse import urlparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SITEMAP_PATH = os.path.join(SCRIPT_DIR, "..", "public", "sitemap.xml")  # input
OUT_DIR = os.path.join(SCRIPT_DIR, "dist")  # output folder
CONTENT_DIR = os.path.join(SCRIPT_DIR, "..", "content")

os.makedirs(OUT_DIR, exist_ok=True)

def parse_sitemap(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()

    # namespace-safe tags
    if root.tag.startswith("{"):
        uri = root.tag.split("}")[0].strip("{")
        def q(tag): return f"{{{uri}}}{tag}"
    else:
        def q(tag): return tag

    urls = []
    if root.tag.endswith("sitemapindex"):
        for sm in root.findall(q("sitemap")):
            loc = (sm.findtext(q("loc")) or "").strip()
            lastmod = (sm.findtext(q("lastmod")) or "").strip()
            if loc:
                urls.append({"loc": loc, "lastmod": lastmod, "type": "sitemap"})
    else:
        for u in root.findall(q("url")):
            loc = (u.findtext(q("loc")) or "").strip()
            lastmod = (u.findtext(q("lastmod")) or "").strip()
            if loc:
                urls.append({"loc": loc, "lastmod": lastmod, "type": "url"})
    return urls

def escape_html(s):
    return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;") \
                    .replace('"',"&quot;").replace("'","&#039;")

def nice_label(url):
    p = urlparse(url)
    path = p.path.strip("/")
    if not path:
        return p.netloc
    return path.replace("-", " ").replace("_"," ")

MONTHS_PT = {
    1: "jan.", 2: "fev.", 3: "mar.", 4: "abr.", 5: "mai.", 6: "jun.",
    7: "jul.", 8: "ago.", 9: "set.", 10: "out.", 11: "nov.", 12: "dez."
}

def format_date_iso(value):
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value)
    except Exception:
        return value
    return f"{dt.day} {MONTHS_PT.get(dt.month, dt.month)} {dt.year}"

def split_front_matter(text):
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return parts[1], parts[2]
    return "", text

def parse_front_matter(fm_text):
    data = {}
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        data[key] = val
    return data

def extract_summary(body):
    # first non-empty paragraph
    for para in re.split(r"\n\s*\n", body):
        p = para.strip()
        if not p:
            continue
        # strip markdown-ish bits
        p = re.sub(r"^#+\s*", "", p)
        p = re.sub(r"`{1,3}.*?`{1,3}", "", p)
        p = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", p)
        p = re.sub(r"^>\s*", "", p, flags=re.MULTILINE)
        p = re.sub(r"^\s*[-*+]\s+", "", p, flags=re.MULTILINE)
        p = re.sub(r"\s+", " ", p).strip()
        if p:
            return p
    return ""

def word_count(text):
    return len(re.findall(r"[\wÀ-ÿ]+", text))

def build_content_index():
    index = {}
    for path in glob.glob(os.path.join(CONTENT_DIR, "**", "*.md"), recursive=True):
        rel = os.path.relpath(path, CONTENT_DIR).replace(os.sep, "/")
        if rel.endswith("_index.md"):
            url_path = "/" + rel[:-len("_index.md")]
        else:
            url_path = "/" + rel[:-3]
        index[url_path.lower().rstrip("/")] = path
    return index

CONTENT_INDEX = build_content_index()

def content_meta_for_url(url):
    path = urlparse(url).path.rstrip("/")
    key = path.lower()
    file_path = CONTENT_INDEX.get(key)
    if not file_path:
        return None
    with open(file_path, "r", encoding="utf-8") as f:
        raw = f.read()
    fm_text, body = split_front_matter(raw)
    fm = parse_front_matter(fm_text)
    title = fm.get("title") or nice_label(url)
    description = fm.get("description") or extract_summary(body)
    author = fm.get("author") or ""
    date = fm.get("date") or ""
    return {
        "title": title,
        "description": description,
        "author": author,
        "date": date,
        "words": word_count(body)
    }

entries = parse_sitemap(SITEMAP_PATH)
url_entries = [e for e in entries if e["type"] == "url"]
sitemap_index = [e for e in entries if e["type"] == "sitemap"]

items = url_entries if url_entries else sitemap_index
title = "Sitemap Cards"
hostname = urlparse(items[0]["loc"]).netloc if items else ""

cards_html = []
for e in items:
    url = e["loc"]
    p = urlparse(url)
    display_path = p.path if p.path else "/"
    label = nice_label(url)
    lastmod = e.get("lastmod","").strip()
    meta_line = f"Last modified: {escape_html(lastmod)}" if lastmod else ""

    meta = content_meta_for_url(url)
    if meta:
        label = meta["title"] or label
        description = meta["description"] or ""
        date_str = format_date_iso(meta["date"] or lastmod)
        words_str = f"{meta['words']} palavras" if meta.get("words") else ""
        author_str = meta.get("author") or ""
        meta_bits = [b for b in [date_str, words_str, author_str] if b]
        meta_line = " • ".join(meta_bits)
    else:
        description = ""

    cards_html.append(f"""
      <a class="card" href="{escape_html(url)}" target="_blank" rel="noopener noreferrer">
        <div class="meta">
          <div class="title">{escape_html(label)}</div>
          {f'<div class="desc">{escape_html(description)}</div>' if description else ''}
          {f'<div class="sub">{escape_html(meta_line)}</div>' if meta_line else ''}
        </div>
      </a>
    """)

html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape_html(title)}</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #1c1d21;
      --bg-2: #222328;
      --panel: #2b2d33;
      --text: #e7e7e7;
      --muted: #a3a3a3;
      --line: rgba(255, 255, 255, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "IBM Plex Sans", "Work Sans", "Avenir Next", Arial, sans-serif;
      margin: 0;
      padding: 40px 24px 48px;
      color: var(--text);
      background: linear-gradient(180deg, var(--bg), var(--bg-2));
    }}
    header {{ display: flex; flex-direction: column; gap: 10px; }}
    h1 {{ margin: 0; font-size: 30px; letter-spacing: -0.01em; }}
    .subhead {{ color: var(--muted); font-size: 14px; line-height: 1.4; }}
    .toolbar {{ margin-top: 14px; display:flex; gap: 12px; flex-wrap: wrap; align-items: center; }}
    input {{
      width: min(760px, 100%);
      padding: 12px 14px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: var(--panel);
      color: var(--text);
      font-size: 15px;
      outline: none;
    }}
    input::placeholder {{ color: rgba(138, 160, 184, 0.8); }}
    .meta-row {{ display: flex; gap: 16px; flex-wrap: wrap; color: var(--muted); font-size: 14px; }}
    .grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; margin-top: 22px; max-width: 760px; }}
    .card {{
      display: block; padding: 18px 20px;
      border: 1px solid var(--line); border-radius: 12px;
      text-decoration: none; color: inherit; background: var(--panel);
      transition: border-color .15s ease, box-shadow .2s ease, transform .15s ease;
      box-shadow: 0 1px 0 rgba(255,255,255,0.02), 0 10px 25px rgba(0,0,0,0.25);
    }}
    .card:hover {{
      transform: translateY(-1px);
      border-color: rgba(255,255,255,0.18);
      box-shadow: 0 1px 0 rgba(255,255,255,0.04), 0 16px 28px rgba(0,0,0,0.35);
    }}
    .title {{ font-weight: 700; line-height: 1.25; margin-bottom: 8px; font-size: 20px; }}
    .desc {{ color: #b9b9b9; font-size: 14px; line-height: 1.5; }}
    .sub {{ margin-top: 10px; font-size: 12px; color: var(--muted); }}
    .pager {{ display:flex; gap: 10px; align-items: center; margin-top: 18px; }}
    .btn {{
      padding: 9px 12px;
      border-radius: 10px;
      border: 1px solid var(--line);
      background: var(--panel);
      color: var(--text);
      font-size: 14px;
      cursor: pointer;
    }}
    .btn:disabled {{ opacity: .45; cursor: not-allowed; }}
    .page-info {{ color: var(--muted); font-size: 14px; }}
    footer {{ margin-top: 24px; color: var(--muted); font-size: 13px; }}
    @media (max-width: 640px) {{
      body {{ padding: 28px 18px 36px; }}
      h1 {{ font-size: 26px; }}
      input {{ font-size: 14px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>{escape_html(title)}</h1>
    <div class="subhead">
      Site: <b>{escape_html(hostname)}</b> • Cards: <b id="count">{len(items)}</b>
    </div>
    <div class="toolbar">
      <input id="q" placeholder="Filter cards (title / url)..." />
    </div>
    <div class="pager">
      <button class="btn" id="prev">Previous</button>
      <button class="btn" id="next">Next</button>
      <div class="page-info" id="pageInfo"></div>
    </div>
  </header>

  <div class="grid" id="grid">
    {''.join(cards_html)}
  </div>

  <footer>Tip: type to filter. Each card opens the original page in a new tab.</footer>

  <script>
    const q = document.getElementById('q');
    const cards = [...document.querySelectorAll('.card')];
    const count = document.getElementById('count');
    const prevBtn = document.getElementById('prev');
    const nextBtn = document.getElementById('next');
    const pageInfo = document.getElementById('pageInfo');
    const PAGE_SIZE = 24;
    let page = 1;
    let filtered = cards;

    function paginate() {{
      const total = filtered.length;
      const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
      page = Math.min(page, pages);

      const start = (page - 1) * PAGE_SIZE;
      const end = start + PAGE_SIZE;

      filtered.forEach((c, i) => {{
        c.style.display = (i >= start && i < end) ? '' : 'none';
      }});

      count.textContent = total;
      prevBtn.disabled = page <= 1;
      nextBtn.disabled = page >= pages;
      pageInfo.textContent = `Page ${{page}} of ${{pages}} • ${{total}} cards`;
    }}

    function applyFilter() {{
      const term = q.value.toLowerCase().trim();
      filtered = cards.filter(c => !term || c.innerText.toLowerCase().includes(term));
      page = 1;
      paginate();
    }}

    prevBtn.addEventListener('click', () => {{
      page = Math.max(1, page - 1);
      paginate();
      window.scrollTo({{ top: 0, behavior: 'smooth' }});
    }});
    nextBtn.addEventListener('click', () => {{
      page = page + 1;
      paginate();
      window.scrollTo({{ top: 0, behavior: 'smooth' }});
    }});
    q.addEventListener('input', applyFilter);
    paginate();
  </script>
</body>
</html>
"""

out_path = os.path.join(OUT_DIR, "index.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Wrote {out_path} with {len(items)} cards")
