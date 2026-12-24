#!/usr/bin/env python3
"""Builds the book's website into _site/ from its Markdown files.

The text, titles, descriptions and chapter order all come from the Markdown.
This script only adds the frame around them, and the drawings.
"""
import html
import posixpath
import re
import shutil
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag
from markdown_it import MarkdownIt
from PIL import Image

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
OUT = REPO / "_site"
REPO_URL = "https://github.com/rcocetta/ubuntu-for-kids-book"
INTRO = "00-introduction.md"
DESIGNS = {"desktop": "Desktop", "settings": "Settings", "paper": "Paper"}

# Icons are part of the design, not of the text.
ICONS = {
    "00-introduction": "👋",
    "01-what-is-a-computer": "💻",
    "02-meet-ubuntu": "🐧",
    "03-the-internet": "🌍",
    "04-creating-things": "🎨",
    "05-installing-software": "📦",
    "06-customizing-ubuntu": "🖼️",
    "07-the-terminal": "⚡",
    "08-when-things-go-wrong": "🔧",
    "a-installing-ubuntu": "💿",
    "b-open-source": "🔓",
    "c-other-distros": "🧭",
    "glossary": "📖",
}

# Folded-paper drawings for the Paper design: (color, path) facets on a 400x460 sheet.
# A page without a drawing shows its icon instead.
PENGUIN = ("A penguin", [
    ("#1f0016", "M200 20 290 95 200 130Z"), ("#3d0c33", "M200 20 110 95 200 130Z"),
    ("#5E2750", "M110 95 60 270 140 400 150 170Z"), ("#2C001E", "M290 95 340 270 260 400 250 170Z"),
    ("#77216F", "M60 270 20 330 88 316Z"), ("#4a1040", "M340 270 380 330 312 316Z"),
    ("#fff", "M110 95 200 130 200 250 150 170Z"), ("#efe9ec", "M290 95 200 130 200 250 250 170Z"),
    ("#fff", "M150 170 200 250 200 420 140 400Z"), ("#ddd3d9", "M250 170 200 250 200 420 260 400Z"),
    ("#F99B11", "M172 132 200 122 200 172Z"), ("#c9700a", "M228 132 200 122 200 172Z"),
    ("#2C001E", "M150 142a10 10 0 1 0 20 0 10 10 0 1 0-20 0M230 142a10 10 0 1 0 20 0 10 10 0 1 0-20 0"),
    ("#fff", "M160 138a3 3 0 1 0 6 0 3 3 0 1 0-6 0M240 138a3 3 0 1 0 6 0 3 3 0 1 0-6 0"),
    ("#F99B11", "M140 400 200 420 120 445Z"), ("#c9700a", "M260 400 200 420 280 445Z"),
])
ART = {
    "01-what-is-a-computer": ("A laptop", [
        ("#2C001E", "M70 90 330 90 330 300 70 300Z"), ("#3d0c33", "M70 90 330 90 70 300Z"),
        ("#fff", "M95 115 305 115 305 275 95 275Z"), ("#efe9ec", "M305 115 305 275 95 275Z"),
        ("#77216F", "M130 160 190 195 130 230 130 212 160 195 130 178Z"),
        ("#F99B11", "M200 222 260 222 260 240 200 240Z"),
        ("#ddd3d9", "M70 300 330 300 390 370 10 370Z"), ("#fff", "M70 300 330 300 10 370Z"),
        ("#AEA79F", "M10 370 390 370 360 395 40 395Z"), ("#cfc8c2", "M160 335 240 335 252 360 148 360Z"),
    ]),
    "02-meet-ubuntu": PENGUIN,
    "03-the-internet": ("A globe", [
        ("#77216F", "M30 230a170 170 0 1 0 340 0 170 170 0 1 0-340 0"),
        ("#5E2750", "M200 60a170 170 0 0 1 0 340Z"),
        ("#F99B11", "M72 133 135 92 192 100 178 138 200 160 160 185 170 215 128 232 100 200 62 205 52 180Z"),
        ("#c9700a", "M135 92 192 100 178 138 200 160 160 185Z"),
        ("#F99B11", "M140 258 196 250 232 282 214 310 208 355 178 378 170 325 145 298Z"),
        ("#c9700a", "M196 250 232 282 214 310 208 355 178 378Z"),
        ("#ffb238", "M238 103 290 100 335 140 352 190 322 182 305 205 325 232 292 280 265 250 270 215 232 200 228 165 262 152 232 130Z"),
        ("#d8800c", "M335 140 352 190 322 182 305 205 325 232 292 280Z"),
    ]),
    "04-creating-things": ("A pencil", [
        ("#F99B11", "M250 60 305 92 165 334 110 302Z"), ("#c9700a", "M305 92 340 112 200 354 165 334Z"),
        ("#fff", "M270 25 325 57 305 92 250 60Z"), ("#efe9ec", "M325 57 360 77 340 112 305 92Z"),
        ("#77216F", "M280 8 370 60 360 77 270 25Z"),
        ("#f3d7b0", "M110 302 165 334 85 420Z"), ("#dcb98c", "M165 334 200 354 85 420Z"),
        ("#2C001E", "M85 420 98 375 123 390Z"),
        ("#5E2750", "M85 420 180 440 300 405 385 440 300 425 180 458Z"),
    ]),
    "05-installing-software": ("A box", [
        ("#F99B11", "M200 140 350 210 200 280 50 210Z"), ("#c9700a", "M50 210 200 280 200 440 50 370Z"),
        ("#a85a08", "M350 210 350 370 200 440 200 280Z"),
        ("#ffc25c", "M50 210 200 140 150 80 10 150Z"), ("#ffb238", "M350 210 200 140 250 80 390 150Z"),
        ("#fff", "M108 183 135 170 285 240 258 253Z"), ("#efe9ec", "M258 253 285 240 285 305 258 318Z"),
        ("#77216F", "M200 20 235 75 215 75 215 125 185 125 185 75 165 75Z"),
    ]),
    "06-customizing-ubuntu": ("A picture in a frame", [
        ("#77216F", "M40 80 360 80 320 120 80 120Z"), ("#5E2750", "M360 80 360 380 320 340 320 120Z"),
        ("#3d0c33", "M360 380 40 380 80 340 320 340Z"), ("#4a1040", "M40 380 40 80 80 120 80 340Z"),
        ("#fff", "M80 120 320 120 320 340 80 340Z"), ("#efe9ec", "M320 120 320 340 80 340Z"),
        ("#F99B11", "M245 145 275 165 265 200 228 200 216 167Z"),
        ("#5E2750", "M80 340 160 200 210 340Z"), ("#77216F", "M160 200 240 340 210 340Z"),
        ("#c9700a", "M170 340 255 240 270 340Z"), ("#a85a08", "M255 240 320 320 320 340 270 340Z"),
    ]),
    "07-the-terminal": ("A terminal window", [
        ("#AEA79F", "M30 90 370 90 370 135 30 135Z"), ("#2C001E", "M30 135 370 135 370 390 30 390Z"),
        ("#3d0c33", "M30 135 370 135 30 390Z"),
        ("#F99B11", "M315 112a12 12 0 1 0 24 0 12 12 0 1 0-24 0"),
        ("#fff", "M70 180 145 230 70 280 70 250 100 230 70 210Z"), ("#efe9ec", "M70 230 145 230 70 280 70 250 100 230Z"),
        ("#F99B11", "M165 262 265 262 265 284 165 284Z"),
        ("#77216F", "M370 390 30 390 50 410 350 410Z"),
    ]),
    "08-when-things-go-wrong": ("A wrench", [
        ("#AEA79F", "M250 40 215 90 225 145 275 160 330 130 335 75 385 115 375 190 320 230 265 225 250 205 200 160 180 90Z"),
        ("#ddd3d9", "M250 40 180 90 200 160 250 205 275 160 225 145 215 90Z"),
        ("#cfc8c2", "M200 160 250 205 110 405 60 360Z"), ("#8f877f", "M250 205 265 225 130 420 110 405Z"),
        ("#F99B11", "M60 360 110 405 130 420 95 445 40 400Z"), ("#c9700a", "M110 405 130 420 95 445Z"),
    ]),
}

THEME_SCRIPT = """<script>document.documentElement.className="js";try{var d=new URLSearchParams(location.search).get("design")||localStorage.design;if(d==="settings"||d==="paper")document.getElementById("design").href="designs/"+d+".css"}catch(e){}</script>"""

PAGE_SCRIPT = """<script>
(function(){
var link=document.getElementById('design'),select=document.querySelector('.sw select');
select.value=link.getAttribute('href').match(/designs\\/(\\w+)/)[1];
select.onchange=function(){link.href='designs/'+select.value+'.css';try{localStorage.design=select.value}catch(e){}};
var search=document.querySelector('.side input');
search.addEventListener('input',function(){var v=search.value.toLowerCase();document.querySelectorAll('.side .r,.side .sub').forEach(function(a){a.style.display=a.textContent.toLowerCase().includes(v)?'':'none'})});
var fill=document.querySelector('.cell i'),pct=document.querySelector('.pct');
function read(){var d=document.documentElement,p=Math.min(100,Math.round(100*scrollY/Math.max(1,d.scrollHeight-innerHeight)));fill.style.width=p+'%';pct.textContent=p+'% read'}
addEventListener('scroll',read,{passive:true});read();
var dock=document.querySelector('.dock'),on=dock.querySelector('.on');
if(on){dock.scrollLeft=on.offsetLeft-dock.clientWidth/2;dock.scrollTop=on.offsetTop-dock.clientHeight/2}
})();
</script>"""

# Rules every design shares. They go before (BASE) and after (PRINT) each design's own file.
BASE = """@font-face{font-family:"Ubuntu Sans";src:url(../fonts/ubuntu-sans.woff2) format("woff2");font-weight:100 800;font-display:swap}
@font-face{font-family:"Ubuntu Sans";src:url(../fonts/ubuntu-sans-italic.woff2) format("woff2");font-weight:100 800;font-style:italic;font-display:swap}
@font-face{font-family:"Ubuntu Sans Mono";src:url(../fonts/ubuntu-sans-mono.woff2) format("woff2");font-weight:400 700;font-display:swap}
:root{color-scheme:light dark;--orange:#E95420;--deep:#B93C0B;--aub:#77216F;--mid:#5E2750;--dark:#2C001E;--ink:#2b2b2b;--link:#B93C0B;--head:#5E2750;--code:#f0e8ee;--codeink:#2C001E}
@media(prefers-color-scheme:dark){:root{--ink:#ececec;--link:#ff9d73;--head:#e3b7dc;--code:#46343f;--codeink:#fff}}
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;font:400 1.125rem/1.6 "Ubuntu Sans",Ubuntu,sans-serif;color:var(--ink);overflow-wrap:break-word}
img{max-width:100%;height:auto;display:block}img[src$=".svg"]{background:#fff}
h1,h2,h3{line-height:1.15;text-wrap:balance;margin:0}
a{color:var(--link)}:focus-visible{outline:3px solid var(--orange);outline-offset:3px;border-radius:4px}
pre,code{font-family:"Ubuntu Sans Mono","Ubuntu Mono",monospace}
pre{background:var(--dark);color:#fff;padding:1em 1.2em;overflow-x:auto;border-radius:8px;font-size:1.05em;line-height:1.45}
:not(pre)>code{background:var(--code);color:var(--codeink);padding:.1em .35em;border-radius:4px}
ul,ol{padding-left:1.4em}li{margin:.3em 0}p{margin:.8em 0}
figure{margin:1.4rem 0}figure img{margin:auto;border-radius:8px}
.credit{font-size:.85em;text-align:center}
li.task{list-style:none}.task input{width:1.1em;height:1.1em;margin:0 .5em 0 -1.4em;accent-color:var(--orange)}
.sw{display:inline-flex;gap:.5em;align-items:center;font-size:.9rem;font-weight:600}
.sw select{font:inherit;color:#2b2b2b;background:#fff;border:1px solid #777;border-radius:6px;padding:1px 6px}
html:not(.js) .sw,html:not(.js) .side input,html:not(.js) .bat{display:none}
.app{text-decoration:none}
.ft{font-size:.95rem;line-height:1.5;padding:26px 24px 34px;text-align:center}.ft p{margin:.3em auto;max-width:52em}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
"""

PRINT = """@media print{
:root{color-scheme:light}
html,body,.win,.in,main,.sec,.sec *,.hero,.hero *,.intro,.intro *,.try,.try *,.tip,.next,.challenge,.ft,.ft *,.part,.part *,.app,.app *{background:#fff!important;color:#000!important;box-shadow:none!important;text-shadow:none!important;clip-path:none!important}
body,.win,main,main.home{display:block!important;margin:0!important;padding:0!important;max-width:none!important;min-height:0!important;font-size:11pt}
body:before,.hero:before,.bar,.dock,.side,.tb,.art,.pn,.ico{display:none!important}
.hero,.in,.hw,.home .intro,.part{display:block!important;margin:0!important;padding:0!important;width:auto!important;max-width:none!important}
.sec>*,.try>*{width:auto!important;max-width:none!important}
.sec{margin-top:1.5em!important}.sec h2,.hero h1,.home h1{font-size:18pt!important;margin:.6em 0!important}
.try{border:1px solid #000!important;padding:.5em 1em!important;margin:1em 0!important;border-radius:0!important}
li:before{color:#000!important}
.parts,.two,.app,.app .ds{display:block!important;margin:0!important}.app{padding:.3em 0!important;text-align:left!important;break-inside:avoid}
.app .e,.app strong{display:inline!important;float:none!important;margin:0 .4em 0 0!important;font-size:12pt!important}.app .cn{display:none!important}
pre,:not(pre)>code{border:1px solid #999;white-space:pre-wrap;font-size:10pt}
h2,h3{break-after:avoid}figure,pre,li{break-inside:avoid}figure img{max-height:11cm;width:auto}
}
"""

md = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
esc = html.escape


def page_name(source):
    """The HTML file for a Markdown file, given its path from the repo's root."""
    if source == "README.md":
        return "index.html"
    return Path(source).stem + ".html"


def read_markdown(source):
    return BeautifulSoup(md.render((REPO / source).read_text(encoding="utf-8")), "html.parser")


def without_emoji(text):
    return re.sub(r"[^\w\s,.!?:;'’\"“”()&/+-]", "", text).strip()


def read_contents():
    """Groups of pages, from the Introduction's "What's Inside This Book" list."""
    soup = read_markdown(INTRO)
    groups = []
    for heading in soup.find_all("h3"):
        entries = []
        for item in heading.find_next_sibling("ul").find_all("li"):
            link = item.a
            entries.append({
                "source": link["href"],
                "label": link.get_text(),
                "desc": item.get_text()[len(link.get_text()):].lstrip(" -"),
            })
        groups.append((heading.get_text(), entries))
    intro = {"source": INTRO, "label": soup.h1.get_text(), "desc": ""}
    for entry in [intro] + [e for _, entries in groups for e in entries]:
        stem = Path(entry["source"]).stem
        number = re.match(r"Chapter (\d+): ", entry["label"])
        entry.update(page=page_name(entry["source"]), stem=stem, icon=ICONS.get(stem, "📄"),
                     number=number[1] if number else None,
                     name=re.sub(r"^(Chapter \d+|Appendix \w): ", "", entry["label"]),
                     short=without_emoji(entry["label"].split(":")[0]))
    return intro, groups


def picture(source, src):
    """Puts a picture in _site/img and returns its address and size."""
    path = REPO / posixpath.normpath(posixpath.join(posixpath.dirname(source), src))
    (OUT / "img").mkdir(exist_ok=True)
    if path.suffix == ".svg":
        shutil.copyfile(path, OUT / "img" / path.name)
        box = re.search(r'viewBox="([^"]+)"', path.read_text(encoding="utf-8"))[1].split()
        return "img/" + path.name, int(float(box[2])), int(float(box[3]))
    target = OUT / "img" / (path.stem + ".webp")
    with Image.open(path) as image:
        image = image.convert("RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB")
        image.thumbnail((1300, 1300))
        image.save(target, quality=84, method=6)
        return "img/" + target.name, image.width, image.height


def rewrite_link(source, href):
    """Turns a link between Markdown files into a link between pages."""
    if re.match(r"[a-z]+:|#", href):
        return href
    path, _, anchor = href.partition("#")
    target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    if not (REPO / target).is_file():
        raise SystemExit(f"{source}: broken link {href}")
    if not target.endswith(".md"):
        raise SystemExit(f"{source}: no page for {href}")
    return page_name(target) + ("#" + anchor if anchor else "")


def slug(text, used):
    """A heading id, made the way GitHub makes them."""
    base = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
    result, n = base, 0
    while result in used:
        n += 1
        result = f"{base}-{n}"
    used.add(result)
    return result


def starts_bold(element, words):
    return (element.name == "p" and element.contents[0].name == "strong"
            and element.get_text().startswith(words))


def is_page_nav(element):
    """A line made only of links to the previous and next page."""
    if element.name != "p" or not element.a:
        return False
    rest = [c for c in element.contents if not (isinstance(c, Tag) and c.name == "a")]
    return all(str(c).strip() in ("", "|") for c in rest) and bool(re.search("←|→|Back", element.get_text()))


def make_try_boxes(soup):
    """Groups each "Try This" line with the steps that follow it."""
    for p in [p for p in soup.find_all("p", recursive=False) if starts_bold(p, "Try This")]:
        box = soup.new_tag("aside", attrs={"class": "try"})
        following = p.find_next_sibling()
        p.wrap(box)
        heading = soup.new_tag("h3")
        p.insert_before(heading)
        # The bold line becomes the box's heading; any text on later lines stays a paragraph.
        while p.contents:
            node = p.contents[0]
            if isinstance(node, NavigableString) and "\n" in node:
                first, rest = node.split("\n", 1)
                heading.append(first)
                node.replace_with(rest)
                break
            heading.append(node.extract())
        heading.strong.unwrap()
        if not p.get_text(strip=True):
            p.decompose()
        while following is not None and following.name in ("p", "ol", "ul", "pre") \
                and not starts_bold(following, "Try This") and not is_page_nav(following):
            current, following = following, following.find_next_sibling()
            box.append(current.extract())
            if current.name != "p":
                break


def read_page(entry):
    """One Markdown file as HTML: its title, the body, the h2 list and the page links."""
    source = entry["source"]
    soup = read_markdown(source)
    title = soup.h1.get_text()
    soup.h1.decompose()

    for a in soup.find_all("a", href=True):
        a["href"] = rewrite_link(source, a["href"])
    for number, img in enumerate(soup.find_all("img")):
        img["src"], img["width"], img["height"] = picture(source, img["src"])
        if number:
            img["loading"] = "lazy"
        figure = soup.new_tag("figure")
        img.parent.insert_before(figure)
        paragraph = img.parent
        figure.append(img.extract())
        if not paragraph.get_text(strip=True):
            paragraph.decompose()
    for hr in soup.find_all("hr"):
        hr.decompose()

    links = []
    for p in soup.find_all("p", recursive=False):
        if is_page_nav(p):
            links = [(a["href"], a.get_text()) for a in p.find_all("a")]
            p.decompose()

    for li in soup.find_all("li"):
        first = next(li.strings, "")
        box = re.match(r"\[([ xX])\] ", first)
        if box:
            node = next(li.strings)
            tick = soup.new_tag("input", type="checkbox")
            if box[1] != " ":
                tick["checked"] = ""
            node.replace_with(first[4:])
            label = soup.new_tag("label")
            for child in list(li.contents):
                label.append(child.extract())
            label.insert(0, tick)
            li.append(label)
            li["class"] = "task"

    make_try_boxes(soup)
    for words, name in (("Pro Tip", "tip"), ("Important:", "tip"), ("📌 Note", "tip"), ("What's Next", "next")):
        for p in soup.find_all("p"):
            if p.contents and starts_bold(p, words):
                p["class"] = name
    for p in soup.find_all("p"):
        if p.find("sub", recursive=False):
            p["class"] = "credit"
    for pre in soup.find_all("pre"):
        pre["tabindex"] = "0"

    used, toc = set(), []
    for heading in soup.find_all(["h2", "h3"]):
        heading["id"] = slug(heading.get_text(), used)

    sections = [soup.new_tag("section", attrs={"class": "sec lead"})]
    for element in list(soup.contents):
        if isinstance(element, Tag) and element.name == "h2":
            text = element.get_text()
            kind = "sec"
            if text.startswith("What You Learned"):
                kind += " learned"
            if text.startswith("Challenge"):
                kind += " challenge"
            sections.append(soup.new_tag("section", attrs={"class": kind}))
            toc.append((element["id"], without_emoji(text)))
        sections[-1].append(element.extract())
    body = "".join(str(s) for s in sections if s.get_text(strip=True) or s.find("img"))
    return title, body, toc, links


def drawing(art, fallback):
    if not art:
        return f'<div class="art big" aria-hidden="true">{fallback}</div>'
    name, facets = art
    paths = "".join(f'<path fill="{color}" d="{d}"/>' for color, d in facets)
    return f'<svg class="art" viewBox="0 0 400 460" role="img" aria-label="{name} folded from paper">{paths}</svg>'


def read_footer():
    """Author, licence and trademark lines, from the README."""
    paragraphs = read_markdown("README.md").find_all("p")

    def paragraph(words):
        return next(p for p in paragraphs if p.get_text().startswith(words))

    author = paragraph("Copyright ©").get_text()
    licence = paragraph("This work is licensed").decode_contents()
    trademark = paragraph("Ubuntu and the Ubuntu logo are trademarks").get_text()
    return (f'<footer class="ft"><p>{esc(author)}. {licence}.</p>'
            f'<p>{esc(trademark)} This is not an official Canonical website.</p>'
            f'<p><a href="{REPO_URL}">The book on GitHub</a></p></footer>')


class Site:
    def __init__(self):
        self.intro, self.groups = read_contents()
        self.pages = [self.intro] + [e for _, entries in self.groups for e in entries]
        readme_title = read_markdown("README.md").h1.get_text()
        self.name, self.headline = (part.strip() for part in readme_title.split(":", 1))
        self.pitch = next(p.get_text() for p in read_markdown(INTRO).find_all("p") if "?" in p.get_text())
        self.chapters = sum(1 for p in self.pages if p["number"])
        self.footer = read_footer()

    def dock(self, current):
        items = []
        previous_numbered = False
        for p in self.pages:
            if previous_numbered and not p["number"]:
                items.append('<span class="sep"></span>')
            previous_numbered = bool(p["number"])
            on = ' class="on" aria-current="page"' if p is current else ""
            items.append(f'<a href="{p["page"]}" title="{esc(p["label"])}" aria-label="{esc(p["label"])}"{on}>{p["icon"]}</a>')
        return ('<nav class="dock" aria-label="Dock">' + "".join(items)
                + '<a class="all" href="index.html" title="Show all chapters" aria-label="Show all chapters">'
                + '<span class="dots">' + "<i></i>" * 9 + "</span></a></nav>")

    def sidebar(self, current, toc):
        out = [f'<nav class="side" aria-label="Contents"><a class="t" href="index.html">{esc(self.name)}</a>'
               '<input type="search" placeholder="Search chapters" aria-label="Search chapters">']
        for group in [[self.intro]] + [entries for _, entries in self.groups]:
            for p in group:
                on = ' on" aria-current="page' if p is current else ""
                number = p["number"] + ". " if p["number"] else ""
                out.append(f'<a class="r{on}" href="{p["page"]}"><span aria-hidden="true">{p["icon"]}</span>'
                           f'{number}{esc(without_emoji(p["name"]))}</a>')
                if p is current:
                    out += [f'<a class="sub" href="#{i}">{esc(text)}</a>' for i, text in toc]
            out.append('<div class="hr"></div>')
        return "".join(out) + "</nav>"

    def shell(self, title, main, current=None, toc=()):
        label = f'Chapter {current["number"]} of {self.chapters}' if current and current["number"] else ""
        options = "".join(f'<option value="{value}">{name}</option>' for value, name in DESIGNS.items())
        bar = (f'<header class="bar"><a href="index.html">{esc(self.name)}</a><span class="bn">{label}</span>'
               f'<label class="sw">Theme <select>{options}</select></label>'
               '<span class="bat" aria-hidden="true"><span class="pct"></span><span class="cell"><i></i></span></span></header>')
        return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{esc(title)}</title>'
                f'<meta name="description" content="{esc((current or {}).get("desc") or self.pitch)}">'
                f'<link id="design" rel="stylesheet" href="designs/desktop.css">{THEME_SCRIPT}</head>'
                f'<body class="{"chap" if current else "contents"}">{bar}{self.dock(current)}{self.sidebar(current, toc)}'
                f'{main}{self.footer}{PAGE_SCRIPT}</body></html>\n')

    def app_link(self, p):
        number = f'<span class="cn">Chapter {p["number"]}</span>' if p["number"] else ""
        return (f'<a class="app" href="{p["page"]}"><span class="e" aria-hidden="true">{p["icon"]}</span>'
                f'<strong>{esc(p["name"])}</strong>{number}<span class="ds">{esc(p["desc"])}</span></a>')

    def contents_page(self):
        groups = [("Start here", [self.intro])] + [
            (name.split(": ", 1)[-1], entries) for name, entries in self.groups]
        parts = "".join(
            f'<section class="part p{i}"><h2>{esc(name)}</h2><div class="two">'
            + "".join(map(self.app_link, entries)) + "</div></section>"
            for i, (name, entries) in enumerate(groups))
        main = (f'<main class="home"><div class="intro"><h1>{esc(self.headline)}</h1>'
                f'<p class="pit">{esc(self.pitch)}</p>{drawing(PENGUIN, "")}</div>'
                f'<div class="parts">{parts}</div></main>')
        return self.shell(self.name, main)

    def book_page(self, current):
        title, body, toc, links = read_page(current)
        # "Chapter 2: " and the emoji are wrapped so that a design can leave them out.
        heading = re.sub(r"^((?:Chapter \d+|Appendix \w|Introduction): )", r'<span class="pre">\1</span>', esc(title, quote=False))
        heading = re.sub(r"( [^\w\s.!?)\"'’]+)$", r'<span class="emo">\1</span>', heading)
        nav = "".join(
            f'<a href="{href}"{" class=go" if text.startswith("Continue") else ""}>{esc(text)}</a>'
            for href, text in sorted(links, key=lambda link: link[1].startswith("Continue")))
        main = (f'<main class="win"><div class="tb"><span>{current["short"]}</span>'
                '<a href="index.html" aria-label="Close and show all chapters">✕</a></div>'
                f'<header class="hero"><div class="hw"><div class="ico" aria-hidden="true">{current["icon"]}</div>'
                f'<h1>{heading}</h1>{drawing(ART.get(current["stem"]), current["icon"])}</div></header>'
                f'<div class="in">{body}<nav class="pn" aria-label="Previous and next">{nav}</nav></div></main>')
        return self.shell(without_emoji(title) + " · " + self.name, main, current, toc)

    def build(self):
        shutil.rmtree(OUT, ignore_errors=True)
        OUT.mkdir()
        shutil.copytree(SITE / "fonts", OUT / "fonts")
        (OUT / "designs").mkdir()
        for design in DESIGNS:
            own = (SITE / "designs" / f"{design}.css").read_text(encoding="utf-8")
            (OUT / "designs" / f"{design}.css").write_text(BASE + own + PRINT, encoding="utf-8", newline="\n")
        (OUT / "index.html").write_text(self.contents_page(), encoding="utf-8", newline="\n")
        for p in self.pages:
            (OUT / p["page"]).write_text(self.book_page(p), encoding="utf-8", newline="\n")
        print(f"{len(self.pages) + 1} pages in {OUT}")


if __name__ == "__main__":
    Site().build()
