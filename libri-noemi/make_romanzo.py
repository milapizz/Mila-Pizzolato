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
import re
import subprocess

from pypdf import PageObject, PdfReader, PdfWriter, Transformation

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, OUT as PDFDIR, inline, render, two_up
from make_integrale import PARTI, testi

TITOLO = "Il luna park nella mia testa"
SOTTOTITOLO = "La storia di Noemi, dalla prima elementare al diploma"
OUT = "Il luna park nella mia testa - romanzo"
# la dedica del romanzo è per Noemi, la figlia dell'autrice
DEDICA = ("A Noemi, la mia.<br><br>"
          "Per tutte le volte che il mondo vedeva solo quattro lettere<br>e io vedevo te.<br><br>"
          "Il tuo luna park è la cosa più bella che conosco.<br><br>Mamma")
ANNO = datetime.date.today().year
TW, TH = 139.7, 215.9
BLEED = 3.175
SPESSORE = 0.0635  # carta crema, bianco e nero (0,0025" a pagina)
BARCODE_W, BARCODE_H, BARCODE_GAP = 50.8, 30.48, 6.35
MM = 72 / 25.4

# pagina d'apertura del romanzo: parla la Noemi diciottenne, prima di lasciare la parola alla bambina della parte prima
PROLOGO_TITOLO = "Prima di cominciare"
PROLOGO = """Adesso è settembre, e sto riempiendo gli scatoloni per l'università.

In fondo all'armadio, sotto le scarpe da ginnastica che non mi entrano più, c'era il mio quaderno segreto. Quello con il lucchetto finto. Non lo aprivo da anni.

L'ho aperto seduta per terra, in mezzo agli scatoloni. A una pagina, scritte grandi, con la calligrafia storta di quando avevo sei anni e tre quarti, ci sono quattro lettere: ADHD.

Ho riso. Poi l'ho letto tutto, dall'inizio.

Quella bambina non sapeva ancora niente. Non sapeva che il suo cervello non era rotto. Non sapeva che sarebbero arrivate una dottoressa con le scarpe gialle, un'officina che profuma di nonno, due amiche per la vita e un diploma. Non sapeva che avrebbe pianto sopra le equazioni, e che ce l'avrebbe fatta lo stesso.

Io sì.

Allora ho deciso di raccontarvi tutto, dall'inizio. E di lasciarla parlare con la sua voce: quella di una bambina con le codine e un luna park in testa, che salta da un pensiero all'altro e non sta mai ferma. Pagina dopo pagina crescerà. E crescerà anche la sua voce.

Abbiate pazienza con lei, all'inizio. Io ne ho avuta tanta.

Pronti? Le giostre sono accese."""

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


# versione da leggere sul cellulare: pagina stretta e lunga come uno schermo (7,2 x 14,8 cm), carattere che resta leggibile
TEL_W, TEL_H = 72, 148
TEL_CSS = f"""@page {{ size: {TEL_W}mm {TEL_H}mm; margin: 7mm 5.5mm 14mm 5.5mm; }}
@page :left {{ margin-left: 5.5mm; margin-right: 5.5mm; }}
@page :right {{ margin-left: 5.5mm; margin-right: 5.5mm; }}
body {{ font-size: 9pt; line-height: 1.42; }}
p {{ text-indent: 1em; text-align: left; }}
body {{ hyphens: manual; -webkit-hyphens: manual; }}
.pagina, .finale {{ height: 126mm; }}
.frontespizio h1 {{ font-size: 17pt; }} .frontespizio .sub {{ font-size: 10pt; }}
.frontespizio .aut {{ margin-top: 10mm; font-size: 7.5pt; letter-spacing: .1em; color: #666; }} .frontespizio .gen {{ margin-top: 16mm; font-size: 8.5pt; }}
.copyright {{ font-size: 7.5pt; }} .dedica {{ font-size: 10pt; }}
.indice h2 {{ font-size: 13pt; margin-bottom: 4mm; }} .indice li {{ font-size: 8pt; }} .indice li.parte {{ font-size: 8.5pt; margin: 3mm 0 1.2mm; }}
.indice .n {{ width: 5.5mm; }} .indice .d {{ margin: 0 1mm; }}
.apertura {{ padding-top: 8mm; }} .apertura .lab {{ font-size: 8.5pt; letter-spacing: .25em; }} .apertura h1 {{ font-size: 14pt; margin: 3mm 0 8mm; }}
.apertura .foto {{ padding: 1.6mm 1.6mm 6mm; }} .apertura .foto img {{ width: 54mm; height: 36mm; }}
.apertura .ded {{ font-size: 8.8pt; margin: 9mm 0 0; }}
.finale .foto {{ padding: 1.6mm 1.6mm 6mm; }} .finale .foto img {{ width: 56mm; height: 37.3mm; }}
.num {{ padding-top: 12mm; font-size: 8.5pt; }} h2 {{ font-size: 13.5pt; margin: 2mm 0 7mm; }} .prologo h2 {{ padding-top: 16mm; }}
.nota {{ margin-left: .6em; }}
.grandi {{ font-size: 9pt; }} .grandi h4 {{ font-size: 11pt; }} .grandi h3 {{ font-size: 9.5pt; }}
"""


def interior_html(parti, nums=None, vuote=(), cellulare=False):
    toc, corpo, k = "", "", 0
    toc += ('<li class="parte"><span class="t">%s</span><span class="d"></span><span class="p">%s</span></li>'
            % (PROLOGO_TITOLO, nums["prologo"] if nums else ""))
    corpo += f'<section class="cap prologo"><h2>{PROLOGO_TITOLO}</h2>{corpo_html(PROLOGO)}</section>'
    for p, b in enumerate(BOOKS):
        n = b["n"]
        toc += ('<li class="parte"><span class="t">%s · %s</span><span class="d"></span><span class="p">%s</span></li>'
                % (PARTI[p], html.escape(b["title"]), nums["parti"][p] if nums else ""))
        img = ROOT / "immagini" / "romanzo" / f"parte{n}.jpg"
        if p in vuote:  # pagina bianca: l'apertura della parte cade sempre a destra
            corpo += '<div class="vuota"></div>'
        corpo += (f'<section class="apertura"><div class="lab">{PARTI[p]}</div><h1>{html.escape(b["title"])}</h1>'
                  f'<div class="foto"><img src="file://{img}"></div><p class="ded">{b["dedica"]}</p></section>')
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
.apertura .ded {{ text-align: center; text-indent: 0; font-style: italic; font-size: 10.5pt; line-height: 1.55; margin: 13mm 6mm 0; }}
.apertura .foto img {{ display: block; width: 88mm; height: 58.7mm; object-fit: cover; }}
.cap {{ page-break-before: always; }}
.prologo h2 {{ padding-top: 30mm; }}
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
{TEL_CSS if cellulare else ""}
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
    prologo = next(i + 1 for i, t in enumerate(testi_p) if i > 3 and t.startswith(PROLOGO_TITOLO.replace(" ", "").upper()))
    return dict(cap=cap, parti=parti, grandi=grandi, prologo=prologo), len(testi_p)


# copertina rigida KDP: risvolto di 15 mm, cerniera di 10 mm, dorso = pagine x spessore carta + 4,8 mm di cartone.
# Le misure esatte vanno confrontate con il modello KDP.
RISVOLTO, CERNIERA, CARTONE_DORSO = 15.0, 10.0, 4.8


def geometria(pagine, rigida=False):
    """Misure della copertina in mm. L: inizio del retro visibile, SX e D: inizio e larghezza del dorso,
    FX: inizio del fronte visibile, Y0 e YB: distanza del libro finito dal bordo alto e dal bordo basso del file."""
    if rigida:
        D = round(pagine * SPESSORE + CARTONE_DORSO, 2)
        L, SX = RISVOLTO, RISVOLTO + TW + CERNIERA / 2
        g = dict(W=2 * RISVOLTO + 2 * (TW + CERNIERA / 2) + D, H=TH + 6 + 2 * RISVOLTO, L=L, SX=SX, D=D, FX=SX + D + CERNIERA / 2,
                 Y0=RISVOLTO + 3, YB=RISVOLTO + 3, bar_x=SX - CERNIERA / 2 - 8 - BARCODE_W, bar_y=RISVOLTO + 3 + 19)
    else:
        D = round(pagine * SPESSORE, 2)
        g = dict(W=2 * (TW + BLEED) + D, H=TH + 2 * BLEED, L=BLEED, SX=BLEED + TW, D=D, FX=BLEED + TW + D, Y0=BLEED, YB=BLEED,
                 bar_x=BLEED + TW - BARCODE_GAP - BARCODE_W, bar_y=BLEED + BARCODE_GAP)
    g["rigida"] = rigida
    return g


def prepara_copertina(g):
    """Copertina intera (retro + dorso + fronte) dal disegno panoramico di Nano Banana (copertina_originale.png).
    Noemi e la ruota stanno sul fronte, il cielo a sinistra sul retro; sopra il disegno si allunga il cielo stellato
    per fare posto al titolo. Il risultato, ingrandito per la stampa, è immagini/romanzo/copertina.jpg
    (copertina_rigida.jpg per la copertina rigida)."""
    import random
    from PIL import Image, ImageDraw, ImageFilter
    cart = ROOT / "immagini" / "romanzo"
    im = Image.open(cart / "copertina_originale.png").convert("RGB")
    W, H = g["W"], g["H"]
    k = 142.0 / 700  # mm per pixel del disegno: il fronte va dalla farfalla alla ruota
    x0 = round(640 - (g["FX"] + 1) / k)  # il pixel 640 (la farfalla) cade 1 mm dopo l'inizio del fronte
    larg, alt = round(W / k), round(H / k)
    if x0 < 0:  # a sinistra il disegno non basta: si allunga a specchio (cielo, colline ed erba)
        esteso = Image.new("RGB", (im.width - x0, im.height))
        esteso.paste(im.crop((0, 0, -x0, im.height)).transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
        esteso.paste(im, (-x0, 0))
        im, x0 = esteso, 0
    disegno = im.crop((x0, 0, x0 + larg, im.height))
    # il fondo del disegno cade sul fondo del libro finito; sotto (nel risvolto) l'erba continua a specchio
    sotto = round((g["YB"] - BLEED) / k)
    if sotto:
        esteso = Image.new("RGB", (larg, im.height + sotto))
        esteso.paste(disegno, (0, 0))
        esteso.paste(disegno.crop((0, im.height - sotto, larg, im.height)).transpose(Image.FLIP_TOP_BOTTOM), (0, im.height))
        disegno = esteso
    tela = Image.new("RGB", (larg, alt))
    sopra = alt - disegno.height
    # il cielo che si allunga verso l'alto: i colori della prima riga del disegno, che si scuriscono salendo
    riga = disegno.crop((0, 0, larg, 12)).resize((larg, 1), Image.BOX).filter(ImageFilter.GaussianBlur(25))
    notte = (9, 11, 32)
    px = tela.load()
    rr = riga.load()
    for y in range(sopra + 40):
        f = min(1, y / (sopra + 40)) ** 1.4
        for x in range(larg):
            c = rr[x, 0]
            px[x, y] = tuple(round(n + (cc - n) * f) for n, cc in zip(notte, c))
    # il disegno sotto, con 40 pixel di sfumatura sull'attacco
    maschera = Image.new("L", disegno.size, 255)
    d = ImageDraw.Draw(maschera)
    for y in range(40):
        d.line((0, y, larg, y), fill=round(255 * y / 40))
    tela.paste(disegno, (0, sopra), maschera)
    # stelle nel cielo nuovo
    rnd = random.Random(7)
    d = ImageDraw.Draw(tela)
    for _ in range(round(larg * sopra / 900)):
        x, y = rnd.uniform(0, larg), rnd.uniform(0, sopra + 20)
        if (g["L"] + 8) / k < x < (g["L"] + TW - 8) / k and y > (g["Y0"] + 12) / k:
            continue  # niente stelle dietro al testo del retro
        r = rnd.choice([0.35, 0.45, 0.6, 0.8])
        v = rnd.randint(150, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(v, v, min(255, v + 10)))
    grande = tela.resize((round(W / 25.4 * 300), round(H / 25.4 * 300)), Image.LANCZOS)
    grande = grande.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=2))
    dst = cart / ("copertina_rigida.jpg" if g["rigida"] else "copertina.jpg")
    grande.save(dst, quality=92)
    return dst


def copertina_html(pagine, rigida=False, autore_piccolo=False):
    """Copertina KDP: retro + dorso + fronte, flessibile (abbondanza di 3,175 mm) o rigida (risvolti e cerniere)."""
    g = geometria(pagine, rigida)
    W, H, L, SX, D, FX, Y0, YB = (g[x] for x in ("W", "H", "L", "SX", "D", "FX", "Y0", "YB"))
    fondo = prepara_copertina(g)
    titolo = TITOLO.replace("luna park ", "luna park<br>")
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>{font_faces()}
@page {{ size: {W}mm {H}mm; margin: 0; }} html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.c {{ position:relative; width:{W}mm; height:{H}mm; overflow:hidden; background:#1C1C3A; }}
.fondo {{ position:absolute; left:0; top:0; width:{W}mm; height:{H}mm; background:url('file://{fondo}') 0 0/100% 100%; }}
.velo {{ position:absolute; left:{SX + D}mm; width:{W - SX - D}mm; }}
.v1 {{ top:0; height:{Y0 + 44}mm; background:linear-gradient(180deg, rgba(10,12,34,.55), rgba(10,12,34,0)); }}
.v2 {{ bottom:0; height:{YB + 42}mm; background:linear-gradient(0deg, rgba(8,10,20,.82), rgba(8,10,20,.82) {100 * (YB - BLEED) / (YB + 42):.0f}%, rgba(8,10,20,.45) 60%, rgba(8,10,20,0)); }}
.t {{ position:absolute; left:{FX}mm; width:{TW}mm; top:{Y0 + 17}mm; text-align:center; font-family:'Caladea', serif; font-weight:700;
      font-size:27pt; line-height:1.06; letter-spacing:.01em; color:#FFF4DC; text-shadow: 0 .4mm 2.2mm rgba(10,10,40,.85); }}
.st {{ position:absolute; left:{FX + 10}mm; width:{TW - 20}mm; bottom:{YB + 23}mm; text-align:center; font-family:'Caladea', serif; font-style:italic;
       font-size:11pt; line-height:1.3; color:#FFF4DC; text-shadow: 0 .3mm 1.5mm rgba(0,0,0,.9); }}
.autf {{ position:absolute; left:{FX}mm; width:{TW}mm; bottom:{YB + 10}mm; text-align:center; font-family:'Caladea', serif; font-size:13pt;
        letter-spacing:.24em; text-transform:uppercase; color:#fff; text-shadow: 0 .3mm 1.5mm rgba(0,0,0,.9); }}
{f".autf {{{{ font-size:8.5pt; letter-spacing:.16em; color:rgba(255,255,255,.72); bottom:{YB + 11}mm; }}}}" if autore_piccolo else ""}
.dorso {{ position:absolute; left:{SX}mm; top:0; width:{D}mm; height:{H}mm; background:rgba(5,6,18,.5); }}
.dorso .v {{ position:absolute; left:50%; top:50%; width:{TH - 30}mm; transform: translate(-50%,-50%) rotate(90deg); display:flex; justify-content:space-between;
            align-items:center; white-space:nowrap; color:#fff; }}
.dorso .v b {{ font-family:'Caladea', serif; font-weight:700; font-size:{min(12.5, D * 1.45):.1f}pt; color:#FFF4DC; letter-spacing:.03em; }}
.dorso .v i {{ font-family:'Caladea', serif; font-style:normal; font-size:{min(9, D * 1.05):.1f}pt; letter-spacing:.12em; text-transform:uppercase; }}
.card {{ position:absolute; left:{L + 14}mm; width:{TW - 28}mm; top:{Y0 + 22}mm; color:#F6EEFF; font-family:'Caladea', serif; font-size:10.8pt; line-height:1.5; }}
.card .cit {{ font-style:italic; font-size:14pt; line-height:1.35; color:#F2D79B; margin:0 0 5mm; text-align:left; }}
.card p {{ margin:0 0 3mm; text-align:justify; }}
.card .forte {{ font-style:italic; color:#F2D79B; }}
.autore {{ position:absolute; left:{L + 10}mm; bottom:{g["bar_y"] + 2}mm; font-family:'Caladea', serif; font-size:10pt; letter-spacing:.15em;
          text-transform:uppercase; color:#fff; }}
.barcode {{ position:absolute; left:{g["bar_x"]}mm; bottom:{g["bar_y"]}mm; width:{BARCODE_W}mm; height:{BARCODE_H}mm; background:#fff; }}
</style></head><body><div class="c"><div class="fondo"></div><div class="velo v1"></div><div class="velo v2"></div>
<div class="card"><p class="cit">«Mi chiamo Noemi, ho sei anni e tre quarti, e la mia testa è un luna park.»</p><p>{html.escape(RETRO)}</p><p class="forte">{html.escape(RETRO2)}</p></div>
<div class="autore">{html.escape(AUTORE)}</div><div class="barcode"></div>
<div class="dorso"><div class="v"><b>{TITOLO}</b><i>{html.escape(AUTORE)}</i></div></div>
<div class="t">{titolo}</div><div class="st">{SOTTOTITOLO}</div>
<div class="autf">{html.escape(AUTORE)}</div>
</div></body></html>""", D, W, H


# solo nella versione per cellulare, su richiesta dell'autrice: (nome nel testo, nome nuovo, quante volte)
NOMI_CELLULARE = [
    ("Anna", "Glenda", 17),    # la maestra supplente
    ("Elena", "Mila", 1),      # la mamma
    ("Matteo", "Simone", 3),   # il ragazzo dell'open day di Informatica, per lasciare il nome al papà
    ("Davide", "Matteo", 4),   # il papà
    ("Irene", "Elide", 23),    # l'amica delle superiori
    ("Pepe tremava tutto", "Daisy tremava tutta", 1),
    ("Pepe", "Daisy", 5),      # l'agnellino della fattoria
    ("Bucefalo", "Pepe", 3),   # il gatto della nonna
]


def nomi_amici(parti):
    """I capitoli con i nomi della versione per amici e parenti (PDF per cellulare ed EPUB)."""
    parti = {n: [dict(c) for c in caps] for n, caps in parti.items()}
    for vecchio, nuovo, volte in NOMI_CELLULARE:
        quante = 0
        for caps in parti.values():
            for c in caps:
                for campo in ("title", "body"):
                    c[campo], k = re.subn(r"\b%s\b" % vecchio, nuovo, c[campo])
                    quante += k
        assert quante == volte, (vecchio, quante)
    return parti


def cellulare(parti):
    """PDF da leggere sul cellulare: copertina (il fronte, come per il Kindle) e testo con l'indice aggiornato.
    Salva anche il fronte della copertina in BUILD/romanzo_tel_fronte.jpg, che usa l'EPUB per amici e parenti."""
    parti = nomi_amici(parti)
    h, pdf = BUILD / "romanzo_tel.html", BUILD / "romanzo_tel.pdf"
    nums = None
    for _ in range(4):
        h.write_text(interior_html(parti, nums, cellulare=True), encoding="utf-8")
        render([dict(html=str(h), pdf=str(pdf), footer=True)])
        nuovi, n = trova_pagine(pdf)
        if nuovi == nums:
            break
        nums = nuovi
    # copertina: il fronte della copertina stampata, su fondo notte
    fronte = BUILD / "romanzo_tel_fronte.jpg"
    from PIL import Image
    pagine = len(PdfReader(str(KDP / f"{OUT} - interni KDP.pdf")).pages)
    g = geometria(pagine)
    # la copertina, con il nome dell'autrice più piccolo e discreto
    html_cop, *_ = copertina_html(pagine, autore_piccolo=True)
    hc, pc = BUILD / "romanzo_tel_copertina.html", BUILD / "romanzo_tel_copertina.pdf"
    hc.write_text(html_cop, encoding="utf-8")
    render([dict(html=str(hc), pdf=str(pc))])
    cop = BUILD / "romanzo_tel_cop.png"
    subprocess.run(["pdftoppm", "-png", "-r", "250", "-singlefile", "-x", str(round(g["FX"] / 25.4 * 250)), "-y", str(round(g["Y0"] / 25.4 * 250)),
                    "-W", str(round(TW / 25.4 * 250)), "-H", str(round(TH / 25.4 * 250)), str(pc), str(cop.with_suffix(""))], check=True)
    Image.open(cop).convert("RGB").save(fronte, quality=88)
    ch, cp = BUILD / "romanzo_tel_cop.html", BUILD / "romanzo_tel_cop.pdf"
    ch.write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>@page {{ size: {TEL_W}mm {TEL_H}mm; margin: 0; }}
html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
div {{ width:{TEL_W}mm; height:{TEL_H}mm; background:#0D0F2A; display:flex; align-items:center; justify-content:center; }}
img {{ width:{TEL_W}mm; }}</style></head><body><div><img src="file://{fronte}"></div></body></html>""", encoding="utf-8")
    render([dict(html=str(ch), pdf=str(cp))])
    w = PdfWriter()
    w.add_page(PdfReader(str(cp)).pages[0])
    for pg in PdfReader(str(pdf)).pages:
        w.add_page(pg)
    w.add_metadata({"/Title": f"{TITOLO} - {SOTTOTITOLO}", "/Author": AUTORE})
    w.compress_identical_objects()
    dst = PDFDIR / f"{OUT} (per cellulare).pdf"
    with open(dst, "wb") as f:
        w.write(f)
    print(f"  per cellulare: {n + 1} pagine, {dst.stat().st_size / 1e6:.1f} MB")


def interni_kdp(parti, tag, dst):
    """Interni per la stampa KDP in dst, con ogni parte su una pagina destra; restituisce pagine e numeri delle pagine."""
    h, pdf = BUILD / f"{tag}.html", BUILD / f"{tag}.pdf"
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
    with open(dst, "wb") as f:
        w.write(f)
    return n + n % 2, nums


def main():
    parti = testi()
    interni = KDP / f"{OUT} - interni KDP.pdf"
    pagine, nums = interni_kdp(parti, "romanzo_int", interni)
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
    cellulare(parti)
    print(f"{TITOLO} (romanzo): {pagine} pagine {TW}x{TH} mm, parti a pag. {nums['parti']}, per i grandi a pag. {nums['grandi']}")
    print(f"  copertina: dorso {dorso} mm, file {W:.2f} x {H:.2f} mm")
    # copertina rigida: i nomi della versione per amici e parenti, copertina con risvolti, cerniere e dorso con il cartone
    pagine_r, nums_r = interni_kdp(nomi_amici(parti), "romanzo_int_rigida", KDP / f"{OUT} - interni copertina rigida KDP.pdf")
    print(f"  interni copertina rigida (nomi per amici e parenti): {pagine_r} pagine, parti a pag. {nums_r['parti']}")
    cop, dorso, W, H = copertina_html(pagine_r, rigida=True)
    ch, cp = BUILD / "romanzo_cop_rigida.html", BUILD / "romanzo_cop_rigida.pdf"
    ch.write_text(cop, encoding="utf-8")
    render([dict(html=str(ch), pdf=str(cp))])
    w = PdfWriter()
    w.add_page(PdfReader(str(cp)).pages[0])
    w.add_metadata({"/Title": TITOLO, "/Author": AUTORE})
    with open(KDP / f"{OUT} - copertina rigida KDP.pdf", "wb") as f:
        w.write(f)
    print(f"  copertina rigida: dorso {dorso} mm, file {W:.2f} x {H:.2f} mm")


if __name__ == "__main__":
    main()
