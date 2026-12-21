#!/usr/bin/env python3
"""Edizione integrale con copertina rigida (Amazon KDP): i 5 libri di Noemi come un'unica storia.

I testi dei singoli libri restano invariati: qui si cuciono insieme con i RACCORDI, che
sistemano la fine di ogni libro e l'inizio del successivo. Formato 6 x 9 pollici
(15,24 x 22,86 cm), interni a colori premium senza abbondanza, capitoli numerati da 1 a 50.

    NODE_PATH=$(npm root -g) python3 make_integrale.py
"""
import datetime
import html
import re

from pypdf import PdfReader, PdfWriter

from build import AUTORE, BOOKS, BUILD, KDP, ROOT, body_html, font_faces, inline, parse, render

TITOLO = "Le storie di Noemi"
SOTTOTITOLO = "Dalla prima elementare al diploma"
OUT = "Le storie di Noemi - edizione integrale"
ANNO = datetime.date.today().year

# 6 x 9 pollici; margini oltre i minimi KDP per 301-500 pagine (interno 15,9 mm, esterno 6,4 mm)
TW, TH = 152.4, 228.6
PARTI = ["Parte prima", "Parte seconda", "Parte terza", "Parte quarta", "Parte quinta"]

# (libro, testo originale, testo nell'edizione integrale): ogni originale deve comparire una volta sola
RACCORDI = [
    # nella storia unica non si parla di "libri"
    (2, "Ma non sarebbe vero. E questo libro è vero.", "Ma non sarebbe vero. E questa storia è vera."),
    (5, "Il PDP, se non avete letto gli altri libri, è il Piano", "Il PDP, ve lo ricordate, è il Piano"),
    # la scelta della scuola si annunciava alla fine del libro 3 con le stesse parole con cui comincia la parte quarta
    (3, "Ma come ho scelto la mia scuola, e quanto è stato difficile, è un'altra storia. Una storia con dentro un numero che non mi aspettavo, "
        "un nemico che conoscevo benissimo e una vecchia cassetta degli attrezzi.\n\nVe la racconterò un'altra volta.",
        "Ma come ho scelto la mia scuola, e quanto è stato difficile, ve lo racconto tra poco."),
    # il nonno è andato a lavorare a undici anni (libri 3 e 4): il libro 5 diceva quindici
    (5, "il suo primo giorno di officina, aveva quindici anni? Uno meno di te, quasi.",
        "il suo primo giorno di officina, aveva undici anni? Tre meno di te."),
    (5, "invece è andato a lavorare a quindici anni.", "invece è andato a lavorare a undici anni."),
    # 1 -> 2: niente "Continua", e il libro 2 riparte dal giorno cerchiato sul calendario
    (1, "\n\n*Continua...*", ""),
    (2, "Il posto della neuropsichiatria non era come me lo immaginavo.",
     "Il giorno cerchiato in rosso sul calendario della cucina, alla fine, è arrivato. Nello zaino, in fondo in fondo, "
     "avevo messo il quaderno segreto, quello con le quattro lettere. Come un portafortuna.\n\n"
     "Il posto della neuropsichiatria non era come me lo immaginavo."),
    # 2 -> 3: "tutte le cose belle" diventa l'inchiesta della seconda media
    (2, "\n\n*Continua...*", ""),
    (3, "Mi chiamo Noemi, ho dodici anni e mezzo, faccio la seconda media e ho l'ADHD.\n\n"
        "Ecco. L'ho detto nella prima riga, così ci togliamo il pensiero.\n\n"
        "Se avete letto i miei libri precedenti, sapete già tutto: il luna park nella testa, la farfalla dell'attenzione, "
        "il razzo con i freni da monopattino, la dottoressa Greta con le scarpe gialle, il manuale azzurro della mamma. "
        "Se non li avete letti, non importa. Vi basta sapere che il mio cervello va velocissimo, che a volte guida lui e non io, "
        "e che ci ho messo anni a capire che non ero sbagliata. Solo fatta in un altro modo.\n\n"
        "Questo libro, però, non parla di quanto è difficile avere l'ADHD.",
     "Quelle due parole, *tutte le cose belle*, mi sono rimaste in testa per un anno intero, come una canzone che non va più via.\n\n"
     "Adesso ho dodici anni e mezzo e faccio la seconda media. Il luna park nella testa, la farfalla dell'attenzione, "
     "il razzo con i freni da monopattino ci sono ancora tutti: il mio cervello va sempre velocissimo, e a volte guida lui e non io. "
     "Ma ormai so che non sono sbagliata. Solo fatta in un altro modo.\n\n"
     "Questa parte della mia storia, però, non parla di quanto è difficile avere l'ADHD."),
    # 3 -> 4: il libro 4 torna indietro a settembre della terza media
    (3, "\n\n*Fine.*", ""),
    (4, "Se avete letto *Ho l'ADHD! E allora?*, sapete già com'è andata la mia terza media: l'inchiesta sulle cose belle, "
        "il Club dei Cervelli Turbo, la decisione del farmaco, l'esame con la cravatta a pinguini.\n\n"
        "Ma c'è una parte di quell'anno che non vi ho raccontato. L'ho tenuta da parte perché era troppo grande per stare "
        "in un capitolo solo. Era grande come un labirinto.",
     "Così è finita la mia terza media: con l'inchiesta sulle cose belle, il Club dei Cervelli Turbo, la decisione del farmaco, "
     "l'esame con la cravatta a pinguini e una festa sotto l'albero di fichi.\n\n"
     "Ma c'è una parte di quell'anno che ho saltato. L'ho tenuta da parte perché era troppo grande per stare "
     "in un capitolo solo. Era grande come un labirinto. E per raccontarvela devo tornare indietro di qualche mese, a settembre."),
    # 4 -> 5: dall'iscrizione al primo giorno di superiori
    (4, "\n\n*Fine.*", ""),
    (5, "Se avete letto *Plusdotata, io?*, sapete come è finita la mia terza media: con un ingranaggio piccolo e lucido "
        "e un cacciavite con il manico di legno consumato, chiusi nella tasca davanti dello zaino nuovo.",
     "L'esame è passato. L'estate pure, tra il corso di recupero e le frazioni sistemate una per una (quasi tutte). "
     "E la mia terza media si è chiusa così: con un ingranaggio piccolo e lucido e un cacciavite con il manico "
     "di legno consumato, chiusi nella tasca davanti dello zaino nuovo."),
    (5, "Prima di chiudere questo libro, vi lascio l'ultima lista.", "Prima di salutarvi, vi lascio l'ultima lista."),
]

DEDICA = ("A chi ha un luna park in testa.<br>E a chi ha imparato ad amarlo.<br><br>"
          "A tutte le mamme e i papà<br>che hanno imparato a conoscere i loro figli<br>da capo.")

RETRO = ("Noemi ha sei anni e tre quarti e nella sua testa c'è un luna park con tutte le giostre accese. "
         "A scuola dicono che «può, ma non si applica». Poi arrivano quattro lettere, ADHD, una dottoressa con le scarpe gialle, "
         "un razzo con i freni da monopattino da imparare a guidare, la lista delle cose belle che gli altri non vedono, "
         "una sorpresa chiamata plusdotazione e la scelta della scuola superiore. Fino a cinque anni di fatica, amiche fantastiche, "
         "prof che trasformano i muri in scale e una famiglia sempre dalla sua parte. Fino al diploma.")
RETRO2 = "Tutta la storia di Noemi, dalla prima elementare al diploma, in un unico volume."


# nella storia unica due personaggi diversi non possono avere lo stesso nome: (libro, nome, nuovo nome, quante volte)
RINOMINE = [
    (1, "Sofia", "Emma", 1),        # compagna delle elementari; Sofia è l'amica delle superiori
    (1, "Giulia", "Elisa", 1),      # compagna delle elementari; Giulia è la tutor
    (2, "Giulia", "Elisa", 1),
    (5, "Pietro", "Lorenzo", 7),    # compagno del progetto di quinta; Pietro è il compagno delle elementari
    (4, "Davide", "Marco", 1),      # il ragazzo di Trasporti e Logistica; Davide è il papà
    (5, "Davide", "Marco", 1),
]


def testi():
    libri = {b["n"]: (ROOT / "testi" / b["file"]).read_text(encoding="utf-8") for b in BOOKS}
    for n, vecchio, nuovo in RACCORDI:
        assert libri[n].count(vecchio) == 1, (n, vecchio[:60])
        libri[n] = libri[n].replace(vecchio, nuovo)
    for n, vecchio, nuovo, volte in RINOMINE:
        libri[n], quante = re.subn(r"\b%s\b" % vecchio, nuovo, libri[n])
        assert quante == volte, (n, vecchio, quante)
    return {n: parse(t) for n, t in libri.items()}


# formati: pagina (mm), margini, altezza delle pagine centrate, foto delle aperture (mm)
FORMATI = {"6x9": dict(w=TW, h=TH, m="18mm 18mm 22mm 18mm", alt=186, foto=(84, 118)),
           "A5": dict(w=148, h=210, m="17mm 16mm 19mm 16mm", alt=172, foto=(72, 101))}


def interior_html(parti, nums=None, fmt="6x9"):
    F = FORMATI[fmt]
    toc, corpo, k = "", "", 0
    for p, b in enumerate(BOOKS):
        n = b["n"]
        toc += ('<li class="parte p%d"><span class="t">%s · %s</span><span class="d"></span><span class="p">%s</span></li>'
                % (n, PARTI[p], html.escape(b["title"]), nums["parti"][p] if nums else ""))
        img = ROOT / "immagini" / ("l%d_copertina.jpg" % n)
        corpo += (f'<section class="apertura p{n}"><div class="foto"><img src="file://{img}"></div>'
                  f'<div class="lab">{PARTI[p]}</div><h1>{html.escape(b["title"])}</h1><div class="sub">{html.escape(b["subtitle"])}</div></section>')
        for i, c in enumerate(parti[n]):
            k += 1
            toc += ('<li class="p%d"><span class="n">%d</span><span class="t">%s</span><span class="d"></span><span class="p">%s</span></li>'
                    % (n, k, inline(c["title"]), nums["cap"][k - 1] if nums else ""))
            vign = ROOT / "immagini" / ("l%d_cap%02d.jpg" % (n, i + 1))
            corpo += (f'<section class="cap-sez p{n}"><div class="vign"><img src="file://{vign}"></div><div class="num">Capitolo {k}</div>'
                      f'<h2>{inline(c["title"])}</h2>{body_html(c["body"])}</section>')
    toc += '<li class="parte"><span class="t">Per i grandi</span><span class="d"></span><span class="p">%s</span></li>' % (nums["grandi"] if nums else "")
    grandi = ""
    for b in BOOKS:
        grandi += f'<div class="gp p{b["n"]}"><h4>{html.escape(b["title"])}</h4>'
        grandi += "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(p)) for t, p in b["grandi"]) + "</div>"
    pal = "\n".join(f".p{b['n']} {{ --acc: {b['accent']}; }}" for b in BOOKS)
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>
{font_faces()}
@page {{ size: {F['w']}mm {F['h']}mm; margin: {F['m']}; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ --acc: #9B5DE5; margin: 0; font-synthesis: none; font-family: 'Lexend', 'Simboli', sans-serif; font-weight: 330; font-size: 10.6pt; line-height: 1.56;
       color: #2E2438; hyphens: auto; -webkit-hyphens: auto; }}
{pal}
p {{ margin: 0 0 .55em; text-align: left; orphans: 2; widows: 2; }}
em {{ font-style: italic; }}
.pagina {{ height: {F['alt']}mm; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; page-break-after: always; }}
.frontespizio .serie {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; letter-spacing: .18em; font-size: 9pt; color: #9B5DE5; text-transform: uppercase; }}
.frontespizio h1 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 34pt; line-height: 1.1; margin: 8mm 0 4mm; color: #3B2A4A; }}
.frontespizio .sub {{ font-family: 'Fredoka', 'Simboli'; font-weight: 400; font-size: 14pt; color: #6B5B7B; }}
.frontespizio .aut {{ margin-top: 12mm; font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 15pt; color: #3B2A4A; }}
.copyright {{ justify-content: flex-end; font-size: 8.5pt; line-height: 1.5; color: #6B5B7B; }}
.dedica {{ font-family: 'Patrick Hand', 'Simboli'; font-size: 16pt; line-height: 1.5; color: #5A4A6A; }}
.indice {{ page-break-after: always; }}
.indice h2 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 22pt; color: #3B2A4A; margin: 0 0 6mm; text-align: left; }}
.indice ol {{ list-style: none; padding: 0; margin: 0; }}
.indice li {{ display: flex; align-items: baseline; margin-bottom: 2.1mm; font-size: 10pt; }}
.indice li.parte {{ margin: 4.5mm 0 2.6mm; font-size: 11pt; }}
.indice li.parte .t {{ font-weight: 700; color: var(--acc); }}
.indice .n {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; color: #fff; background: var(--acc); width: 6.5mm; height: 6.5mm; border-radius: 50%;
              display: inline-flex; align-items: center; justify-content: center; font-size: 8pt; margin-right: 3mm; flex: none; }}
.indice .t {{ font-family: 'Fredoka', 'Simboli'; font-weight: 500; }}
.indice .d {{ flex: 1; border-bottom: 1.5px dotted #C8BED3; margin: 0 2mm; transform: translateY(-1mm); }}
.indice .p {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; color: #6B5B7B; }}
.apertura {{ page-break-before: always; page-break-after: always; text-align: center; }}
.apertura .foto img {{ display: block; width: {F['foto'][0]}mm; height: {F['foto'][1]}mm; object-fit: cover; margin: 6mm auto 9mm; border-radius: 5mm; box-shadow: 0 2mm 5mm rgba(59,42,74,.22); }}
.apertura .lab {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 11pt; letter-spacing: .25em; text-transform: uppercase; color: var(--acc); }}
.apertura h1 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 26pt; line-height: 1.12; color: #3B2A4A; margin: 3mm 0 3mm; }}
.apertura .sub {{ font-family: 'Fredoka', 'Simboli'; font-weight: 400; font-size: 12.5pt; color: #6B5B7B; }}
.cap-sez {{ page-break-before: always; }}
.vign {{ margin: 0 0 4mm; }}
.vign img {{ display: block; width: 100%; height: 60mm; object-fit: cover; border-radius: 4mm; box-shadow: 0 1.5mm 4mm rgba(59,42,74,.18); }}
.num {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 10pt; letter-spacing: .2em; text-transform: uppercase; color: var(--acc); text-align: center; }}
h2 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 21pt; line-height: 1.15; text-align: center; color: #3B2A4A; margin: 1.5mm 0 7mm; }}
.primo .cap {{ float: left; font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 3.3em; line-height: .82; margin: .06em .08em 0 0; color: var(--acc); }}
.stacco {{ text-align: center; color: var(--acc); letter-spacing: .6em; margin: 1.1em 0 1.1em; font-size: 9pt; page-break-after: avoid; }}
.nota {{ font-family: 'Patrick Hand', 'Simboli'; font-size: 1.16em; line-height: 1.45; color: #3B2A4A; background: #FFF8DC;
         background-image: repeating-linear-gradient(transparent, transparent calc(1.45em - 1px), #E9DDB0 calc(1.45em - 1px), #E9DDB0 1.45em);
         border-left: 4px solid var(--acc); border-radius: 2mm; padding: 2.5mm 4mm 2mm 5mm; margin: .9em 0 1em; transform: rotate(-.4deg); page-break-inside: avoid; }}
.nota p {{ margin: 0 0 .15em; }}
.continua {{ text-align: right; font-family: 'Fredoka', 'Simboli'; font-weight: 500; color: var(--acc); margin-top: 1.5em; font-size: 1.1em; }}
.grandi {{ page-break-before: always; font-size: 10pt; line-height: 1.55; }}
.grandi h2 {{ text-align: left; color: #3B2A4A; font-size: 22pt; margin-bottom: 2mm; }}
.grandi .intro {{ font-style: italic; color: #6B5B7B; margin-bottom: 4mm; }}
.grandi h4 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 14pt; color: var(--acc); margin: 7mm 0 1mm; page-break-after: avoid; }}
.grandi h3 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 12pt; color: #3B2A4A; margin: 4mm 0 1.2mm; page-break-after: avoid; }}
</style></head><body>
<div class="pagina frontespizio"><div class="serie">Edizione integrale</div><h1>{TITOLO}</h1><div class="sub">{SOTTOTITOLO}</div><div class="aut">{html.escape(AUTORE)}</div></div>
<div class="pagina copyright"><p>{TITOLO}<br>{SOTTOTITOLO}<br>Edizione integrale</p>
<p>Contiene: {" · ".join(html.escape(b["title"]) for b in BOOKS)}</p><p>© {ANNO} {html.escape(AUTORE)}<br>Tutti i diritti riservati.</p></div>
<div class="pagina dedica"><div>{DEDICA}</div></div>
<div class="indice"><h2>Indice</h2><ol>{toc}</ol></div>
{corpo}
<section class="grandi"><h2>Per i grandi</h2><p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi, divisa secondo le cinque parti del libro.</p>{grandi}</section>
</body></html>"""


def trova_pagine(pdf):
    import re
    testi_p = [re.sub(r"\s", "", p.extract_text() or "").upper() for p in PdfReader(str(pdf)).pages]
    cap = []
    for k in range(1, 51):
        pat = re.compile(r"CAPITOLO%d(?!\d)" % k)
        cap.append(next(i + 1 for i, t in enumerate(testi_p) if i > 4 and pat.search(t)))
    parti = [next(i + 1 for i, t in enumerate(testi_p) if i > 4 and t.startswith(p.replace(" ", "").upper())) for p in PARTI]
    grandi = next(i + 1 for i, t in enumerate(testi_p) if i > 4 and "QUALCHEPAROLA" in t)
    return dict(cap=cap, parti=parti, grandi=grandi), len(testi_p)


# Copertina rigida KDP: 15 mm di risvolto attorno, 10 mm di cerniera, 3 mm di cartone sopra e sotto;
# dorso = pagine x spessore carta + 4,8 mm di cartone. Le misure esatte vanno confrontate con il modello KDP.
RISVOLTO, CERNIERA, CARTONE_DORSO = 15.0, 10.0, 4.8
SPESSORE = 0.0572
BARCODE_W, BARCODE_H = 50.8, 30.5


def copertina_html(pagine):
    dorso = round(pagine * SPESSORE + CARTONE_DORSO, 2)
    pannello = TW + CERNIERA / 2  # retro e fronte: rifilo + metà cerniera
    W = 2 * RISVOLTO + 2 * pannello + dorso
    H = TH + 6 + 2 * RISVOLTO
    xs = RISVOLTO + pannello  # inizio dorso
    xf = xs + dorso  # inizio fronte
    safe = RISVOLTO + 3 + 13  # testi a 16 mm dal bordo del libro finito
    ritratti = ""
    pos = [(18, 90, -5), (59, 87, 3), (100, 90, -3), (38, 142, 4), (80, 140, -3)]  # 3 sopra, 2 sotto
    for k, (x, y, r) in enumerate(pos):
        img = ROOT / "immagini" / "integrale" / f"ritratto{k + 1}.jpg"
        ritratti += (f'<div class="r" style="left:{xf + CERNIERA / 2 + x}mm; top:{RISVOLTO + 3 + y}mm; transform: rotate({r}deg); z-index:{k}">'
                     f'<img src="file://{img}"><span>{k + 1}</span></div>')
    lista = "".join(f"<li><b>{k}</b> {html.escape(b['title'])}</li>" for k, b in enumerate(BOOKS, 1))
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>{font_faces()}
@page {{ size: {W}mm {H}mm; margin: 0; }} html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.c {{ position:relative; width:{W}mm; height:{H}mm; overflow:hidden;
      background: linear-gradient(180deg, #7C6CF2 0%, #B98AF0 28%, #FFB0A0 62%, #FFD98A 100%); }}
.stelle {{ position:absolute; inset:0; background-image: radial-gradient(circle, rgba(255,255,255,.9) 0 .5mm, transparent .6mm),
          radial-gradient(circle, rgba(255,255,255,.6) 0 .35mm, transparent .45mm);
          background-size: 23mm 19mm, 13mm 17mm; background-position: 3mm 4mm, 9mm 11mm; opacity:.55; }}
.dorso {{ position:absolute; left:{xs}mm; top:0; width:{dorso}mm; height:{H}mm; background: rgba(59,42,74,.92); }}
.dorso .v {{ position:absolute; left:50%; top:50%; width:{TH - 30}mm; transform: translate(-50%,-50%) rotate(90deg); display:flex; justify-content:space-between; align-items:center;
            font-family:'Fredoka', 'Simboli'; color:#fff; white-space:nowrap; }}
.dorso .v b {{ font-weight:700; font-size:{min(15, dorso * 1.55):.1f}pt; color:#FFE14D; }}
.dorso .v i {{ font-style:normal; font-weight:500; font-size:{min(10, dorso * 1.1):.1f}pt; letter-spacing:.06em; }}
.serie {{ position:absolute; left:{xf + CERNIERA / 2}mm; width:{TW}mm; top:{safe + 1}mm; text-align:center; }}
.serie span {{ font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:9pt; letter-spacing:.22em; color:#fff; background:#3B2A4A; padding:1.8mm 5mm; border-radius:10mm; }}
.t {{ position:absolute; left:{xf + CERNIERA / 2}mm; width:{TW}mm; top:{safe + 12}mm; text-align:center; font-family:'Fredoka', 'Simboli'; font-weight:700;
      font-size:44pt; line-height:1.0; color:#FFE14D; -webkit-text-stroke: 3mm #3B2A4A; paint-order: stroke fill; }}
.st {{ position:absolute; left:{xf + CERNIERA / 2}mm; width:{TW}mm; top:{safe + 52}mm; text-align:center; }}
.st span {{ font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:12pt; color:#3B2A4A; background:rgba(255,255,255,.9); padding:2mm 5.5mm; border-radius:10mm; }}
.r {{ position:absolute; width:35mm; height:47mm; border: 2.2mm solid #fff; border-radius: 4mm; overflow:hidden; box-shadow: 0 2mm 5mm rgba(59,42,74,.35); background:#fff; }}
.r img {{ width:100%; height:100%; object-fit:cover; display:block; }}
.r span {{ position:absolute; right:2mm; bottom:2mm; width:7mm; height:7mm; border-radius:50%; background:#3B2A4A; color:#fff; font-family:'Fredoka', 'Simboli'; font-weight:700;
          font-size:10pt; display:flex; align-items:center; justify-content:center; }}
.autf {{ position:absolute; left:{xf + CERNIERA / 2}mm; width:{TW}mm; bottom:{safe + 2}mm; text-align:center; }}
.autf span {{ font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:11pt; letter-spacing:.06em; color:#3B2A4A; background:rgba(255,255,255,.85); padding:1.5mm 5mm; border-radius:10mm; }}
.card {{ position:absolute; left:{RISVOLTO + 3 + 14}mm; width:{TW - 28}mm; top:{safe + 4}mm; background: rgba(255,255,255,.9); border-radius: 6mm; padding: 8mm 8.5mm;
         font-family: 'Lexend', 'Simboli'; font-weight: 340; font-size: 10.2pt; line-height: 1.55; color:#2E2438; box-sizing:border-box; }}
.card h3 {{ font-family:'Fredoka', 'Simboli'; font-weight:700; font-size: 17pt; margin: 0 0 3.5mm; color:#3B2A4A; }}
.card .forte {{ font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:11pt; color:#7C3AED; margin-top:3mm; }}
.card ol {{ list-style:none; padding:0; margin: 3mm 0 0; font-family:'Fredoka', 'Simboli'; font-weight:500; font-size:10pt; }}
.card li {{ margin: 1.2mm 0; }}
.card li b {{ display:inline-flex; width:5.5mm; height:5.5mm; border-radius:50%; background:#3B2A4A; color:#fff; font-size:8pt; align-items:center; justify-content:center; margin-right:2mm; }}
.autore {{ position:absolute; left:{RISVOLTO + 3 + 14}mm; bottom:{RISVOLTO + 3 + 19 + 2}mm; font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:10pt; letter-spacing:.05em; color:#3B2A4A; }}
.barcode {{ position:absolute; left:{xs - CERNIERA / 2 - 8 - BARCODE_W}mm; bottom:{RISVOLTO + 3 + 19}mm; width:{BARCODE_W}mm; height:{BARCODE_H}mm; background:#fff; }}
</style></head><body><div class="c"><div class="stelle"></div>
<div class="card"><h3>{TITOLO}</h3>{html.escape(RETRO)}<div class="forte">{html.escape(RETRO2)}</div><ol>{lista}</ol></div>
<div class="autore">{html.escape(AUTORE)}</div><div class="barcode"></div>
<div class="dorso"><div class="v"><b>{TITOLO}</b><i>{html.escape(AUTORE)}</i></div></div>
<div class="serie"><span>EDIZIONE INTEGRALE</span></div><div class="t">Le storie<br>di Noemi</div><div class="st"><span>{SOTTOTITOLO}</span></div>
{ritratti}<div class="autf"><span>{html.escape(AUTORE)}</span></div>
</div></body></html>""", dorso, W, H


def interni(parti, fmt):
    """Impagina gli interni in due passaggi (il secondo scrive i numeri di pagina nell'indice)."""
    h, pdf = BUILD / f"integrale_int_{fmt}.html", BUILD / f"integrale_int_{fmt}.pdf"
    h.write_text(interior_html(parti, fmt=fmt), encoding="utf-8")
    render([dict(html=str(h), pdf=str(pdf), footer=True)])
    nums, _ = trova_pagine(pdf)
    h.write_text(interior_html(parti, nums, fmt), encoding="utf-8")
    render([dict(html=str(h), pdf=str(pdf), footer=True)])
    nums2, n = trova_pagine(pdf)
    assert nums2 == nums, "l'indice ha spostato le pagine"
    return pdf, nums, n


def pannello_a5(cop_pdf, x0, dorso_w, cop_w, dst):
    """Ritaglia un pannello (retro o fronte) della copertina rigida e lo adatta all'A5 come pagina PDF."""
    from PIL import Image
    import subprocess
    png = BUILD / "integrale_cop_raster"
    if not png.with_suffix(".png").exists() or png.with_suffix(".png").stat().st_mtime < cop_pdf.stat().st_mtime:
        subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", str(cop_pdf), str(png)], check=True)
    im = Image.open(png.with_suffix(".png")).convert("RGB")
    px = im.width / cop_w
    h5 = TW * 210 / 148  # stessa proporzione dell'A5: si tolgono pochi mm sopra e sotto
    y0 = RISVOLTO + 3 + (TH - h5) / 2
    im = im.crop((round(x0 * px), round(y0 * px), round((x0 + TW) * px), round((y0 + h5) * px))).resize((1748, 2480), Image.LANCZOS)
    im.save(dst, "PDF", resolution=300)


def a5(parti, cop_pdf, dorso, W):
    """PDF A5 da leggere o stampare (copertina, interni, quarta) e versione A4 con due pagine per foglio."""
    from build import OUT as PDFDIR, two_up
    pdf, nums, n = interni(parti, "A5")
    fronte, retro = BUILD / "integrale_a5_fronte.pdf", BUILD / "integrale_a5_retro.pdf"
    pannello_a5(cop_pdf, RISVOLTO + TW + CERNIERA + dorso, dorso, W, fronte)
    pannello_a5(cop_pdf, RISVOLTO, dorso, W, retro)
    w = PdfWriter()
    for part in (fronte, pdf):
        for pg in PdfReader(str(part)).pages:
            w.add_page(pg)
    if (n + 2) % 2:
        w.add_blank_page()
    w.add_page(PdfReader(str(retro)).pages[0])
    w.add_metadata({"/Title": f"{TITOLO} - {SOTTOTITOLO}", "/Author": AUTORE})
    w.compress_identical_objects()
    dst = PDFDIR / f"{OUT} (A5 libro).pdf"
    with open(dst, "wb") as f:
        w.write(f)
    two_up(dst, PDFDIR / f"{OUT} (stampa A4, 2 pagine per foglio).pdf")
    print(f"  A5: {len(PdfReader(str(dst)).pages)} pagine, parti a pag. {nums['parti']}")


def main():
    parti = testi()
    assert sum(len(c) for c in parti.values()) == 50
    pdf, nums, n = interni(parti, "6x9")
    KDP.mkdir(exist_ok=True)
    w = PdfWriter()
    for pg in PdfReader(str(pdf)).pages:
        w.add_page(pg)
    if n % 2:
        w.add_blank_page()
    w.add_metadata({"/Title": f"{TITOLO} - {SOTTOTITOLO}", "/Author": AUTORE})
    w.compress_identical_objects()
    with open(KDP / f"{OUT} - interni copertina rigida.pdf", "wb") as f:
        w.write(f)
    pagine = n + n % 2
    cop, dorso, W, H = copertina_html(pagine)
    ch, cp = BUILD / "integrale_cop.html", BUILD / "integrale_cop.pdf"
    ch.write_text(cop, encoding="utf-8")
    render([dict(html=str(ch), pdf=str(cp))])
    w = PdfWriter()
    w.add_page(PdfReader(str(cp)).pages[0])
    w.add_metadata({"/Title": TITOLO, "/Author": AUTORE})
    with open(KDP / f"{OUT} - copertina rigida.pdf", "wb") as f:
        w.write(f)
    print(f"{TITOLO}: {pagine} pagine 6x9, parti a pag. {nums['parti']}, per i grandi a pag. {nums['grandi']}")
    print(f"  copertina rigida: dorso {dorso} mm, file {W:.1f} x {H:.1f} mm")
    a5(parti, KDP / f"{OUT} - copertina rigida.pdf", dorso, W)


if __name__ == "__main__":
    main()
