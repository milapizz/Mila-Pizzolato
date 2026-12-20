#!/usr/bin/env python3
"""eBook Kindle dell'edizione integrale: EPUB 3 a testo adattabile con le 5 parti e i 50 capitoli.

Usa gli stessi testi e raccordi di make_integrale.py. Va lanciato dopo make_integrale.py:
la copertina dell'eBook è il fronte della copertina rigida, ritagliato senza risvolti.

    python3 make_integrale_epub.py
"""
import datetime
import html
import re
import subprocess
import uuid
import zipfile

from PIL import Image
from pypdf import PdfReader

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, body_html, inline
from make_epub import css, small_jpg, xhtml
from make_integrale import (ANNO, CERNIERA, DEDICA, OUT, PARTI, RETRO, RETRO2, RISVOLTO, SOTTOTITOLO, TH, TITOLO, TW,
                            copertina_html, testi)


def copertina_jpg():
    """Fronte della copertina rigida, dal bordo del libro finito, come JPG 1800 px di larghezza."""
    pagine = len(PdfReader(str(KDP / f"{OUT} - interni copertina rigida.pdf")).pages)
    _, dorso, W, H = copertina_html(pagine)
    out = BUILD / "integrale_ebook_cov"
    subprocess.run(["pdftoppm", "-png", "-r", "400", "-singlefile", str(KDP / f"{OUT} - copertina rigida.pdf"), str(out)], check=True)
    im = Image.open(out.with_suffix(".png")).convert("RGB")
    px = im.width / W
    x0 = RISVOLTO + TW + CERNIERA / 2 + dorso + CERNIERA / 2
    y0 = RISVOLTO + 3
    im = im.crop((round(x0 * px), round(y0 * px), round((x0 + TW) * px), round((y0 + TH) * px)))
    im = im.resize((1800, round(1800 * TH / TW)), Image.LANCZOS)
    dst = KDP / f"{OUT} - copertina Kindle.jpg"
    im.save(dst, "JPEG", quality=92)
    return dst


def stile():
    base = css(dict(accent="#7C3AED"))
    base += """.apertura { text-align: center; margin-top: 4%; }
.apertura p { text-align: center; }
.apertura img { width: 70%; max-width: 70%; }
.apertura .lab { font-family: "Fredoka", sans-serif; font-weight: bold; letter-spacing: 0.25em; text-transform: uppercase; margin-top: 1em; }
.apertura h1 { font-size: 1.8em; line-height: 1.15; margin: 0.3em 0; font-weight: bold; }
.apertura .sub { font-style: italic; }
.indice li.parte { margin-top: 1.2em; font-weight: bold; }
.grandi h4 { font-family: "Fredoka", sans-serif; font-size: 1.25em; margin: 1.6em 0 0.2em; font-weight: bold; }
"""
    for b in BOOKS:
        a = b["accent"]
        base += (f".p{b['n']} .num, .p{b['n']} .cap, .p{b['n']} .stacco, .p{b['n']} .continua, .p{b['n']} .lab, "
                 f".p{b['n']} h4, li.p{b['n']} a {{ color: {a}; }}\n.p{b['n']} .nota {{ border-left-color: {a}; }}\n")
    return base


def main():
    parti = testi()
    cover = copertina_jpg()
    ident = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "le-storie-di-noemi/integrale")
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    T = html.escape
    files, spine, toc = {}, [], []  # toc: (livello, href, titolo)

    def add(path, data, mtype, fid, props=None, in_spine=False):
        files[path] = (data if isinstance(data, bytes) else data.encode("utf-8"), mtype, fid, props)
        if in_spine:
            spine.append(fid)

    X = "application/xhtml+xml"
    add("style.css", stile(), "text/css", "css")
    add("fonts/Fredoka-600.ttf", (ROOT / "fonts/static/Fredoka-600.ttf").read_bytes(), "font/ttf", "f1")
    add("fonts/PatrickHand.ttf", (ROOT / "fonts/PatrickHand.ttf").read_bytes(), "font/ttf", "f2")
    add("images/copertina.jpg", small_jpg(cover, 1600, 88), "image/jpeg", "cover-image", "cover-image")
    add("text/titolo.xhtml", xhtml(TITOLO, f"""<section class="titolo" epub:type="titlepage">
<p class="serie">Edizione integrale</p><h1>{TITOLO}</h1><p class="sub">{SOTTOTITOLO}</p><p class="aut">{T(AUTORE)}</p></section>"""),
        X, "titolo", in_spine=True)
    add("text/copyright.xhtml", xhtml("Copyright", f"""<section class="copyright" epub:type="copyright-page">
<p>{TITOLO}<br/>{SOTTOTITOLO}<br/>Edizione integrale</p><p>Contiene: {" · ".join(T(b["title"]) for b in BOOKS)}</p>
<p>© {ANNO} {T(AUTORE)}<br/>Tutti i diritti riservati.</p>
<p>Nessuna parte di questo libro può essere riprodotta senza il permesso dell'autrice.</p></section>"""), X, "copyright", in_spine=True)
    add("text/dedica.xhtml", xhtml("Dedica", '<section class="dedica" epub:type="dedication"><p>%s</p></section>' % DEDICA.replace("<br>", "<br/>")),
        X, "dedica", in_spine=True)
    spine.append("nav")

    k = 0
    for p, b in enumerate(BOOKS):
        n = b["n"]
        img = f"images/parte{n}.jpg"
        add(img, small_jpg(ROOT / "immagini" / f"l{n}_copertina.jpg", 900, 76), "image/jpeg", f"imgp{n}")
        href = f"text/parte{n}.xhtml"
        add(href, xhtml(b["title"], f"""<section class="apertura p{n}" epub:type="part"><img src="../{img}" alt="{T(b['title'])}"/>
<p class="lab">{PARTI[p]}</p><h1>{T(b['title'])}</h1><p class="sub">{T(b['subtitle'])}</p></section>"""), X, f"parte{n}", in_spine=True)
        toc.append((1, href, f"{PARTI[p]} · {b['title']}", n))
        for i, c in enumerate(parti[n], 1):
            k += 1
            img = "images/cap%02d.jpg" % k
            add(img, small_jpg(ROOT / "immagini" / ("l%d_cap%02d.jpg" % (n, i)), 1000, 74), "image/jpeg", "img%02d" % k)
            href = "text/cap%02d.xhtml" % k
            body = (f'<section epub:type="chapter" id="cap{k}" class="p{n}"><div class="vign"><img src="../{img}" '
                    f'alt="Illustrazione del capitolo {k}: {T(c["title"])}"/></div>'
                    f'<p class="num">Capitolo {k}</p><h2>{inline(c["title"])}</h2>\n{body_html(c["body"])}</section>')
            add(href, xhtml(c["title"], body), X, "cap%02d" % k, in_spine=True)
            toc.append((2, href, f"{k}. {c['title']}", n))

    grandi = "".join(f'<div class="p{b["n"]}"><h4>{T(b["title"])}</h4>'
                     + "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(p)) for t, p in b["grandi"]) + "</div>" for b in BOOKS)
    add("text/grandi.xhtml", xhtml("Per i grandi", '<section class="grandi" epub:type="appendix"><h2>Per i grandi</h2>'
        '<p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi, '
        'divisa secondo le cinque parti del libro.</p>' + grandi + "</section>"), X, "grandi", in_spine=True)
    toc.append((1, "text/grandi.xhtml", "Per i grandi", 0))

    # indice annidato: parti con i loro capitoli
    li, aperto = [], False
    for liv, href, t, n in toc:
        a = '<a href="%s">%s</a>' % (href.replace("text/", ""), T(t))
        if liv == 1:
            if aperto:
                li.append("</ol></li>")
            aperto = n != 0
            li.append(f'<li class="parte p{n}">{a}' + ("<ol>" if aperto else "</li>"))
        else:
            li.append(f'<li class="p{n}">{a}</li>')
    nav = xhtml("Indice", f"""<nav epub:type="toc" id="toc" class="indice"><h2>Indice</h2><ol>
{"".join(li)}
</ol></nav>
<nav epub:type="landmarks" hidden=""><ol>
<li><a epub:type="toc" href="nav.xhtml">Indice</a></li>
<li><a epub:type="bodymatter" href="parte1.xhtml">Inizio</a></li>
</ol></nav>""")
    add("text/nav.xhtml", nav, X, "nav", "nav")

    punti, ordine, aperto = [], 0, False
    for liv, href, t, n in toc:
        ordine += 1
        np = f'<navPoint id="np{ordine}" playOrder="{ordine}"><navLabel><text>{T(t)}</text></navLabel><content src="{href.replace("text/", "text/")}"/>'
        if liv == 1:
            if aperto:
                punti.append("</navPoint>")
            punti.append(np)
            aperto = True
        else:
            punti.append(np + "</navPoint>")
    punti.append("</navPoint>")
    add("toc.ncx", f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{ident}"/></head>
<docTitle><text>{TITOLO}</text></docTitle><navMap>
{"".join(punti)}
</navMap></ncx>
""", "application/x-dtbncx+xml", "ncx")

    manifest = "\n".join('<item id="%s" href="%s" media-type="%s"%s/>' % (fid, path, mt, ' properties="%s"' % pr if pr else "")
                         for path, (_, mt, fid, pr) in files.items())
    itemrefs = "\n".join('<itemref idref="%s"/>' % s for s in spine)
    descr = re.sub(r"\s+", " ", f"{RETRO} {RETRO2}")
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="it">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{ident}</dc:identifier>
<dc:title id="t-main">{TITOLO}</dc:title>
<meta refines="#t-main" property="title-type">main</meta>
<dc:title id="t-sub">{SOTTOTITOLO} – Edizione integrale</dc:title>
<meta refines="#t-sub" property="title-type">subtitle</meta>
<dc:creator id="autrice">{T(AUTORE)}</dc:creator>
<meta refines="#autrice" property="role" scheme="marc:relators">aut</meta>
<dc:language>it</dc:language>
<dc:description>{T(descr)}</dc:description>
<dc:subject>ADHD</dc:subject>
<dc:subject>Neurodivergenza</dc:subject>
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
    out = KDP / f"{OUT} - Kindle.epub"
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        for path, (data, *_r) in files.items():
            z.writestr("OEBPS/" + path, data, compress_type=zipfile.ZIP_DEFLATED)
    print(f"{TITOLO}: {out.name} ({out.stat().st_size / 1e6:.1f} MB), {k} capitoli, copertina {Image.open(cover).size}")


if __name__ == "__main__":
    main()
