#!/usr/bin/env python3
"""Edizione romanzo: la storia integrale di Noemi solo testo, in bianco e nero, per una copertina flessibile economica.

Stesso testo e stessi raccordi dell'edizione integrale (make_integrale.py), con i dialoghi tra « ».
5 parti da 10 capitoli; ogni parte si apre con una foto in bianco e nero di Noemi (foto_bn.py).
Formato 5,5 x 8,5 pollici (13,97 x 21,59 cm), interni in bianco e nero su carta crema, senza abbondanza.

    python3 foto_bn.py && NODE_PATH=$(npm root -g) python3 make_romanzo.py
"""
import datetime
import html
import re

from pypdf import PageObject, PdfReader, PdfWriter, Transformation

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, OUT as PDFDIR, inline, render, two_up
from make_integrale import DEDICA, PARTI, testi

TITOLO = "Le storie di Noemi"
SOTTOTITOLO = "Dalla prima elementare al diploma"
OUT = "Le storie di Noemi - romanzo"
ANNO = datetime.date.today().year
TW, TH = 139.7, 215.9
BLEED = 3.175
SPESSORE = 0.0635  # carta crema, bianco e nero (0,0025" a pagina)
BARCODE_W, BARCODE_H, BARCODE_GAP = 50.8, 30.48, 6.35
MM = 72 / 25.4

RETRO = ("Noemi ha sei anni e tre quarti e nella sua testa c'è un luna park con tutte le giostre accese. A scuola dicono che "
         "«può, ma non si applica». Poi arrivano quattro lettere, ADHD, una dottoressa con le scarpe gialle, un razzo con i freni "
         "da monopattino da imparare a guidare, la lista delle cose belle che gli altri non vedono, una sorpresa chiamata "
         "plusdotazione e la scelta della scuola superiore. Fino a cinque anni di fatica, amiche fantastiche, prof che trasformano "
         "i muri in scale e una famiglia sempre dalla sua parte. Fino al diploma.")
RETRO2 = "Un romanzo sulla crescita, sulla fatica e sulla bellezza di un cervello che funziona in un altro modo."


def dialoghi(testo):
    """Trasforma i dialoghi con la lineetta (— Ciao, — ha detto. — Come stai?) in caporali («Ciao» ha detto. «Come stai?»)."""
    righe = []
    for riga in testo.split("\n"):
        if riga.startswith("— "):
            pezzi = riga[2:].split(" — ")
            out = []
            for i, p in enumerate(pezzi):
                p = p.strip()
                if i % 2 == 0:
                    if i + 1 < len(pezzi) and p.endswith(","):
                        p = p[:-1]
                    out.append("«%s»" % p)
                else:
                    out.append(p)
            riga = " ".join(out)
        else:
            riga = re.sub(r": — (.+)$", r": «\1»", riga)
        assert "—" not in riga, riga
        righe.append(riga)
    return "\n".join(righe)


def corpo_html(body):
    out, primo = [], True
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para:
            continue
        if para == "***":
            out.append('<div class="stacco">✦</div>')
            primo = True
            continue
        lines = para.split("\n")
        if all(l.startswith(">") for l in lines):
            out.append('<div class="nota">' + "".join("<p>%s</p>" % inline(l[1:].strip()) for l in lines) + "</div>")
            continue
        text = "<br>".join(inline(l) for l in lines)
        out.append('<p class="primo">%s</p>' % text if primo else "<p>%s</p>" % text)
        primo = False
    return "\n".join(out)


def font_faces():
    f = ROOT / "fonts"
    faces = [f"@font-face {{ font-family: 'Caladea'; src: url('file://{f}/caladea/Caladea-{n}.ttf'); font-weight: {w}; font-style: {s}; }}"
             for n, w, s in (("Regular", 400, "normal"), ("Italic", 400, "italic"), ("Bold", 700, "normal"), ("BoldItalic", 700, "italic"))]
    faces.append(f"@font-face {{ font-family: 'Patrick Hand'; src: url('file://{f}/PatrickHand.ttf'); }}")
    faces.append(f"@font-face {{ font-family: 'Simboli'; src: url('file://{f}/Simboli.ttf'); }}")
    return "\n".join(faces)


def interior_html(parti, nums=None, vuote=()):
    toc, corpo, k = "", "", 0
    for p, b in enumerate(BOOKS):
        n = b["n"]
        toc += ('<li class="parte"><span class="t">%s · %s</span><span class="d"></span><span class="p">%s</span></li>'
                % (PARTI[p], html.escape(b["title"]), nums["parti"][p] if nums else ""))
        img = ROOT / "immagini" / "romanzo" / f"parte{n}.jpg"
        if p in vuote:  # pagina bianca: l'apertura della parte cade sempre a destra
            corpo += '<div class="vuota"></div>'
        corpo += (f'<section class="apertura"><div class="lab">{PARTI[p]}</div><h1>{html.escape(b["title"])}</h1>'
                  f'<div class="foto"><img src="file://{img}"></div></section>')
        for c in parti[n]:
            k += 1
            toc += ('<li><span class="n">%d.</span><span class="t">%s</span><span class="d"></span><span class="p">%s</span></li>'
                    % (k, inline(c["title"]), nums["cap"][k - 1] if nums else ""))
            corpo += (f'<section class="cap"><div class="num">Capitolo {k}</div><h2>{inline(c["title"])}</h2>'
                      f'{corpo_html(dialoghi(c["body"]))}</section>')
    toc += '<li class="parte"><span class="t">Per i grandi</span><span class="d"></span><span class="p">%s</span></li>' % (nums["grandi"] if nums else "")
    grandi = ""
    for b in BOOKS:
        grandi += f'<h4>{html.escape(b["title"])}</h4>' + "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(p)) for t, p in b["grandi"])
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>
{font_faces()}
@page {{ size: {TW}mm {TH}mm; margin: 17mm 14mm 20mm 14mm; }}
@page :left {{ margin-left: 14mm; margin-right: 19mm; }}
@page :right {{ margin-left: 19mm; margin-right: 14mm; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-synthesis: none; font-family: 'Caladea', 'Simboli', serif; font-size: 11.2pt; line-height: 1.42; color: #000;
       hyphens: auto; -webkit-hyphens: auto; }}
p {{ margin: 0; text-align: justify; text-indent: 1.4em; orphans: 2; widows: 2; }}
p.primo {{ text-indent: 0; }}
em {{ font-style: italic; }}
.pagina {{ height: 178mm; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; page-break-after: always; }}
.pagina p {{ text-align: center; text-indent: 0; }}
.frontespizio h1 {{ font-weight: 700; font-size: 28pt; line-height: 1.1; margin: 0 0 4mm; letter-spacing: .01em; }}
.frontespizio .sub {{ font-style: italic; font-size: 13pt; }}
.frontespizio .aut {{ margin-top: 14mm; font-size: 13pt; letter-spacing: .12em; text-transform: uppercase; }}
.frontespizio .gen {{ margin-top: 30mm; font-size: 10pt; letter-spacing: .3em; text-transform: uppercase; }}
.copyright {{ justify-content: flex-end; font-size: 8.5pt; line-height: 1.5; }}
.copyright p {{ margin-bottom: 3mm; }}
.dedica {{ font-style: italic; font-size: 12.5pt; line-height: 1.6; }}
.indice {{ page-break-after: always; }}
.indice h2 {{ font-size: 18pt; font-weight: 700; margin: 0 0 6mm; text-align: center; letter-spacing: .08em; text-transform: uppercase; }}
.indice ol {{ list-style: none; padding: 0; margin: 0; }}
.indice li {{ display: flex; align-items: baseline; margin-bottom: 1.2mm; font-size: 10pt; }}
.indice li.parte {{ margin: 4mm 0 1.6mm; font-weight: 700; font-size: 10.5pt; }}
.indice .n {{ width: 7mm; flex: none; }}
.indice .d {{ flex: 1; border-bottom: 1px dotted #777; margin: 0 2mm; transform: translateY(-1mm); }}
.vuota {{ page-break-before: always; height: 1mm; }}
.apertura {{ page-break-before: always; page-break-after: always; text-align: center; padding-top: 14mm; }}
.apertura .lab {{ font-size: 11pt; letter-spacing: .35em; text-transform: uppercase; }}
.apertura h1 {{ font-weight: 700; font-size: 21pt; line-height: 1.15; margin: 4mm 0 12mm; }}
.apertura .foto {{ display: inline-block; background: #fff; padding: 3mm 3mm 11mm; border: .3mm solid #999; transform: rotate(-2deg); }}
.apertura .foto img {{ display: block; width: 88mm; height: 58.7mm; object-fit: cover; }}
.cap {{ page-break-before: always; }}
.num {{ padding-top: 22mm; font-size: 10pt; letter-spacing: .3em; text-transform: uppercase; text-align: center; }}
h2 {{ font-weight: 700; font-size: 17pt; line-height: 1.2; text-align: center; margin: 2.5mm 0 11mm; }}
.stacco {{ text-align: center; margin: .8em 0; font-size: 9pt; page-break-after: avoid; }}
.nota {{ font-family: 'Patrick Hand', 'Simboli'; font-size: 1.08em; line-height: 1.35; margin: .8em 0 .8em 1.4em; padding-left: 3mm;
         border-left: .5mm solid #000; page-break-inside: avoid; }}
.nota p {{ text-align: left; text-indent: 0; margin: 0 0 .1em; }}
.grandi {{ page-break-before: always; font-size: 10pt; line-height: 1.4; }}
.grandi h2 {{ margin: 0 0 3mm; }}
.grandi .intro {{ font-style: italic; text-indent: 0; margin-bottom: 3mm; }}
.grandi h4 {{ font-size: 12pt; font-weight: 700; margin: 6mm 0 1mm; letter-spacing: .04em; page-break-after: avoid; }}
.grandi h3 {{ font-size: 10.5pt; font-weight: 700; font-style: italic; margin: 3mm 0 .8mm; page-break-after: avoid; }}
.grandi p {{ text-indent: 0; }}
</style></head><body>
<div class="pagina frontespizio"><h1>{TITOLO}</h1><div class="sub">{SOTTOTITOLO}</div><div class="aut">{html.escape(AUTORE)}</div><div class="gen">Romanzo</div></div>
<div class="pagina copyright"><p>{TITOLO}<br>{SOTTOTITOLO}</p><p>Il romanzo raccoglie la storia dei libri {" · ".join("<i>%s</i>" % html.escape(b["title"]) for b in BOOKS)}.</p>
<p>© {ANNO} {html.escape(AUTORE)}<br>Tutti i diritti riservati.</p></div>
<div class="pagina dedica"><p>{DEDICA}</p></div>
<div class="indice"><h2>Indice</h2><ol>{toc}</ol></div>
{corpo}
<section class="grandi"><h2>Per i grandi</h2><p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi, divisa secondo le cinque parti del romanzo.</p>{grandi}</section>
</body></html>"""


def trova_pagine(pdf):
    testi_p = [re.sub(r"\s", "", p.extract_text() or "").upper() for p in PdfReader(str(pdf)).pages]
    cap = [next(i + 1 for i, t in enumerate(testi_p) if i > 4 and re.search(r"CAPITOLO%d(?!\d)" % k, t)) for k in range(1, 51)]
    parti = [next(i + 1 for i, t in enumerate(testi_p) if i > 4 and t.startswith(p.replace(" ", "").upper())) for p in PARTI]
    grandi = next(i + 1 for i, t in enumerate(testi_p) if i > 4 and "QUALCHEPAROLA" in t)
    return dict(cap=cap, parti=parti, grandi=grandi), len(testi_p)


def copertina_html(pagine):
    """Copertina flessibile KDP: retro + dorso + fronte con abbondanza di 3,175 mm."""
    dorso = round(pagine * SPESSORE, 2)
    W, H = 2 * (TW + BLEED) + dorso, TH + 2 * BLEED
    xf = BLEED + TW + dorso  # inizio del fronte
    foto = ""
    pos = [(14, 92, -6), (62, 86, 5), (36, 124, 3), (84, 120, -4), (52, 158, -2)]
    for k, (x, y, r) in enumerate(pos):
        img = ROOT / "immagini" / "romanzo" / f"parte{k + 1}.jpg"
        foto += (f'<div class="f" style="left:{xf + x - 8}mm; top:{BLEED + y - 18}mm; transform: rotate({r}deg)">'
                 f'<img src="file://{img}"></div>')
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>{font_faces()}
@font-face {{ font-family: 'Fredoka'; src: url('file://{ROOT}/fonts/static/Fredoka-700.ttf'); font-weight: 700; }}
@font-face {{ font-family: 'Fredoka'; src: url('file://{ROOT}/fonts/static/Fredoka-500.ttf'); font-weight: 500; }}
@page {{ size: {W}mm {H}mm; margin: 0; }} html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.c {{ position:relative; width:{W}mm; height:{H}mm; overflow:hidden; background: #2E2140; }}
.luce {{ position:absolute; inset:0; background: radial-gradient(ellipse at {(xf + TW / 2) / W * 100:.1f}% 62%, rgba(255,200,120,.35), transparent 60%),
         radial-gradient(ellipse at {(BLEED + TW / 2) / W * 100:.1f}% 30%, rgba(155,93,229,.35), transparent 60%); }}
.t {{ position:absolute; left:{xf}mm; width:{TW}mm; top:{BLEED + 20}mm; text-align:center; font-family:'Fredoka', 'Simboli'; font-weight:700;
      font-size:38pt; line-height:1.02; color:#FFE14D; }}
.st {{ position:absolute; left:{xf}mm; width:{TW}mm; top:{BLEED + 52}mm; text-align:center; font-family:'Caladea', serif; font-style:italic; font-size:13pt; color:#F3E9FF; }}
.f {{ position:absolute; width:56mm; background:#fff; padding:2mm 2mm 7mm; box-shadow: 0 1.5mm 4mm rgba(0,0,0,.5); }}
.f img {{ display:block; width:100%; height:37.3mm; object-fit:cover; }}
.autf {{ position:absolute; left:{xf}mm; width:{TW}mm; bottom:{BLEED + 12}mm; text-align:center; font-family:'Caladea', serif; font-size:13pt;
        letter-spacing:.22em; text-transform:uppercase; color:#fff; }}
.rom {{ position:absolute; left:{xf}mm; width:{TW}mm; bottom:{BLEED + 22}mm; text-align:center; font-family:'Caladea', serif; font-size:9pt;
       letter-spacing:.4em; text-transform:uppercase; color:#FFE14D; }}
.dorso {{ position:absolute; left:{BLEED + TW}mm; top:0; width:{dorso}mm; height:{H}mm; background:#241933; }}
.dorso .v {{ position:absolute; left:50%; top:50%; width:{TH - 30}mm; transform: translate(-50%,-50%) rotate(90deg); display:flex; justify-content:space-between;
            align-items:center; white-space:nowrap; color:#fff; }}
.dorso .v b {{ font-family:'Fredoka', 'Simboli'; font-weight:700; font-size:{min(13, dorso * 1.5):.1f}pt; color:#FFE14D; }}
.dorso .v i {{ font-family:'Caladea', serif; font-style:normal; font-size:{min(9, dorso * 1.05):.1f}pt; letter-spacing:.12em; text-transform:uppercase; }}
.card {{ position:absolute; left:{BLEED + 14}mm; width:{TW - 28}mm; top:{BLEED + 22}mm; color:#F3E9FF; font-family:'Caladea', serif; font-size:10.8pt; line-height:1.5; }}
.card h3 {{ font-family:'Fredoka', 'Simboli'; font-weight:700; font-size:16pt; color:#FFE14D; margin:0 0 4mm; }}
.card p {{ margin:0 0 3mm; text-align:justify; }}
.card .forte {{ font-style:italic; color:#FFE14D; }}
.autore {{ position:absolute; left:{BLEED + 10}mm; bottom:{BLEED + BARCODE_GAP + 2}mm; font-family:'Caladea', serif; font-size:10pt; letter-spacing:.15em;
          text-transform:uppercase; color:#fff; }}
.barcode {{ position:absolute; left:{BLEED + TW - BARCODE_GAP - BARCODE_W}mm; bottom:{BLEED + BARCODE_GAP}mm; width:{BARCODE_W}mm; height:{BARCODE_H}mm; background:#fff; }}
</style></head><body><div class="c"><div class="luce"></div>
<div class="card"><h3>{TITOLO}</h3><p>{html.escape(RETRO)}</p><p class="forte">{html.escape(RETRO2)}</p></div>
<div class="autore">{html.escape(AUTORE)}</div><div class="barcode"></div>
<div class="dorso"><div class="v"><b>{TITOLO}</b><i>{html.escape(AUTORE)}</i></div></div>
<div class="t">Le storie<br>di Noemi</div><div class="st">{SOTTOTITOLO}</div>{foto}
<div class="rom">Romanzo</div><div class="autf">{html.escape(AUTORE)}</div>
</div></body></html>""", dorso, W, H


def main():
    parti = testi()
    h, pdf = BUILD / "romanzo_int.html", BUILD / "romanzo_int.pdf"
    # Chromium non rispetta break-before: right, quindi si aggiungono pagine bianche finché ogni parte inizia a destra
    nums, vuote = None, set()
    for _ in range(14):
        h.write_text(interior_html(parti, nums, vuote), encoding="utf-8")
        render([dict(html=str(h), pdf=str(pdf), footer=True)])
        nuovi, n = trova_pagine(pdf)
        pari = [i for i, pg in enumerate(nuovi["parti"]) if pg % 2 == 0]
        if nuovi == nums and not pari:
            break
        if pari:  # si sistema una parte alla volta, dalla prima: una pagina bianca sposta tutte le successive
            vuote ^= {pari[0]}
        nums = nuovi
    else:
        raise SystemExit("impaginazione instabile")
    KDP.mkdir(exist_ok=True)
    w = PdfWriter()
    for pg in PdfReader(str(pdf)).pages:
        w.add_page(pg)
    if n % 2:
        w.add_blank_page()
    w.add_metadata({"/Title": f"{TITOLO} - {SOTTOTITOLO}", "/Author": AUTORE})
    w.compress_identical_objects()
    interni = KDP / f"{OUT} - interni KDP.pdf"
    with open(interni, "wb") as f:
        w.write(f)
    pagine = n + n % 2
    cop, dorso, W, H = copertina_html(pagine)
    ch, cp = BUILD / "romanzo_cop.html", BUILD / "romanzo_cop.pdf"
    ch.write_text(cop, encoding="utf-8")
    render([dict(html=str(ch), pdf=str(cp))])
    w = PdfWriter()
    w.add_page(PdfReader(str(cp)).pages[0])
    w.add_metadata({"/Title": TITOLO, "/Author": AUTORE})
    with open(KDP / f"{OUT} - copertina KDP.pdf", "wb") as f:
        w.write(f)
    # PDF da leggere: fronte e retro ritagliati dalla copertina, con in mezzo gli interni
    cov = PdfReader(str(cp)).pages[0]
    fr, rt = PageObject.create_blank_page(width=TW * MM, height=TH * MM), PageObject.create_blank_page(width=TW * MM, height=TH * MM)
    fr.merge_transformed_page(cov, Transformation().translate(-(BLEED + TW + dorso) * MM, -BLEED * MM))
    rt.merge_transformed_page(cov, Transformation().translate(-BLEED * MM, -BLEED * MM))
    w = PdfWriter()
    w.add_page(fr)
    for pg in PdfReader(str(interni)).pages:
        w.add_page(pg)
    w.add_page(rt)
    w.add_metadata({"/Title": f"{TITOLO} - {SOTTOTITOLO}", "/Author": AUTORE})
    w.compress_identical_objects()
    libro = PDFDIR / f"{OUT} (libro).pdf"
    with open(libro, "wb") as f:
        w.write(f)
    two_up(libro, PDFDIR / f"{OUT} (stampa A4, 2 pagine per foglio).pdf")
    print(f"{TITOLO} (romanzo): {pagine} pagine {TW}x{TH} mm, parti a pag. {nums['parti']}, per i grandi a pag. {nums['grandi']}")
    print(f"  copertina: dorso {dorso} mm, file {W:.2f} x {H:.2f} mm")


if __name__ == "__main__":
    main()
