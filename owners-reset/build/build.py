#!/usr/bin/env python3
"""Builds the KDP package: print PDF interior, Kindle EPUB, editable DOCX, ebook cover JPG, paperback cover PDF.

Usage:  python3 build/build.py
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import config as C  # noqa: E402
import planner  # noqa: E402

MS = os.path.join(ROOT, "manuscript")
DIST = os.path.join(ROOT, "dist")
WORK = os.path.join(ROOT, "build", ".work")
FONTS = os.path.join(ROOT, "fonts")
os.makedirs(DIST, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

SLUG = "the-owners-reset"


def read_manuscript(target):
    parts = []
    for f in sorted(os.listdir(MS)):
        if f.endswith(".md"):
            parts.append(open(os.path.join(MS, f), encoding="utf-8").read())
    parts.append(planner.ebook_md() if target == "ebook" else planner.print_md())
    parts.append(open(os.path.join(HERE, "notes.md"), encoding="utf-8").read())
    parts.append(closing_md())
    return "\n\n".join(parts)


def closing_md():
    s = ("#* A Small Request\n\nThank you for working through this guide. If it helped you see your business more clearly, "
         "plan a better year, or win back even a few hours a week, would you consider leaving an honest review on Amazon? "
         "Reviews help other business owners decide whether this guide is right for them, and every one is read and appreciated.\n\n"
         "Now close this book, open your calendar, and book your first Weekly CEO Hour.\n")
    if C.AUTHOR_BIO.strip():
        s += f"\n#* About the Author\n\n{C.AUTHOR_BIO.strip()}\n"
    return s


# ---------------------------------------------------------------- preprocessing
def preprocess(src, target):
    """target: print | docx | ebook"""
    toc = []
    keep = "ebook" if target == "ebook" else "print"
    drop = "print" if target == "ebook" else "ebook"
    src = re.sub(rf"<!--{drop}-->.*?<!--/{drop}-->", "", src, flags=re.S)
    src = re.sub(rf"<!--/?{keep}-->", "", src)

    out = []
    for line in src.split("\n"):
        m = re.match(r"^#part (\w+) \| (.+?) \| (.+)$", line)
        if m:
            num, name, tag = m.groups()
            pid = f"part-{num.lower()}"
            toc.append(("part", f"Part {num}", name, pid))
            if target == "print":
                out.append(f'<section class="part-page" id="{pid}"><div class="part-inner"><p class="part-num">Part {num}</p>'
                           f'<h1 class="part-title">{html.escape(name)}</h1><div class="part-rule"></div>'
                           f'<p class="part-tag">{html.escape(tag)}</p></div></section>\n')
            else:
                out.append(f"# Part {num}: {name} {{#{pid} .part}}\n\n*{tag}*\n")
            continue
        m = re.match(r"^#! (\d+) \| (.+)$", line)
        if m:
            n, title = m.groups()
            cid = f"ch-{n}"
            toc.append(("chapter", f"{n}", title, cid))
            if target == "print":
                out.append(f'<p class="ch-label">Chapter {n}</p>\n\n# {title} {{#{cid} .chapter}}\n')
            else:
                out.append(f"# Chapter {n}: {title} {{#{cid}}}\n")
            continue
        m = re.match(r"^#\* (.+)$", line)
        if m:
            title = m.group(1)
            cid = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
            toc.append(("unnumbered", "", title, cid))
            if target == "print":
                out.append(f'<p class="ch-label">&nbsp;</p>\n\n# {title} {{#{cid} .chapter .unnumbered}}\n')
            else:
                out.append(f"# {title} {{#{cid}}}\n")
            continue
        out.append(line)
    src = "\n".join(out)

    def lines(m):
        n = int(m.group(1))
        if target == "print":
            return '<div class="lines">' + '<div class="ln"></div>' * n + "</div>"
        if target == "docx":
            return "\n\n".join(["\\_" * 60] * n)
        return ""

    def numlines(m):
        n = int(m.group(1))
        if target == "print":
            return '<ol class="numlines">' + "<li></li>" * n + "</ol>"
        if target == "docx":
            return "\n".join(f"{i}. " + "\\_" * 55 for i in range(1, n + 1))
        return ""

    src = re.sub(r"\{\{lines (\d+)\}\}", lines, src)
    src = re.sub(r"\{\{numlines (\d+)\}\}", numlines, src)
    pb = {"print": '<div class="pagebreak"></div>',
          "docx": '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```',
          "ebook": ""}[target]
    src = src.replace("{{pagebreak}}", pb)
    if target == "ebook":
        # long underscore blanks read badly in reflowable text; shorten them
        src = re.sub(r"(?:\\_){4,}", "\\_\\_\\_\\_\\_\\_\\_", src)
    leftover = re.findall(r"\{\{[^}]*\}\}", src)
    if leftover:
        raise SystemExit(f"Unprocessed markers: {leftover[:5]}")
    return src, toc


def pandoc(args, inp=None):
    r = subprocess.run(["pandoc"] + args, input=inp, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    if r.stderr.strip():
        print(r.stderr.strip())
    return r.stdout


# ---------------------------------------------------------------- print PDF
def font_face_css():
    f = os.path.join(FONTS, "static")
    faces = [
        ("BookSerif", "Literata-Regular", "100 549", "normal"), ("BookSerif", "Literata-SemiBold", "550 680", "normal"),
        ("BookSerif", "Literata-Bold", "681 900", "normal"), ("BookSerif", "Literata-Italic", "100 549", "italic"),
        ("BookSerif", "Literata-SemiBoldItalic", "550 900", "italic"),
        ("BookDisplay", "Fraunces-Medium", "100 550", "normal"), ("BookDisplay", "Fraunces-SemiBold", "551 680", "normal"),
        ("BookDisplay", "Fraunces-Bold", "681 760", "normal"), ("BookDisplay", "Fraunces-ExtraBold", "761 900", "normal"),
        ("BookSans", "Inter-Regular", "100 450", "normal"), ("BookSans", "Inter-Medium", "451 550", "normal"),
        ("BookSans", "Inter-SemiBold", "551 650", "normal"), ("BookSans", "Inter-Bold", "651 900", "normal"),
    ]
    return "".join(f"@font-face {{ font-family: '{fam}'; src: url('file://{f}/{fn}.ttf'); font-weight: {w}; font-style: {st}; }}\n"
                   for fam, fn, w, st in faces)


def toc_html(toc, pages):
    rows = []
    for kind, label, title, tid in toc:
        pg = pages.get(tid, "000")
        if kind == "part":
            rows.append(f'<div class="toc-part"><span class="tp-label">{label}</span> <span class="toc-part-title">{html.escape(title)}</span></div>')
        else:
            num = f'<span class="toc-num">{label}</span>' if label else '<span class="toc-num"></span>'
            rows.append(f'<div class="toc-row {kind}">{num}<span class="toc-title">{html.escape(title)}</span>'
                        f'<span class="toc-dots"></span><span class="toc-pg">{pg}</span></div>')
    return "\n".join(rows)


def copyright_line():
    return f"Copyright © {C.COPYRIGHT_YEAR} {C.AUTHOR}." if C.AUTHOR.strip() else f"Copyright © {C.COPYRIGHT_YEAR}."


def front_matter_html():
    a = html.escape(C.AUTHOR)
    author_p = f'<p class="tp-author">{a}</p>' if C.AUTHOR.strip() else ''
    isbn = f"<p>ISBN: {html.escape(C.ISBN)}</p>" if C.ISBN else ""
    return f"""
<section class="title-page">
  <p class="tp-kicker">Reset your business in one weekend</p>
  <h1 class="tp-title"><span>The Owner&rsquo;s</span><span class="big">Reset</span></h1>
  <div class="tp-rule"></div>
  <p class="tp-sub">A Research-Backed Coaching Guide<br>and Workbook for Business Owners</p>
  <div class="tp-mark"><svg viewBox="0 0 300 80" xmlns="http://www.w3.org/2000/svg"><circle cx="150" cy="62" r="46" fill="#222"/><rect x="0" y="62" width="300" height="18" fill="#fff"/><rect x="0" y="61" width="300" height="2.4" fill="#222"/><rect x="104" y="69" width="92" height="3" rx="1.5" fill="#222"/><rect x="122" y="76" width="56" height="3" rx="1.5" fill="#222"/></svg></div>
  {author_p}
</section>
<section class="copyright-page">
  <div class="cp-inner">
  <p><strong>{html.escape(C.TITLE)}</strong><br>{html.escape(C.SUBTITLE)}</p>
  <p>{html.escape(copyright_line())} All rights reserved.</p>
  <p>No part of this book may be reproduced, stored, or transmitted in any form or by any means without written permission from the publisher, except for brief quotations in reviews. Purchasers may photocopy the worksheets and planner pages for their own personal business use.</p>
  {isbn}
  <p><strong>Disclaimer.</strong> This book provides general educational information and coaching exercises for business owners. It is not legal, tax, accounting, financial, medical, or mental health advice. Every business is different; consult qualified professionals about your specific situation before making decisions. The author makes no guarantee of any particular business or financial result. Results depend on many factors, including your effort, market, and circumstances.</p>
  <p>The owner stories and examples in this book are illustrative composites. Names and details are fictional, and any resemblance to actual persons or businesses is coincidental.</p>
  </div>
</section>
"""


def build_print():
    src, toc = preprocess(read_manuscript("print"), "print")
    body = pandoc(["-f", "markdown+fenced_divs+pipe_tables+task_lists+smart", "-t", "html5", "--wrap=none"], src)
    css = open(os.path.join(HERE, "print.css"), encoding="utf-8").read()

    def render(pages):
        doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(C.TITLE)}</title>
<style>{font_face_css()}{css}</style></head><body>
{front_matter_html()}
<section class="toc-page"><p class="ch-label">&nbsp;</p><h1 class="chapter unnumbered">Contents</h1>{toc_html(toc, pages)}</section>
<main>{body}</main></body></html>"""
        hp = os.path.join(WORK, "interior.html")
        open(hp, "w", encoding="utf-8").write(doc)
        out = os.path.join(DIST, f"{SLUG}-paperback-interior-8.5x11.pdf")
        node_pdf(hp, out, f"{C.TRIM_W}in", f"{C.TRIM_H}in")
        return out

    out = render({})
    pages = find_pages(out, toc)
    out = render(pages)
    pages2 = find_pages(out, toc)
    if pages2 != pages:
        out = render(pages2)
        pages = pages2
    n = pdf_page_count(out)
    print(f"Print interior: {n} pages -> {out}")
    return out, n, toc, pages


def node_pdf(html_path, out_pdf, w, h):
    js = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://{html_path}', {{ waitUntil: 'networkidle' }});
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({{ path: {json.dumps(out_pdf)}, width: '{w}', height: '{h}', printBackground: true, preferCSSPageSize: true }});
  await b.close();
}})();"""
    run_node(js)


def node_screenshot(html_path, out_img, w, h, scale=1):
    js = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch();
  const p = await b.newPage({{ viewport: {{ width: {w}, height: {h} }}, deviceScaleFactor: {scale} }});
  await p.goto('file://{html_path}', {{ waitUntil: 'networkidle' }});
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({{ path: {json.dumps(out_img)}, type: 'jpeg', quality: 92 }});
  await b.close();
}})();"""
    run_node(js)


def run_node(js):
    jp = os.path.join(WORK, "run.js")
    open(jp, "w").write(js)
    r = subprocess.run(["node", jp], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr)


def pdf_page_texts(pdf):
    from pypdf import PdfReader
    return [re.sub(r"[^a-z0-9]", "", (p.extract_text() or "").lower()) for p in PdfReader(pdf).pages]


def pdf_page_count(pdf):
    from pypdf import PdfReader
    return len(PdfReader(pdf).pages)


def find_pages(pdf, toc):
    texts = pdf_page_texts(pdf)
    # skip front matter + contents: start searching after the page that holds the last TOC entry
    start = 0
    for i, t in enumerate(texts):
        if "contents" in t[:40]:
            start = i + 1
    # contents may span 2 pages; move past any page that still looks like a TOC (many entries)
    while start < len(texts) and sum(1 for _, _, title, _ in toc if re.sub(r"[^a-z0-9]", "", title.lower()) in texts[start]) > 4:
        start += 1
    pages, i = {}, start
    for kind, label, title, tid in toc:
        key = re.sub(r"[^a-z0-9]", "", title.lower())
        if kind == "chapter":
            key = "chapter" + label + key
        elif kind == "part":
            key = re.sub(r"[^a-z0-9]", "", label.lower()) + key
        j = i
        while j < len(texts) and key not in texts[j]:
            j += 1
        if j == len(texts):
            raise SystemExit(f"Could not locate '{title}' in PDF")
        pages[tid] = str(j + 1)
        i = j
    return pages


# ---------------------------------------------------------------- EPUB

def add_cover_alt(epub):
    """Give the eBook cover image alt text (KDP accessibility: all informative images described)."""
    import zipfile, shutil
    by = f", by {C.AUTHOR}" if C.AUTHOR.strip() else ""
    alt = html.escape(f"Book cover: {C.TITLE}, {C.SUBTITLE}{by}. An orange sun setting over a dark navy sea.", quote=True)
    tmp = epub + ".tmp"
    with zipfile.ZipFile(epub) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith("cover.xhtml"):
                t = data.decode("utf-8")
                t = t.replace('preserveAspectRatio="xMidYMid">',
                              f'preserveAspectRatio="xMidYMid" role="img" aria-label="{alt}">\n<title>{alt}</title>', 1)
                assert "aria-label" in t, "cover alt text not inserted"
                data = t.encode("utf-8")
            zout.writestr(item, data, compress_type=zipfile.ZIP_STORED if item.filename == "mimetype" else zipfile.ZIP_DEFLATED)
    shutil.move(tmp, epub)

def build_epub(cover_jpg):
    src, _ = preprocess(read_manuscript("ebook"), "ebook")
    front = f"""# Copyright {{.unnumbered}}

**{C.TITLE}: {C.SUBTITLE}**

{copyright_line()} All rights reserved.

No part of this book may be reproduced, stored, or transmitted in any form or by any means without written permission from the publisher, except for brief quotations in reviews.

**Disclaimer.** This book provides general educational information and coaching exercises for business owners. It is not legal, tax, accounting, financial, medical, or mental health advice. Every business is different; consult qualified professionals about your specific situation before making decisions. The author makes no guarantee of any particular business or financial result.

The owner stories and examples in this book are illustrative composites. Names and details are fictional, and any resemblance to actual persons or businesses is coincidental.

"""
    meta = os.path.join(WORK, "epub-meta.yaml")
    open(meta, "w").write(
        f"---\ntitle:\n- type: main\n  text: {json.dumps(C.TITLE)}\n- type: subtitle\n  text: {json.dumps(C.SUBTITLE)}\n"
        + (f"creator:\n- role: author\n  text: {json.dumps(C.AUTHOR)}\n" if C.AUTHOR.strip() else "")
        + f"lang: en-US\nrights: {json.dumps(copyright_line())}\n---\n")
    out = os.path.join(DIST, f"{SLUG}-kindle.epub")
    pandoc(["-f", "markdown+fenced_divs+pipe_tables+task_lists+smart", "-t", "epub3", "-o", out,
            "--metadata-file", meta, "--toc", "--toc-depth=1", "--split-level=1",
            "--css", os.path.join(HERE, "epub.css"), "--epub-cover-image", cover_jpg,
            "--epub-embed-font", os.path.join(FONTS, "static", "Fraunces-Bold.ttf"),
            "--epub-title-page=true"], front + src)
    add_cover_alt(out)
    print(f"EPUB -> {out}")
    return out


# ---------------------------------------------------------------- DOCX
def build_docx():
    src, _ = preprocess(read_manuscript("docx"), "docx")
    ref = os.path.join(WORK, "reference.docx")
    subprocess.run(["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"], check=True)
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    d = Document(ref)
    for s in d.sections:
        s.page_width, s.page_height = Inches(C.TRIM_W), Inches(C.TRIM_H)
        s.left_margin = s.right_margin = Inches(0.875)
        s.top_margin = s.bottom_margin = Inches(0.85)
    bymame = {x.name.lower(): x for x in d.styles if x.name}
    for name in ("normal", "body text", "first paragraph", "compact"):
        if name in bymame:
            bymame[name].font.name = "Georgia"
            bymame[name].font.size = Pt(11.5)
    for name, size in (("heading 1", 26), ("heading 2", 17), ("heading 3", 14)):
        h = bymame[name]
        h.font.name = "Georgia"
        h.font.size = Pt(size)
        h.font.color.rgb = RGBColor(0x11, 0x1a, 0x2e)
        if name == "heading 1":
            h.paragraph_format.page_break_before = True
    d.save(ref)
    head = f"""---
title: {json.dumps(C.TITLE)}
subtitle: {json.dumps(C.SUBTITLE)}
{('author: ' + json.dumps(C.AUTHOR)) if C.AUTHOR.strip() else ''}
---

{copyright_line()} All rights reserved. Purchasers may photocopy the worksheets and planner pages for their own personal business use.

**Disclaimer.** This book provides general educational information and coaching exercises for business owners. It is not legal, tax, accounting, financial, medical, or mental health advice. Consult qualified professionals about your specific situation. The owner stories and examples are illustrative composites; names and details are fictional.

"""
    out = os.path.join(DIST, f"{SLUG}-editable-manuscript.docx")
    pandoc(["-f", "markdown+fenced_divs+pipe_tables+task_lists+smart+raw_attribute", "-t", "docx", "-o", out,
            "--reference-doc", ref, "--toc", "--toc-depth=1"], head + src)
    print(f"DOCX -> {out}")
    return out


# ---------------------------------------------------------------- covers
# Editorial design: cream paper, ink-navy type, a flat terracotta sun rising over a navy sea.
INK, CREAM, SEA, SUN = "#1d2b3a", "#f2ebde", "#1d2b3a", "#c4583a"
HORIZON = 0.715   # horizon height as a fraction of the trimmed front cover


def sea_svg(full_w, full_h, horizon_y, sun_cx, sun_r, stripes_cx):
    """Full-bleed art layer, all units in inches (scaled x100 in the viewBox)."""
    k = 100
    W, H, hy = full_w * k, full_h * k, horizon_y * k
    parts = [f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="{CREAM}"/>']
    if sun_cx is not None:
        parts.append(f'<circle cx="{sun_cx * k:.1f}" cy="{hy:.1f}" r="{sun_r * k:.1f}" fill="{SUN}"/>')
    parts.append(f'<rect x="0" y="{hy:.1f}" width="{W:.1f}" height="{H - hy:.1f}" fill="{SEA}"/>')
    if stripes_cx is not None:
        r = sun_r * k
        for i, (wf, gap) in enumerate(((1.30, .10), (1.00, .22), (.70, .34), (.42, .46), (.18, .58))):
            w, y, h = r * wf, hy + r * gap, r * .055
            parts.append(f'<rect x="{stripes_cx * k - w / 2:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="{SUN}" opacity="{1 - i * .14:.2f}"/>')
    return (f'<svg class="art" viewBox="0 0 {W:.1f} {H:.1f}" width="{full_w}in" height="{full_h}in" '
            f'xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>')


def front_face_html(x, y, w, h):
    """Type layer for the front, positioned over the trimmed front area (inches)."""
    u = w
    hz = h * HORIZON
    return f"""<div class="face" style="left:{x}in;top:{y}in;width:{w}in;height:{h}in;--u:{u / 100:.4f}in">
  <div class="f-kicker">Reset your business in one weekend</div>
  <div class="f-title"><span class="t1">The Owner&rsquo;s</span><span class="t2">Reset</span></div>
  <div class="f-rule"></div>
  <div class="f-sub">A Research-Backed Coaching Guide<br>and Workbook for Business Owners</div>
  {f'<div class="f-author" style="top:{hz + (h - hz) * .62:.3f}in">{html.escape(C.AUTHOR)}</div>' if C.AUTHOR.strip() else f'<div class="f-tag" style="top:{hz + (h - hz) * .62:.3f}in">{html.escape(C.TAGLINE)}</div>'}
</div>"""


def build_ebook_cover():
    css = open(os.path.join(HERE, "cover.css"), encoding="utf-8").read()
    w, h = 6.25, 10.0   # 1600 x 2560 px at 256 px/in
    hz = h * HORIZON
    art = sea_svg(w, h, hz, w * .70, w * .25, w * .70)
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{font_face_css()}{css}
html,body{{margin:0;width:{w}in;height:{h}in;overflow:hidden;}}</style></head>
<body><div class="sheet" style="width:{w}in;height:{h}in">{art}{front_face_html(0, 0, w, h)}</div></body></html>"""
    hp = os.path.join(WORK, "ebook-cover.html")
    open(hp, "w").write(doc)
    out = os.path.join(DIST, f"{SLUG}-kindle-cover-1600x2560.jpg")
    # CSS inch = 96px; scale so 6.25in -> 1600px
    node_screenshot(hp, out, 600, 960, scale=1600 / 600)
    print(f"eBook cover -> {out}")
    return out


BACK_COPY = """
  <p class="b-hook">Your business grew.<br>So did your hours.</p>
  <p>You didn&rsquo;t start a business to become its most overworked employee. Yet for many owners, every year looks the same: busy, reactive, and over before the big plans ever begin.</p>
  <p><em>The Owner&rsquo;s Reset</em> is a practical, research-backed coaching guide and workbook. It walks you step by step through a deliberate business year, starting with one focused planning weekend.</p>
  <ul>
    <li><strong>Look back honestly</strong> with a numbers-based year in review</li>
    <li><strong>Choose one Big Goal</strong> and the weekly actions that drive it</li>
    <li><strong>Pull the four growth levers</strong> and price with confidence</li>
    <li><strong>Get out of the weeds</strong> with simple systems and delegation</li>
    <li><strong>Stay calm under pressure</strong> with science-based tools for hard business moments</li>
    <li><strong>Execute all year</strong> with 90-day sprints and the Weekly CEO Hour</li>
  </ul>
  <p>Includes {ws} worksheets, a fully worked example plan, and an undated 12-month planner, so you can start any time.</p>
"""


def build_paperback_cover(page_count, worksheets):
    pc = page_count + (page_count % 2)  # KDP counts an even number of pages
    spine = round(pc * C.SPINE_PER_PAGE_WHITE, 4)
    b = 0.125
    W = b * 2 + C.TRIM_W * 2 + spine
    H = C.TRIM_H + b * 2
    hz = b + C.TRIM_H * HORIZON
    front_x = b + C.TRIM_W + spine
    sun_cx = front_x + C.TRIM_W * .70
    art = sea_svg(W, H, hz, sun_cx, C.TRIM_W * .22, sun_cx)
    css = open(os.path.join(HERE, "cover.css"), encoding="utf-8").read()
    spine_html = ""
    if pc > 79:
        spine_html = (f'<div class="spine" style="left:{b + C.TRIM_W}in;width:{spine}in;top:0;height:{hz}in">'
                      f'<div class="spine-text"><span class="s-title">The Owner&rsquo;s Reset</span>'
                      + (f'<span class="s-author">{html.escape(C.AUTHOR)}</span>' if C.AUTHOR.strip() else '')
                      + '</div></div>')
    back = (f'<div class="back" style="left:{b + 0.7}in;top:{b + 0.7}in;width:{C.TRIM_W - 1.4}in">'
            + BACK_COPY.format(ws=worksheets) + "</div>"
            + f'<div class="b-tag" style="left:{b + 0.7}in;top:{hz + 0.55}in;width:{C.TRIM_W - 3.6}in">'
              f'Plan your best year.<br>Grow your profit.<br>Get your time back.</div>')  # no barcode box: KDP adds its own white box and barcode at the lower right
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{font_face_css()}{css}
@page {{ size: {W}in {H}in; margin: 0; }}
html,body{{margin:0;}}</style></head><body>
<div class="sheet" style="width:{W}in;height:{H}in">{art}{back}{spine_html}{front_face_html(front_x, b, C.TRIM_W, C.TRIM_H)}</div>
</body></html>"""
    hp = os.path.join(WORK, "paperback-cover.html")
    open(hp, "w").write(doc)
    out = os.path.join(DIST, f"{SLUG}-paperback-cover-8.5x11-{pc}pages.pdf")
    for f in os.listdir(DIST):
        if f.startswith(f"{SLUG}-paperback-cover-") and f != os.path.basename(out):
            os.remove(os.path.join(DIST, f))
    node_pdf(hp, out, f"{W}in", f"{H}in")
    print(f"Paperback cover ({W:.3f} x {H:.3f} in, spine {spine} in) -> {out}")
    return out, W, H, spine, pc


def count_worksheets():
    n = 0
    for f in os.listdir(MS):
        if f.endswith(".md"):
            n += len(re.findall(r"^### Worksheet", open(os.path.join(MS, f), encoding="utf-8").read(), re.M))
    return n


if __name__ == "__main__":
    pdf, n, toc, pages = build_print()
    cover = build_ebook_cover()
    build_epub(cover)
    build_docx()
    build_paperback_cover(n, count_worksheets())
    json.dump({"pages": n, "toc_pages": pages}, open(os.path.join(WORK, "stats.json"), "w"), indent=1)
