#!/usr/bin/env python3
"""Edizione romanzo: la storia integrale di Noemi solo testo, in bianco e nero, per una copertina flessibile economica.

Stesso testo e stessi raccordi dell'edizione integrale (make_integrale.py), con i dialoghi tra « ».
5 parti da 10 capitoli; ogni parte si apre con un disegno in bianco e nero di Noemi (immagini/romanzo/parteN.jpg),
e dopo l'ultimo capitolo c'è il disegno del diploma (finale.jpg).
Formato 5,5 x 8,5 pollici (13,97 x 21,59 cm), interni in bianco e nero su carta crema, senza abbondanza.

    NODE_PATH=$(npm root -g) python3 make_romanzo.py
"""
import datetime
import html
import math
import re

from pypdf import PageObject, PdfReader, PdfWriter, Transformation

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, OUT as PDFDIR, inline, render, two_up
from make_integrale import DEDICA, PARTI, testi

TITOLO = "Il luna park nella mia testa"
SOTTOTITOLO = "La storia di Noemi, dalla prima elementare al diploma"
OUT = "Il luna park nella mia testa - romanzo"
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
.frontespizio h1 {{ font-weight: 700; font-size: 25pt; line-height: 1.1; margin: 0 0 4mm; letter-spacing: .01em; }}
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
.finale {{ page-break-before: always; height: 178mm; display: flex; align-items: center; justify-content: center; }}
.finale .foto {{ background: #fff; padding: 3mm 3mm 11mm; border: .3mm solid #999; transform: rotate(1.5deg); }}
.finale .foto img {{ display: block; width: 96mm; height: 64mm; object-fit: cover; }}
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
<div class="pagina frontespizio"><h1>{TITOLO.replace("luna park ", "luna park<br>")}</h1><div class="sub">{SOTTOTITOLO}</div><div class="aut">{html.escape(AUTORE)}</div><div class="gen">Romanzo</div></div>
<div class="pagina copyright"><p>{TITOLO}<br>{SOTTOTITOLO}<br>Le storie di Noemi</p><p>Il romanzo raccoglie la storia dei libri {" · ".join("<i>%s</i>" % html.escape(b["title"]) for b in BOOKS)}.</p>
<p>© {ANNO} {html.escape(AUTORE)}<br>Tutti i diritti riservati.</p></div>
<div class="pagina dedica"><p>{DEDICA}</p></div>
<div class="indice"><h2>Indice</h2><ol>{toc}</ol></div>
{corpo}
<section class="finale"><div class="foto"><img src="file://{ROOT / 'immagini' / 'romanzo' / 'finale.jpg'}"></div></section>
<section class="grandi"><h2>Per i grandi</h2><p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi, divisa secondo le cinque parti del romanzo.</p>{grandi}</section>
</body></html>"""


def trova_pagine(pdf):
    testi_p = [re.sub(r"\s", "", p.extract_text() or "").upper() for p in PdfReader(str(pdf)).pages]
    cap = [next(i + 1 for i, t in enumerate(testi_p) if i > 4 and re.search(r"CAPITOLO%d(?!\d)" % k, t)) for k in range(1, 51)]
    parti = [next(i + 1 for i, t in enumerate(testi_p) if i > 4 and t.startswith(p.replace(" ", "").upper())) for p in PARTI]
    grandi = next(i + 1 for i, t in enumerate(testi_p) if i > 4 and "QUALCHEPAROLA" in t)
    return dict(cap=cap, parti=parti, grandi=grandi), len(testi_p)


# Oggetti della storia, disegnati in SVG attorno a (0,0) in circa 10 x 10 mm, da appendere alla ruota panoramica
Y, P, T, L, O, W, R, C, B = "#FFE14D", "#FF8FB1", "#5EEAD4", "#C4B5FD", "#FFB86B", "#FFF3C4", "#FF6B6B", "#9A6A4A", "#2A1B5C"
ORO, ORO_CHIARO = "#E6C989", "#F7E7BC"


def sagoma(nome, sk):
    """Disegni color oro della copertina, circa 10 x 10 mm attorno a (0,0); sk è il colore del cielo dietro."""
    if nome == "farfalla":
        su = "M0 -0.6 C-0.8 -3.2 -3 -5.4 -5.3 -5 C-6.6 -4.7 -6.4 -2.6 -5.6 -1.4 C-4.6 0 -2.2 0.4 0 0.2Z"
        giu = "M0 0.4 C-1.8 0.4 -4.4 1.2 -4.6 3 C-4.8 4.6 -3.2 5.4 -2 4.4 C-1 3.6 -0.3 2.2 0 0.9Z"
        su_in = "M-0.9 -0.8 C-1.6 -2.8 -3.2 -4.3 -4.6 -4.1 C-5.4 -3.9 -5.2 -2.6 -4.6 -1.8 C-3.9 -0.8 -2.4 -0.5 -0.9 -0.6Z"
        giu_in = "M-0.9 1.2 C-2.2 1.3 -3.7 2 -3.8 3 C-3.9 3.9 -3 4.3 -2.3 3.7 C-1.6 3.1 -1.1 2.2 -0.9 1.2Z"
        meta = (f'<path d="{su}" fill="{ORO}"/><path d="{giu}" fill="{ORO}"/>'
                f'<path d="{su_in}" fill="{sk}"/><path d="{giu_in}" fill="{sk}"/>'
                f'<path d="M-1.3 -1.1 C-2.4 -2.4 -3.4 -3.3 -4.4 -3.6 M-1.3 1.6 C-2 2.3 -2.6 2.9 -3.1 3.5" stroke="{ORO}" stroke-width="0.28" fill="none"/>'
                f'<circle cx="-5.3" cy="-3.6" r="0.35" fill="{sk}"/><circle cx="-4.6" cy="-4.6" r="0.25" fill="{sk}"/>')
        return (f'{meta}<g transform="scale(-1 1)">{meta}</g>'
                f'<ellipse cy="0.4" rx="0.62" ry="3.2" fill="{ORO_CHIARO}"/><circle cy="-2.9" r="0.75" fill="{ORO_CHIARO}"/>'
                f'<path d="M-0.3 -3.4 C-0.9 -4.8 -1.8 -5.7 -2.6 -5.6 M0.3 -3.4 C0.9 -4.8 1.8 -5.7 2.6 -5.6" stroke="{ORO_CHIARO}" stroke-width="0.3" fill="none" stroke-linecap="round"/>'
                f'<circle cx="-2.6" cy="-5.6" r="0.35" fill="{ORO_CHIARO}"/><circle cx="2.6" cy="-5.6" r="0.35" fill="{ORO_CHIARO}"/>')
    if nome == "razzo":
        return (f'<path d="M-1.1 3.6 C-1.4 5 -0.6 6.2 0 7 C0.6 6.2 1.4 5 1.1 3.6Z" fill="{ORO_CHIARO}"/>'
                f'<path d="M-0.5 3.6 C-0.6 4.5 -0.3 5.2 0 5.7 C0.3 5.2 0.6 4.5 0.5 3.6Z" fill="{sk}"/>'
                f'<path d="M-2 0.2 C-3.4 1 -4 2.6 -3.9 4.4 L-1.9 3.2Z M2 0.2 C3.4 1 4 2.6 3.9 4.4 L1.9 3.2Z" fill="{ORO}"/>'
                f'<path d="M0 -6 C2.6 -4 2.9 -0.4 2.2 3.4 L-2.2 3.4 C-2.9 -0.4 -2.6 -4 0 -6Z" fill="{ORO}"/>'
                f'<path d="M-1.55 -3.4 C-0.6 -3.85 0.6 -3.85 1.55 -3.4" stroke="{sk}" stroke-width="0.35" fill="none"/>'
                f'<rect x="-2.2" y="2.4" width="4.4" height="0.45" fill="{sk}"/>'
                f'<circle cy="-1.1" r="1.25" fill="{sk}"/><circle cy="-1.1" r="0.8" fill="{ORO_CHIARO}"/>'
                f'<path d="M-0.25 2.9 L-0.25 3.4 M0.25 2.9 L0.25 3.4" stroke="{sk}" stroke-width="0.2"/>')
    if nome == "ingranaggio":
        denti = 10
        punti = [(rr, k * 360 / denti + d) for k in range(denti) for rr, d in ((4.0, -10), (5.2, -6.5), (5.2, 6.5), (4.0, 10))]
        d = " ".join(("M" if i == 0 else "L") + "%.2f %.2f" % (rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)))
                     for i, (rr, a) in enumerate(punti))
        fori = "".join(f'<circle cx="{2.55 * math.cos(math.radians(a)):.2f}" cy="{2.55 * math.sin(math.radians(a)):.2f}" r="0.72" fill="{sk}"/>'
                       for a in range(0, 360, 60))
        return (f'<path d="{d} Z" fill="{ORO}"/><circle r="3.7" fill="none" stroke="{sk}" stroke-width="0.3"/>{fori}'
                f'<circle r="1.25" fill="{sk}"/><circle r="0.55" fill="{ORO_CHIARO}"/>')
    if len(nome) == 1:  # una cabina della ruota con una lettera di A D H D; (0, 0) è il perno sul bordo
        return (f'<line x1="0" y1="0" x2="0" y2="2.2" stroke="{ORO}" stroke-width="0.5"/>'
                f'<circle r="0.7" fill="{ORO}"/>'
                f'<path d="M-4.6 3.9 Q0 0.9 4.6 3.9 Z" fill="{ORO}"/>'
                f'<rect x="-4" y="3.6" width="8" height="8.6" rx="0.8" fill="{ORO}"/>'
                f'<path d="M-4 9.6 H4 V10.6 Q4 12.6 2 12.6 H-2 Q-4 12.6 -4 10.6 Z" fill="{ORO}"/>'
                f'<rect x="-3.1" y="4.5" width="6.2" height="5.8" rx="0.5" fill="{sk}"/>'
                f'<text x="0" y="9.4" text-anchor="middle" font-family="Caladea" font-weight="700" font-size="6" fill="{ORO_CHIARO}">{nome}</text>'
                f'<line x1="-4" y1="11" x2="4" y2="11" stroke="{sk}" stroke-width="0.3"/>')
    raise KeyError(nome)


# (angolo in gradi, 0 = a destra, -90 = in alto; lettera): le lettere di ADHD sull'arco in alto della ruota
CABINE = [(-157.5, "A"), (-112.5, "D"), (-67.5, "H"), (-22.5, "D")]
CIELO = [(0, (0x0B, 0x0D, 0x24)), (.45, (0x15, 0x18, 0x3A)), (.78, (0x2A, 0x1E, 0x46)), (1, (0x4A, 0x2C, 0x4F))]


def colore_cielo(t):
    """Colore dello sfondo della copertina a una certa altezza (0 = in alto, 1 = in basso)."""
    for (t0, c0), (t1, c1) in zip(CIELO, CIELO[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return "#%02X%02X%02X" % tuple(round(a + (b - a) * f) for a, b in zip(c0, c1))
    return "#4A2C4F"


def ruota(cx, cy, r, colore="#E6C989", oggetti=False, H=1.0, raggi=16):
    """Ruota panoramica stilizzata in SVG (coordinate in mm), con luci sul bordo e le cabine."""
    import math
    parti = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{colore}" stroke-width="0.9" opacity=".75"/>',
             f'<circle cx="{cx}" cy="{cy}" r="{r * .86}" fill="none" stroke="{colore}" stroke-width="0.4" opacity=".5"/>',
             f'<circle cx="{cx}" cy="{cy}" r="{r * .12}" fill="none" stroke="{colore}" stroke-width="0.8" opacity=".8"/>',
             f'<path d="M{cx} {cy} L{cx - r * .5} {cy + r * 1.28} M{cx} {cy} L{cx + r * .5} {cy + r * 1.28}" stroke="{colore}" stroke-width="1.2" opacity=".7"/>']
    for k in range(raggi):
        a = 2 * math.pi * k / raggi - math.pi / 2
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        parti.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.2f}" y2="{y:.2f}" stroke="{colore}" stroke-width="0.3" opacity=".45"/>')
        if oggetti:  # sul fronte le cabine sono disegnate dopo, a parte
            continue
        parti.append(f'<rect x="{x - 2.2:.2f}" y="{y + 0.6:.2f}" width="4.4" height="3.6" rx="1" fill="none" stroke="{colore}" stroke-width="0.45" opacity=".7"/>')
    for k in range(48):
        a = 2 * math.pi * k / 48
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        parti.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.38" fill="#FFF3C4" opacity=".8"/>')
    if oggetti:  # l'ingranaggio fa da mozzo della ruota
        parti.append(f'<g transform="translate({cx} {cy}) scale(2.3)">{sagoma("ingranaggio", colore_cielo(cy / H))}</g>')
        for ang, nome in CABINE:
            x, y = cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))
            parti.append(f'<g transform="translate({x:.2f} {y:.2f}) scale(1.25)">{sagoma(nome, colore_cielo((y + 9) / H))}</g>')
    return "".join(parti)


def giostre(x0, yb, colore="#E6C989"):
    """Le altre giostre del luna park, per il retro: montagne russe, tendone e giostra dei cavalli, con un filo di lucine.
    x0 è il bordo sinistro del retro, yb la linea del terreno (mm)."""
    def bez(p0, p1, p2, p3, t):
        return tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))

    X = lambda v: x0 + v
    s = f'stroke="{colore}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    out = []
    # montagne russe
    tratti = [((12, -8), (18, -8), (20, -34), (26, -34)), ((26, -34), (32, -34), (33, -14), (38, -14)),
              ((38, -14), (43, -14), (44, -24), (49, -24)), ((49, -24), (54, -24), (55, -10), (59, -10))]
    d = "M%.2f %.2f " % (X(12), yb - 8) + " ".join("C%.2f %.2f %.2f %.2f %.2f %.2f" % (X(b[0]), yb + b[1], X(c[0]), yb + c[1], X(e[0]), yb + e[1])
                                                     for _, b, c, e in tratti)
    out.append(f'<path d="{d}" {s} stroke-width="0.9"/>')
    out.append(f'<path d="{d}" {s} stroke-width="0.35" transform="translate(0 1.4)" opacity=".7"/>')
    for p0, p1, p2, p3 in tratti:
        for t in (.25, .75):
            x, y = bez(p0, p1, p2, p3, t)
            out.append(f'<line x1="{X(x):.2f}" y1="{yb + y + 1.4:.2f}" x2="{X(x):.2f}" y2="{yb}" {s} stroke-width="0.35" opacity=".75"/>')
    out.append(f'<rect x="{X(23.6)}" y="{yb - 37.4}" width="4.8" height="2.4" rx="0.8" fill="{colore}"/>')
    # tendone del circo
    out.append(f'<path d="M{X(62)} {yb} L{X(65)} {yb - 16} Q{X(77)} {yb - 31} {X(89)} {yb - 16} L{X(92)} {yb}" {s} stroke-width="0.8"/>')
    for bx in (66.5, 71.5, 82.5, 87.5):
        out.append(f'<path d="M{X(77)} {yb - 23.5} L{X(bx)} {yb}" {s} stroke-width="0.35" opacity=".75"/>')
    out.append(f'<path d="M{X(74)} {yb} L{X(74)} {yb - 6} Q{X(77)} {yb - 9} {X(80)} {yb - 6} L{X(80)} {yb}" {s} stroke-width="0.6"/>')
    out.append(f'<path d="M{X(77)} {yb - 23.5} L{X(77)} {yb - 30}" {s} stroke-width="0.5"/><path d="M{X(77)} {yb - 30} L{X(81)} {yb - 28.8} L{X(77)} {yb - 27.6}Z" fill="{colore}"/>')
    # giostra dei cavalli
    out.append(f'<path d="M{X(97)} {yb - 25} L{X(113)} {yb - 35} L{X(129)} {yb - 25}Z" {s} stroke-width="0.8"/>')
    out.append(f'<path d="M{X(97)} {yb - 25} ' + " ".join(f"q2 2.4 4 0" for _ in range(8)) + f'" {s} stroke-width="0.5"/>')
    out.append(f'<circle cx="{X(113)}" cy="{yb - 36.4}" r="0.9" fill="{colore}"/>')
    out.append(f'<rect x="{X(98.5)}" y="{yb - 4}" width="29" height="4" rx="0.8" {s} stroke-width="0.6"/>')
    for k, px in enumerate((101.5, 107, 113, 119, 124.5)):
        out.append(f'<line x1="{X(px)}" y1="{yb - 22.6}" x2="{X(px)}" y2="{yb - 4}" {s} stroke-width="0.4"/>')
        if k % 2 == 0:
            hy = yb - (13 if k == 2 else 10)
            out.append(f'<path d="M{X(px - 2.6):.2f} {hy:.2f} C{X(px - 2.6):.2f} {hy - 1.8:.2f} {X(px + 1):.2f} {hy - 1.8:.2f} {X(px + 1.6):.2f} {hy - 1.6:.2f} '
                       f'L{X(px + 2.3):.2f} {hy - 3.2:.2f} L{X(px + 3.1):.2f} {hy - 2.4:.2f} L{X(px + 2.5):.2f} {hy - 1:.2f} C{X(px + 2.6):.2f} {hy:.2f} {X(px + 1.4):.2f} {hy + .4:.2f} {X(px - 1):.2f} {hy + .4:.2f} Z" fill="{colore}"/>'
                       f'<path d="M{X(px - 2):.2f} {hy + .3:.2f} L{X(px - 2.6):.2f} {hy + 2.2:.2f} M{X(px + 1):.2f} {hy + .3:.2f} L{X(px + 1.6):.2f} {hy + 2.2:.2f}" {s} stroke-width="0.35"/>')
    # terreno e filo di lucine tra le cime
    out.append(f'<line x1="{X(8)}" y1="{yb}" x2="{X(132)}" y2="{yb}" {s} stroke-width="0.35" opacity=".6"/>')
    cime = [(26, -37.4), (77, -30), (113, -36.4)]
    for (ax, ay), (bx, by) in zip(cime, cime[1:]):
        mx, my = (ax + bx) / 2, max(ay, by) + 9
        out.append(f'<path d="M{X(ax)} {yb + ay} Q{X(mx)} {yb + my} {X(bx)} {yb + by}" {s} stroke-width="0.25" opacity=".6"/>')
        for t in [i / 9 for i in range(1, 9)]:
            x = (1 - t) ** 2 * ax + 2 * (1 - t) * t * mx + t ** 2 * bx
            y = (1 - t) ** 2 * ay + 2 * (1 - t) * t * my + t ** 2 * by
            out.append(f'<circle cx="{X(x):.2f}" cy="{yb + y:.2f}" r="0.45" fill="#FFF3C4" opacity=".9"/>')
    return "".join(out)


def cielo_fronte(xf, H):
    """Il razzo che attraversa il cielo e la farfalla che vola lasciando una scia di polvere di stelle."""
    out = []
    # razzo in alto a destra, diretto verso l'alto a destra, con la scia dietro
    rx, ry = xf + 117, BLEED + 75
    for k in range(1, 8):
        d = 6 + k * 2.3
        x, y = rx - d * math.sin(math.radians(40)), ry + d * math.cos(math.radians(40))
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{0.75 - k * 0.07:.2f}" fill="#FFF3C4" opacity="{0.9 - k * 0.1:.2f}"/>')
    out.append(f'<g transform="translate({rx} {ry}) rotate(40) scale(1.6)">{sagoma("razzo", colore_cielo(ry / H))}</g>')
    # farfalla in alto a sinistra con la scia di polvere di stelle che sale dal basso
    fx, fy = xf + 22, BLEED + 78
    stella = "M0 -1 L0.22 -0.22 L1 0 L0.22 0.22 L0 1 L-0.22 0.22 L-1 0 L-0.22 -0.22Z"
    p0, p1, p2 = (xf + 9, BLEED + 128), (xf + 4, BLEED + 98), (fx - 3, fy + 7)
    for k in range(22):
        t = k / 21
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        x += math.sin(k * 2.1) * 1.2
        if k % 3 == 0:
            out.append(f'<path d="{stella}" transform="translate({x:.2f} {y:.2f}) scale({0.6 + t * 0.9:.2f})" fill="#FFF3C4" opacity="{0.35 + t * 0.6:.2f}"/>')
        else:
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{0.2 + t * 0.3:.2f}" fill="{ORO_CHIARO}" opacity="{0.3 + t * 0.6:.2f}"/>')
    out.append(f'<g transform="translate({fx} {fy}) rotate(-18) scale(1.55)">{sagoma("farfalla", colore_cielo(fy / H))}</g>')
    return "".join(out)


def copertina_html(pagine):
    """Copertina flessibile KDP: retro + dorso + fronte con abbondanza di 3,175 mm."""
    dorso = round(pagine * SPESSORE, 2)
    W, H = 2 * (TW + BLEED) + dorso, TH + 2 * BLEED
    xf = BLEED + TW + dorso  # inizio del fronte
    stelle = "".join(f'<circle cx="{(k * 37.3) % W:.1f}" cy="{(k * 23.7) % (H * .55):.1f}" r="{.25 + (k % 4) * .12:.2f}" fill="#fff" opacity="{.35 + (k % 5) * .1:.2f}"/>'
                     for k in range(160)
                     if not (BLEED + 10 < (k * 37.3) % W < BLEED + TW - 10 and BLEED + 14 < (k * 23.7) % (H * .55) < BLEED + 100))  # niente stelle dietro al testo
    svg = (f'<svg class="cielo" viewBox="0 0 {W:.3f} {H:.3f}" width="{W}mm" height="{H}mm" xmlns="http://www.w3.org/2000/svg">{stelle}'
           f'{ruota(xf + TW / 2, BLEED + 118, 45, oggetti=True, H=H)}{cielo_fronte(xf, H)}{giostre(BLEED, H - BLEED - 46)}</svg>')
    img1 = ROOT / "immagini" / "romanzo" / "parte1.jpg"
    img2 = ROOT / "immagini" / "romanzo" / "finale.jpg"
    titolo = TITOLO.replace("luna park ", "luna park<br>")
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>{font_faces()}
@font-face {{ font-family: 'Fredoka'; src: url('file://{ROOT}/fonts/static/Fredoka-700.ttf'); font-weight: 700; }}
@page {{ size: {W}mm {H}mm; margin: 0; }} html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.c {{ position:relative; width:{W}mm; height:{H}mm; overflow:hidden;
      background: linear-gradient(180deg, {', '.join('%s %d%%' % ('#%02X%02X%02X' % c, t * 100) for t, c in CIELO)}); }}
.cielo {{ position:absolute; left:0; top:0; }}
.t {{ position:absolute; left:{xf}mm; width:{TW}mm; top:{BLEED + 16}mm; text-align:center; font-family:'Caladea', serif; font-weight:700;
      font-size:29pt; line-height:1.08; letter-spacing:.01em; color:#F4E7C8; }}
.st {{ position:absolute; left:{xf + 14}mm; width:{TW - 28}mm; top:{BLEED + 46}mm; text-align:center; font-family:'Caladea', serif; font-style:italic;
       font-size:11.5pt; line-height:1.35; color:#F3E9FF; }}
.f {{ position:absolute; background:#fff; padding:2.2mm 2.2mm 8mm; box-shadow: 0 2mm 5mm rgba(0,0,0,.55); }}
.f img {{ display:block; object-fit:cover; }}
.f1 {{ left:{xf + 9}mm; top:{BLEED + 78}mm; transform: rotate(-6deg); }}
.f1 img {{ width:72mm; height:48mm; }}
.f2 {{ left:{xf + 50}mm; top:{BLEED + 124}mm; transform: rotate(5deg); }}
.f2 img {{ width:78mm; height:52mm; }}
.rom {{ position:absolute; left:{xf}mm; width:{TW}mm; bottom:{BLEED + 21}mm; text-align:center; font-family:'Caladea', serif; font-size:9pt;
       letter-spacing:.45em; text-transform:uppercase; color:#E6C989; }}
.autf {{ position:absolute; left:{xf}mm; width:{TW}mm; bottom:{BLEED + 11}mm; text-align:center; font-family:'Caladea', serif; font-size:13pt;
        letter-spacing:.24em; text-transform:uppercase; color:#fff; }}
.dorso {{ position:absolute; left:{BLEED + TW}mm; top:0; width:{dorso}mm; height:{H}mm; background:rgba(5,6,18,.45); }}
.dorso .v {{ position:absolute; left:50%; top:50%; width:{TH - 30}mm; transform: translate(-50%,-50%) rotate(90deg); display:flex; justify-content:space-between;
            align-items:center; white-space:nowrap; color:#fff; }}
.dorso .v b {{ font-family:'Caladea', serif; font-weight:700; font-size:{min(12.5, dorso * 1.45):.1f}pt; color:#F4E7C8; letter-spacing:.03em; }}
.dorso .v i {{ font-family:'Caladea', serif; font-style:normal; font-size:{min(9, dorso * 1.05):.1f}pt; letter-spacing:.12em; text-transform:uppercase; }}
.card {{ position:absolute; left:{BLEED + 14}mm; width:{TW - 28}mm; top:{BLEED + 20}mm; color:#F3E9FF; font-family:'Caladea', serif; font-size:10.8pt; line-height:1.5; }}
.card .cit {{ font-style:italic; font-size:14pt; line-height:1.35; color:#E6C989; margin:0 0 5mm; text-align:left; }}
.card p {{ margin:0 0 3mm; text-align:justify; }}
.card .forte {{ font-style:italic; color:#E6C989; }}
.autore {{ position:absolute; left:{BLEED + 10}mm; bottom:{BLEED + BARCODE_GAP + 2}mm; font-family:'Caladea', serif; font-size:10pt; letter-spacing:.15em;
          text-transform:uppercase; color:#fff; }}
.barcode {{ position:absolute; left:{BLEED + TW - BARCODE_GAP - BARCODE_W}mm; bottom:{BLEED + BARCODE_GAP}mm; width:{BARCODE_W}mm; height:{BARCODE_H}mm; background:#fff; }}
</style></head><body><div class="c">{svg}
<div class="card"><p class="cit">«Mi chiamo Noemi, ho sei anni e tre quarti, e la mia testa è un luna park.»</p><p>{html.escape(RETRO)}</p><p class="forte">{html.escape(RETRO2)}</p></div>
<div class="autore">{html.escape(AUTORE)}</div><div class="barcode"></div>
<div class="dorso"><div class="v"><b>{TITOLO}</b><i>{html.escape(AUTORE)}</i></div></div>
<div class="t">{titolo}</div><div class="st">{SOTTOTITOLO}</div>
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
