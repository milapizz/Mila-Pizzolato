#!/usr/bin/env python3
"""eBook Kindle del romanzo "Il luna park nella mia testa": EPUB 3 a testo adattabile, 5 parti e 50 capitoli.

Stessi testi del romanzo stampato (dialoghi con i caporali, disegni anime e dediche nelle aperture delle parti).
Va lanciato dopo make_romanzo.py: la copertina dell'eBook è il fronte della copertina KDP, ritagliato senza abbondanza.

    python3 make_romanzo_epub.py
"""
import datetime
import html
import re
import subprocess
import uuid
import zipfile

from PIL import Image
from pypdf import PdfReader

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, OUT as PDFDIR, inline
from make_epub import small_jpg, xhtml
from make_integrale import PARTI, testi
from make_romanzo import ANNO, BLEED, DEDICA, OUT, nomi_amici, PROLOGO, PROLOGO_TITOLO, RETRO, RETRO2, SOTTOTITOLO, SPESSORE, TH, TITOLO, TW, corpo_html, dialoghi

CSS = """@font-face { font-family: "Patrick Hand"; src: url(fonts/PatrickHand.ttf); }
body { margin: 0 3%; line-height: 1.5; }
p { margin: 0; text-indent: 1.3em; text-align: justify; }
p.primo { text-indent: 0; }
.titolo { text-align: center; margin-top: 20%; }
.titolo p { text-align: center; text-indent: 0; }
.titolo h1 { font-size: 2em; line-height: 1.15; margin: 0 0 0.5em; font-weight: bold; }
.titolo .sub { font-style: italic; font-size: 1.1em; margin-bottom: 2.5em; }
.titolo .aut { letter-spacing: 0.12em; text-transform: uppercase; }
.titolo .gen { margin-top: 3em; font-size: 0.85em; letter-spacing: 0.3em; text-transform: uppercase; }
.copyright { margin-top: 30%; font-size: 0.85em; }
.copyright p, .dedica p { text-align: center; text-indent: 0; margin-bottom: 0.8em; }
.dedica { margin-top: 30%; font-style: italic; font-size: 1.1em; line-height: 1.6; }
.apertura { text-align: center; margin-top: 6%; }
.apertura p { text-align: center; text-indent: 0; }
.apertura .lab { font-size: 0.9em; letter-spacing: 0.3em; text-transform: uppercase; }
.apertura h1 { font-size: 1.7em; line-height: 1.15; margin: 0.3em 0 1em; font-weight: bold; }
.apertura img, .finale img { width: 90%; max-width: 90%; }
.apertura .ded { font-style: italic; margin-top: 1.5em; line-height: 1.55; }
.finale { text-align: center; margin-top: 15%; }
.num { text-align: center; text-indent: 0; font-size: 0.85em; letter-spacing: 0.3em; text-transform: uppercase; margin: 2em 0 0; }
h2.prol { margin-top: 3em; }
h2 { text-align: center; font-size: 1.5em; line-height: 1.2; margin: 0.3em 0 1.5em; font-weight: bold; }
.stacco { text-align: center; margin: 1em 0; letter-spacing: 0.6em; }
.nota { font-family: "Patrick Hand", cursive; font-size: 1.12em; line-height: 1.4; border-left: 3px solid #555; padding-left: 0.7em; margin: 1em 0 1em 1em; }
.nota p { text-indent: 0; text-align: left; margin: 0 0 0.15em; }
.indice ol { list-style-type: none; padding: 0; margin: 0; }
.indice li { margin: 0 0 0.5em; }
.indice li.parte { margin-top: 1.2em; font-weight: bold; }
.indice li li { font-weight: normal; }
.indice a { text-decoration: none; }
.grandi h2 { text-align: left; }
.grandi p { text-indent: 0; margin-bottom: 0.6em; }
.grandi .intro { font-style: italic; }
.grandi h4 { font-size: 1.2em; margin: 1.6em 0 0.2em; font-weight: bold; }
.grandi h3 { font-size: 1.05em; font-style: italic; margin: 1em 0 0.3em; font-weight: bold; }
"""


AMICI_CSS = """p { text-align: left; }
.titolo .aut { font-size: 0.75em; color: #666; }
"""


def copertina_jpg():
    """Fronte della copertina KDP, senza abbondanza, come JPG 1800 px di larghezza."""
    pagine = len(PdfReader(str(KDP / f"{OUT} - interni KDP.pdf")).pages)
    dorso = round(pagine * SPESSORE, 2)
    W = 2 * (TW + BLEED) + dorso
    out = BUILD / "romanzo_ebook_cov"
    subprocess.run(["pdftoppm", "-png", "-r", "330", "-singlefile", str(KDP / f"{OUT} - copertina KDP.pdf"), str(out)], check=True)
    im = Image.open(out.with_suffix(".png")).convert("RGB")
    px = im.width / W
    x0, y0 = BLEED + TW + dorso, BLEED
    im = im.crop((round(x0 * px), round(y0 * px), round((x0 + TW) * px), round((y0 + TH) * px)))
    im = im.resize((1800, round(1800 * TH / TW)), Image.LANCZOS)
    dst = KDP / f"{OUT} - copertina Kindle.jpg"
    im.save(dst, "JPEG", quality=92)
    return dst


def copertina_amici():
    """Fronte della copertina con il nome dell'autrice piccolo, preparato da make_romanzo.cellulare()."""
    im = Image.open(BUILD / "romanzo_tel_fronte.jpg").convert("RGB")
    im = im.resize((1800, round(1800 * im.height / im.width)), Image.LANCZOS)
    dst = BUILD / "romanzo_amici_copertina.jpg"
    im.save(dst, "JPEG", quality=92)
    return dst


def main(amici=False):
    """amici=True: la versione per amici e parenti, con i nomi del PDF per cellulare, il nome dell'autrice piccolo
    in copertina e il testo allineato a sinistra."""
    parti = nomi_amici(testi()) if amici else testi()
    cover = copertina_amici() if amici else copertina_jpg()
    ident = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL, "le-storie-di-noemi/romanzo" + ("-amici" if amici else ""))
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    T = html.escape
    files, spine, toc = {}, [], []  # toc: (livello, href, titolo)
    X = "application/xhtml+xml"

    def add(path, data, mtype, fid, props=None, in_spine=False):
        files[path] = (data if isinstance(data, bytes) else data.encode("utf-8"), mtype, fid, props)
        if in_spine:
            spine.append(fid)

    def testo(s):  # i simboli decorativi non ci sono in tutti i Kindle
        return s.replace('<div class="stacco">✦</div>', '<p class="stacco">* * *</p>')

    add("style.css", CSS + (AMICI_CSS if amici else ""), "text/css", "css")
    add("fonts/PatrickHand.ttf", (ROOT / "fonts/PatrickHand.ttf").read_bytes(), "font/ttf", "f1")
    add("images/copertina.jpg", small_jpg(cover, 1600, 88), "image/jpeg", "cover-image", "cover-image")
    add("text/titolo.xhtml", xhtml(TITOLO, f"""<section class="titolo" epub:type="titlepage"><h1>{TITOLO}</h1>
<p class="sub">{SOTTOTITOLO}</p><p class="aut">{T(AUTORE)}</p><p class="gen">Romanzo</p></section>"""), X, "titolo", in_spine=True)
    add("text/copyright.xhtml", xhtml("Copyright", f"""<section class="copyright" epub:type="copyright-page">
<p>{TITOLO}<br/>{SOTTOTITOLO}<br/>Le storie di Noemi</p>
<p>Il romanzo raccoglie la storia dei libri {" · ".join("<i>%s</i>" % T(b["title"]) for b in BOOKS)}.</p>
<p>© {ANNO} {T(AUTORE)}<br/>Tutti i diritti riservati.</p>
<p>Nessuna parte di questo libro può essere riprodotta senza il permesso dell'autrice.</p></section>"""), X, "copyright", in_spine=True)
    add("text/dedica.xhtml", xhtml("Dedica", f'<section class="dedica" epub:type="dedication"><p>{DEDICA}</p></section>'),
        X, "dedica", in_spine=True)
    spine.append("nav")

    add("text/prologo.xhtml", xhtml(PROLOGO_TITOLO, f'<section epub:type="prologue"><h2 class="prol">{PROLOGO_TITOLO}</h2>\n{corpo_html(PROLOGO)}</section>'),
        X, "prologo", in_spine=True)
    toc.append((1, "text/prologo.xhtml", PROLOGO_TITOLO, 0))
    k = 0
    for p, b in enumerate(BOOKS):
        n = b["n"]
        img = f"images/parte{n}.jpg"
        add(img, small_jpg(ROOT / "immagini" / "romanzo" / f"parte{n}.jpg", 1000, 78), "image/jpeg", f"imgp{n}")
        href = f"text/parte{n}.xhtml"
        add(href, xhtml(b["title"], f"""<section class="apertura" epub:type="part"><p class="lab">{PARTI[p]}</p><h1>{T(b['title'])}</h1>
<img src="../{img}" alt="Noemi, {T(PARTI[p].lower())}"/><p class="ded">{b['dedica']}</p></section>"""), X, f"parte{n}", in_spine=True)
        toc.append((1, href, f"{PARTI[p]} · {b['title']}", n))
        for c in parti[n]:
            k += 1
            href = "text/cap%02d.xhtml" % k
            body = (f'<section epub:type="chapter" id="cap{k}"><p class="num">Capitolo {k}</p><h2>{inline(c["title"])}</h2>\n'
                    f'{testo(corpo_html(dialoghi(c["body"])))}</section>')
            add(href, xhtml(c["title"], body), X, "cap%02d" % k, in_spine=True)
            toc.append((2, href, f"{k}. {c['title']}", n))

    add("images/finale.jpg", small_jpg(ROOT / "immagini" / "romanzo" / "finale.jpg", 1000, 78), "image/jpeg", "imgfin")
    add("text/finale.xhtml", xhtml("Fine", '<section class="finale"><img src="../images/finale.jpg" alt="Noemi e la sua famiglia al diploma"/></section>'),
        X, "finale", in_spine=True)
    grandi = "".join(f'<h4>{T(b["title"])}</h4>' + "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(q)) for t, q in b["grandi"]) for b in BOOKS)
    add("text/grandi.xhtml", xhtml("Per i grandi", '<section class="grandi" epub:type="appendix"><h2>Per i grandi</h2>'
        '<p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi, '
        'divisa secondo le cinque parti del romanzo.</p>' + grandi + "</section>"), X, "grandi", in_spine=True)
    toc.append((1, "text/grandi.xhtml", "Per i grandi", 0))

    # indice annidato: parti con i loro capitoli
    li, aperto = [], False
    for liv, href, t, n in toc:
        a = '<a href="%s">%s</a>' % (href.replace("text/", ""), T(t))
        if liv == 1:
            if aperto:
                li.append("</ol></li>")
            aperto = n != 0
            li.append('<li class="parte">' + a + ("<ol>" if aperto else "</li>"))
        else:
            li.append(f"<li>{a}</li>")
    add("text/nav.xhtml", xhtml("Indice", f"""<nav epub:type="toc" id="toc" class="indice"><h2>Indice</h2><ol>
{"".join(li)}
</ol></nav>
<nav epub:type="landmarks" hidden=""><ol>
<li><a epub:type="toc" href="nav.xhtml">Indice</a></li>
<li><a epub:type="bodymatter" href="prologo.xhtml">Inizio</a></li>
</ol></nav>"""), X, "nav", "nav")

    punti, ordine, aperto = [], 0, False
    for liv, href, t, n in toc:
        ordine += 1
        np = f'<navPoint id="np{ordine}" playOrder="{ordine}"><navLabel><text>{T(t)}</text></navLabel><content src="{href}"/>'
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
<dc:title id="t-sub">{SOTTOTITOLO}</dc:title>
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
    out = PDFDIR / f"{OUT} (eBook per amici e parenti).epub" if amici else KDP / f"{OUT} - Kindle.epub"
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
    main(amici=True)
