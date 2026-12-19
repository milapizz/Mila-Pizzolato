#!/usr/bin/env python3
"""Versione Kindle dei libri di Noemi: un EPUB 3 a testo adattabile per libro e la copertina JPG da caricare su KDP.

Usa gli stessi testi, illustrazioni e impostazioni di build.py. Va lanciato dopo build.py, che crea la copertina in PDF.
Uso: python3 make_epub.py [numeri dei libri]
"""
import datetime
import html
import re
import subprocess
import sys
import uuid
import zipfile
from io import BytesIO

from PIL import Image

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, body_html, cover_html, inline, parse, render

SERIE = "Le storie di Noemi"
ANNO = datetime.date.today().year


def xhtml(title, body, lang="it"):
    body = re.sub(r"<br>", "<br/>", body)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}">
<head><meta charset="utf-8"/><title>{html.escape(title)}</title><link rel="stylesheet" type="text/css" href="../style.css"/></head>
<body>
{body}
</body>
</html>
"""


def css(b):
    acc = b["accent"]
    return f"""@font-face {{ font-family: "Fredoka"; font-weight: bold; src: url(fonts/Fredoka-600.ttf); }}
@font-face {{ font-family: "Patrick Hand"; src: url(fonts/PatrickHand.ttf); }}
body {{ margin: 0 3%; line-height: 1.6; }}
p {{ margin: 0 0 0.6em; text-indent: 0; text-align: left; }}
h1, h2, h3, .num, .serie, .continua {{ font-family: "Fredoka", sans-serif; }}
.titolo {{ text-align: center; margin-top: 18%; }}
.titolo p {{ text-align: center; }}
.titolo .serie {{ font-size: 0.8em; letter-spacing: 0.15em; text-transform: uppercase; color: {acc}; font-weight: bold; }}
.titolo h1 {{ font-size: 2em; line-height: 1.15; margin: 0.8em 0 0.4em; font-weight: bold; }}
.titolo .sub {{ font-size: 1.1em; margin-bottom: 2.5em; }}
.titolo .aut {{ font-size: 1.15em; font-weight: bold; }}
.titolo .eta {{ margin-top: 2em; font-size: 0.9em; color: {acc}; }}
.copyright {{ margin-top: 30%; font-size: 0.85em; text-align: center; }}
.copyright p {{ text-align: center; }}
.dedica {{ margin-top: 30%; text-align: center; font-family: "Patrick Hand", cursive; font-size: 1.3em; line-height: 1.5; }}
.dedica p {{ text-align: center; }}
.vign {{ margin: 0 0 1em; text-align: center; }}
.vign img {{ width: 100%; max-width: 100%; }}
.num {{ text-align: center; color: {acc}; font-size: 0.85em; letter-spacing: 0.2em; text-transform: uppercase; font-weight: bold; margin: 0.4em 0 0; }}
h2 {{ text-align: center; font-size: 1.6em; line-height: 1.2; margin: 0.2em 0 1em; font-weight: bold; }}
.cap {{ font-family: "Fredoka", sans-serif; font-weight: bold; font-size: 1.6em; color: {acc}; }}
.stacco {{ text-align: center; color: {acc}; letter-spacing: 0.5em; margin: 1.2em 0; }}
.nota {{ font-family: "Patrick Hand", cursive; font-size: 1.15em; line-height: 1.45; background-color: #FFF8DC;
         border-left: 4px solid {acc}; padding: 0.5em 0.8em; margin: 1em 0; }}
.nota p {{ margin: 0 0 0.2em; }}
.continua {{ text-align: right; color: {acc}; margin-top: 1.5em; font-weight: bold; }}
.indice ol {{ list-style-type: none; padding: 0; margin: 0; }}
.indice li {{ margin: 0 0 0.7em; }}
.indice a {{ text-decoration: none; }}
.grandi h2 {{ text-align: left; color: {acc}; }}
.grandi .intro {{ font-style: italic; }}
.grandi h3 {{ font-size: 1.1em; margin: 1.2em 0 0.3em; font-weight: bold; }}
"""


def cover_jpg(b):
    """Copertina frontale (stessa grafica della stampa, senza abbondanza) come JPG 1800 px di larghezza."""
    tag = "libro%d" % b["n"]
    src = BUILD / f"{tag}_ebook_cov.html"
    pdf = BUILD / f"{tag}_ebook_cov.pdf"
    src.write_text(cover_html(b), encoding="utf-8")
    render([dict(html=str(src), pdf=str(pdf))])
    out = BUILD / f"{tag}_ebook_cov"
    subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=92", "-scale-to-x", "1800", "-scale-to-y", "-1",
                    "-singlefile", str(pdf), str(out)], check=True)
    return out.with_suffix(".jpg")


def small_jpg(path, width=1200, quality=82):
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True, progressive=False)
    return buf.getvalue()


def build_epub(b):
    chapters = parse((ROOT / "testi" / b["file"]).read_text(encoding="utf-8"))
    cover = cover_jpg(b)
    KDP.mkdir(exist_ok=True)
    cover_out = KDP / (b["out"] + " - copertina Kindle.jpg")
    cover_out.write_bytes(cover.read_bytes())

    ident = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "le-storie-di-noemi/%d" % b["n"])
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    files = {}  # percorso dentro OEBPS -> (bytes, media-type, id, properties)

    def add(path, data, mtype, fid, props=None):
        files[path] = (data if isinstance(data, bytes) else data.encode("utf-8"), mtype, fid, props)

    add("style.css", css(b), "text/css", "css")
    add("fonts/Fredoka-600.ttf", (ROOT / "fonts/static/Fredoka-600.ttf").read_bytes(), "font/ttf", "f1")
    add("fonts/PatrickHand.ttf", (ROOT / "fonts/PatrickHand.ttf").read_bytes(), "font/ttf", "f2")
    add("images/copertina.jpg", small_jpg(cover, 1600, 88), "image/jpeg", "cover-image", "cover-image")

    T = html.escape
    spine = []
    add("text/titolo.xhtml", xhtml(b["title"], f"""<section class="titolo" epub:type="titlepage">
<p class="serie">{SERIE} · {b['n']}</p><h1>{T(b['title'])}</h1><p class="sub">{T(b['subtitle'])}</p>
<p class="aut">{T(AUTORE)}</p><p class="eta">{T(b['age'])}</p></section>"""), "application/xhtml+xml", "titolo")
    spine.append("titolo")
    add("text/copyright.xhtml", xhtml("Copyright", f"""<section class="copyright" epub:type="copyright-page">
<p>{T(b['title'])}<br/>{T(b['subtitle'])}</p><p>{SERIE} · {b['n']}</p>
<p>© {ANNO} {T(AUTORE)}<br/>Tutti i diritti riservati.</p>
<p>Nessuna parte di questo libro può essere riprodotta senza il permesso dell'autrice.</p></section>"""),
        "application/xhtml+xml", "copyright")
    spine.append("copyright")
    dedica = re.sub(r"(<br>)+", lambda m: "<br/>" * len(re.findall("<br>", m.group(0))), b["dedica"])
    add("text/dedica.xhtml", xhtml("Dedica", f'<section class="dedica" epub:type="dedication"><p>{dedica}</p></section>'),
        "application/xhtml+xml", "dedica")
    spine.append("dedica")

    toc_items = []
    for i, c in enumerate(chapters, 1):
        img = "images/cap%02d.jpg" % i
        add(img, small_jpg(ROOT / "immagini" / ("l%d_cap%02d.jpg" % (b["n"], i))), "image/jpeg", "img%02d" % i)
        title = inline(c["title"])
        body = (f'<section epub:type="chapter" id="cap{i}"><div class="vign"><img src="../{img}" '
                f'alt="Illustrazione del capitolo {i}: {T(c["title"])}"/></div>'
                f'<p class="num">Capitolo {i}</p><h2>{title}</h2>\n{body_html(c["body"])}</section>')
        add("text/cap%02d.xhtml" % i, xhtml(c["title"], body), "application/xhtml+xml", "cap%02d" % i)
        spine.append("cap%02d" % i)
        toc_items.append(("text/cap%02d.xhtml" % i, "%d. %s" % (i, c["title"])))

    grandi = "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(p)) for t, p in b["grandi"])
    add("text/grandi.xhtml", xhtml("Per i grandi", '<section class="grandi" epub:type="appendix"><h2>Per i grandi</h2>'
        '<p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi.</p>'
        + grandi + "</section>"), "application/xhtml+xml", "grandi")
    spine.append("grandi")
    toc_items.append(("text/grandi.xhtml", "Per i grandi"))

    li = "\n".join('<li><a href="%s">%s</a></li>' % (h.replace("text/", ""), T(t)) for h, t in toc_items)
    nav = xhtml("Indice", f"""<nav epub:type="toc" id="toc" class="indice"><h2>Indice</h2><ol>
{li}
</ol></nav>
<nav epub:type="landmarks" hidden=""><ol>
<li><a epub:type="toc" href="nav.xhtml">Indice</a></li>
<li><a epub:type="bodymatter" href="cap01.xhtml">Inizio</a></li>
</ol></nav>""")
    add("text/nav.xhtml", nav, "application/xhtml+xml", "nav", "nav")
    spine.insert(3, "nav")  # indice dopo la dedica

    points = "\n".join(f'<navPoint id="np{k}" playOrder="{k}"><navLabel><text>{T(t)}</text></navLabel>'
                       f'<content src="{h}"/></navPoint>' for k, (h, t) in enumerate(toc_items, 1))
    add("toc.ncx", f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{ident}"/></head>
<docTitle><text>{T(b['title'])}</text></docTitle><navMap>
{points}
</navMap></ncx>
""", "application/x-dtbncx+xml", "ncx")

    manifest = "\n".join('<item id="%s" href="%s" media-type="%s"%s/>' % (fid, path, mt, ' properties="%s"' % pr if pr else "")
                         for path, (_, mt, fid, pr) in files.items())
    itemrefs = "\n".join('<itemref idref="%s"/>' % s for s in spine)
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="it">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{ident}</dc:identifier>
<dc:title id="t-main">{T(b['title'])}</dc:title>
<meta refines="#t-main" property="title-type">main</meta>
<dc:title id="t-sub">{T(b['subtitle'])}</dc:title>
<meta refines="#t-sub" property="title-type">subtitle</meta>
<dc:creator id="autrice">{T(AUTORE)}</dc:creator>
<meta refines="#autrice" property="role" scheme="marc:relators">aut</meta>
<dc:language>it</dc:language>
<dc:description>{T(b['back'])}</dc:description>
<dc:subject>ADHD</dc:subject>
<dc:subject>Neurodivergenza</dc:subject>
<meta property="belongs-to-collection" id="serie">{SERIE}</meta>
<meta refines="#serie" property="collection-type">series</meta>
<meta refines="#serie" property="group-position">{b['n']}</meta>
<meta property="dcterms:modified">{modified}</meta>
<meta name="cover" content="cover-image"/>
</metadata>
<manifest>
{manifest}
</manifest>
<spine toc="ncx">
{itemrefs}
</spine>
</package>
"""
    out = KDP / (b["out"] + " - Kindle.epub")
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        for path, (data, *_rest) in files.items():
            z.writestr("OEBPS/" + path, data, compress_type=zipfile.ZIP_DEFLATED)
    print(f"{b['title']}: {out.name} ({out.stat().st_size / 1e6:.1f} MB), copertina {Image.open(cover_out).size}")
    return out


if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:]] or [b["n"] for b in BOOKS]
    for b in BOOKS:
        if b["n"] in which:
            build_epub(b)
