#!/usr/bin/env python3
"""Impagina i libri di Noemi: HTML -> PDF A5 (Chromium/Playwright) + versione stampa A4 (2 pagine A5 affiancate)."""
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation, PageObject


ROOT = Path(__file__).parent
OUT = ROOT / "pdf"
BUILD = Path(os.environ.get("BUILD_DIR", "/tmp/claude-0/s/625385056945/scratchpad/build"))
BUILD.mkdir(parents=True, exist_ok=True)
OUT.mkdir(exist_ok=True)
KDP = ROOT / "kdp"

AUTORE = "Mila Pizzolato"

BOOKS = [
    dict(n=1, file="libro1.txt", title="...e se fosse ADHD?", cover_lines=["...e se fosse", "ADHD?"],
         subtitle="Noemi, la bambina luna park", age="Dai 6 anni", palette=("#8FD3F4", "#FFE58F", "#FF7A59", "#FFC93C"),
         accent="#FF7A59", font=12.6, lh=1.72, out="1 - e se fosse ADHD",
         dedica="A tutti i bambini a cui hanno detto<br>«può, ma non si applica».<br><br>Voi potete. E vi applicate.<br>Solo che nessuno lo vede ancora.",
         back="Noemi ha sei anni e tre quarti e nella sua testa c'è un luna park con tutte le giostre accese. Non riesce a stare seduta, le parole le escono prima della mano alzata e i dettati finiscono con «il gatto dorme azzurro». A scuola dicono che «può, ma non si applica». A casa la paragonano alla cugina Beatrice. Ma un'amica, una nonna e una maestra con i capelli viola cominciano a vedere quello che nessuno ha visto. E se non fosse colpa di Noemi?",
         grandi=[
             ("Non è pigrizia, non è maleducazione", "Molti bambini con ADHD (disturbo da deficit di attenzione e iperattività) arrivano alla diagnosi dopo anni di «può ma non si applica». Distrazione, difficoltà a stare fermi, impulsività e disorganizzazione non sono una scelta: dipendono da un modo diverso di funzionare delle funzioni esecutive, cioè la parte del cervello che regola attenzione, freni e organizzazione."),
             ("I segnali da osservare", "Fatica costante e superiore all'età a mantenere l'attenzione, a stare seduti, ad aspettare il turno; compiti che durano ore; oggetti persi di continuo; tante note nonostante la buona volontà. Contano la persistenza nel tempo (almeno sei mesi) e la presenza in più contesti: a casa, a scuola, con gli amici."),
             ("A chi rivolgersi", "Il primo passo è parlarne con il pediatra, che può indirizzare a un servizio di Neuropsichiatria dell'Infanzia e dell'Adolescenza (NPIA) per una valutazione. La diagnosi la fa solo uno specialista, con test, osservazioni e questionari per famiglia e scuola."),
             ("Che cosa aiuta da subito", "Evitare i paragoni con fratelli, cugini e compagni. Dare un'istruzione alla volta, guardando il bambino negli occhi. Lodare anche i piccoli successi. Rendere il tempo visibile (timer, orologi). E ricordare che dietro una bambina «troppo» c'è quasi sempre una bambina che ci sta provando con tutte le sue forze."),
         ]),
    dict(n=2, file="libro2.txt", title="Ho l'ADHD, e adesso?", cover_lines=["Ho l'ADHD,", "e adesso?"],
         subtitle="Noemi e il razzo con i freni da monopattino", age="Dagli 8 anni", palette=("#7FD1C7", "#C9F2C7", "#2E9C8F", "#FFE14D"),
         accent="#2E9C8F", font=11.8, lh=1.68, out="2 - Ho l'ADHD, e adesso",
         dedica="Alle mamme e ai papà che hanno avuto il coraggio<br>di cancellare tutto quello che pensavano di sapere<br>e di ricominciare a conoscere i loro figli da zero.",
         back="In terza elementare Noemi incontra una dottoressa con le scarpe gialle e scopre che le quattro lettere scritte nel suo quaderno segreto hanno un significato: il suo cervello è un razzo potentissimo con i freni di un monopattino. Ma la diagnosi non è una bacchetta magica: arrivano il PDP, i cinque in storia nonostante lo studio, i «buchi nel formaggio», la guerra dei compiti. E una mamma e un papà che devono imparare a conoscere la loro figlia da capo. Fino alla domanda più importante: e adesso?",
         grandi=[
             ("La diagnosi è un punto di partenza", "Sapere che un figlio ha l'ADHD porta spesso emozioni contrastanti: sollievo, paura, senso di colpa. È importante ripetersi (e ripetere al bambino) che non è colpa di nessuno: l'ADHD è una condizione del neurosviluppo, non il risultato di un'educazione sbagliata."),
             ("A scuola: il PDP", "Per gli alunni con ADHD la scuola può predisporre un Piano Didattico Personalizzato (PDP), condiviso con la famiglia, con strumenti compensativi e misure dispensative: posto vicino all'insegnante, consegne brevi e scritte, tempi aggiuntivi o verifiche ridotte, mappe, pause di movimento, interrogazioni programmate. Giusto non vuol dire uguale."),
             ("Gli strumenti non fanno magie", "Anche con il PDP le difficoltà possono restare: è normale. Le lacune accumulate prima della diagnosi si recuperano un passo alla volta, con metodi attivi e multisensoriali. Un brutto voto racconta com'è andata quel giorno, non quanto vale vostro figlio."),
             ("Il parent training", "Molti servizi propongono percorsi di parent training: incontri per genitori in cui si impara come funziona l'ADHD e come comunicare in modo efficace (un'istruzione alla volta, routine visibili, rinforzi positivi, gestione delle esplosioni emotive). Cercare dieci minuti al giorno di tempo piacevole insieme, senza correggere, cambia la relazione più di mille rimproveri."),
         ]),
    dict(n=3, file="libro3.txt", title="Ho l'ADHD! E allora?", cover_lines=["Ho l'ADHD!", "E allora?"],
         subtitle="Noemi e le cose belle che gli altri non vedono", age="Dagli 11 anni", palette=("#FF9A8B", "#FFD3A5", "#9B5DE5", "#FFFFFF"),
         accent="#9B5DE5", font=11.2, lh=1.65, out="3 - Ho l'ADHD! E allora",
         dedica="A chi ha un luna park in testa.<br>E a chi ha imparato ad amarlo.",
         back="Noemi ha dodici anni e mezzo, fa la seconda media e ha deciso di fare un'inchiesta: quali sono le cose belle che si perdono le persone senza ADHD? Tra un pullman rotto in montagna, un fumetto disegnato in sei ore di fila, un ragazzino da difendere e un amico che la capisce con uno sguardo, la lista si allunga. Ma arrivano anche le giornate no, un consiglio orientativo che le chiude le porte e una scelta importante: provare un farmaco. Non per diventare un'altra. Per poter scegliere.",
         grandi=[
             ("Le risorse, non solo le difficoltà", "Ragazze e ragazzi con ADHD sentono parlare soprattutto di ciò che non riescono a fare. Aiutarli a riconoscere i propri punti di forza (creatività, energia, empatia, umorismo, coraggio, capacità di iperfocalizzarsi su ciò che li appassiona) è fondamentale per l'autostima, soprattutto alle medie."),
             ("Il confronto con i pari", "Alle medie il confronto con i compagni si fa più forte. Conoscere altri ragazzi con ADHD, potersi raccontare con le proprie parole e avere adulti che non sminuiscono le ambizioni aiuta ad accettarsi. Nell'orientamento, la domanda giusta non è «quale scuola è abbastanza facile?» ma «quali strumenti servono per farcela nella scuola che desidera?»."),
             ("Sul farmaco: informazioni importanti", "In Italia il metilfenidato è prescritto, all'interno di un percorso di cura che comprende anche interventi psicoeducativi e scolastici, dai centri specialistici di riferimento di Neuropsichiatria dell'Infanzia e dell'Adolescenza, con controlli regolari (peso, altezza, pressione, frequenza cardiaca, sonno, appetito). Non è una cura definitiva: agisce finché è in circolo e aiuta a gestire i sintomi. Non è obbligatorio e la decisione si prende insieme, coinvolgendo il ragazzo."),
             ("Questo libro non sostituisce il medico", "La storia di Noemi semplifica alcune informazioni per renderle comprensibili ai ragazzi. Effetti, dosi, tempi ed eventuali pause vanno sempre valutati con il neuropsichiatra infantile che segue vostro figlio. Per dubbi e paure (anche quelle nate da ciò che si legge online) la persona giusta a cui chiedere è lo specialista."),
         ]),
    dict(n=4, file="libro4.txt", title="Plusdotata, io?", cover_lines=["Plusdotata,", "io?"],
         subtitle="Noemi e la scelta della scuola superiore", age="Dagli 11 anni", palette=("#5B6CFF", "#FFD36E", "#4B5BD6", "#FFE14D"),
         accent="#4B5BD6", font=11.2, lh=1.65, out="4 - Plusdotata, io",
         dedica="A chi ha in mano un consiglio orientativo<br>che non gli somiglia.<br><br>E a chi gli insegna a chiedersi<br>non «ce la faccio?»,<br>ma «cosa mi serve per farcela?».",
         back="Terza media: è il momento di scegliere la scuola superiore. Noemi visita gli open day e si innamora di tre istituti tecnici: Informatica, Meccatronica, Trasporti e Logistica. Ma davanti a ognuno c'è lo stesso guardiano: la matematica. Il consiglio orientativo le propone un corso professionale di tre anni, «più facile». Poi la rivalutazione per le superiori porta una sorpresa: ADHD e plusdotazione, quoziente intellettivo 129. Peccato che le frazioni restino lì, antipatiche come sempre. Come si sceglie una scuola quando il talento e le lacune stanno nello stesso cervello?",
         grandi=[
             ("La doppia eccezionalità", "Plusdotazione e ADHD possono coesistere: si parla di doppia eccezionalità (in inglese twice exceptional). Le due condizioni tendono a mascherarsi a vicenda: l'intelligenza compensa le difficoltà attentive, e l'ADHD fa sembrare i risultati scolastici «nella media». Molti di questi ragazzi vengono riconosciuti tardi, spesso alle medie o alle superiori."),
             ("Il profilo conta più del numero", "Nei ragazzi con ADHD il quoziente intellettivo totale può sottostimare il potenziale, perché memoria di lavoro e velocità di elaborazione abbassano la media. Per questo lo specialista legge il profilo nel suo insieme (ad esempio gli indici di comprensione verbale e di ragionamento visuopercettivo) e non si ferma alla soglia di un singolo punteggio."),
             ("Aggiornare la certificazione", "Al passaggio tra medie e superiori è utile aggiornare la valutazione specialistica, così la nuova scuola riceve un quadro attuale. Anche per gli studenti ad alto potenziale intellettivo la scuola può predisporre un Piano Didattico Personalizzato (nota MIUR n. 562 del 3 aprile 2019), da affiancare a quello per l'ADHD."),
             ("Il consiglio orientativo e gli open day", "Il consiglio orientativo non è vincolante: la scelta spetta allo studente e alla famiglia. Agli open day vale la pena chiedere del referente per l'inclusione, di come viene applicato il PDP, di sportelli e corsi di recupero, della possibilità di cambiare indirizzo nel biennio, e di parlare con studenti con un profilo simile. Un percorso professionale è un'ottima strada quando nasce da un interesse, non quando serve solo a evitare una materia."),
             ("Le lacune si recuperano", "Le lacune accumulate negli anni (spesso in matematica) non dicono nulla sulle capacità di ragionamento. Si recuperano un passo alla volta, con metodi concreti e multisensoriali, tutor che conoscono l'ADHD, corsi estivi di raccordo e strumenti compensativi previsti dal PDP (formulari, calcolatrice, tempi aggiuntivi, verifiche programmate)."),
         ]),
    dict(n=5, file="libro5.txt", title="Non sono diversa, sono neurodivergente!", cover_lines=["Non sono diversa,", "sono", "neurodivergente!"], tsize=34,
         subtitle="Noemi e i cinque anni delle superiori", age="Dai 13 anni", palette=("#14B8A6", "#FFB86B", "#0F8F84", "#FFE14D"),
         accent="#0F8F84", font=11.2, lh=1.65, out="5 - Non sono diversa, sono neurodivergente",
         dedica="A chi corre con lo zaino pieno di sassi<br>e pensa di essere più lento.<br><br>Non sei più lento.<br>Stai diventando più forte.",
         back="Noemi ha scelto la scuola dei suoi sogni: Meccatronica. Ma il primo anno è un muro. Quattro in matematica, pomeriggi in cui la testa non sta ferma, e una domanda che non la lascia dormire: e se avessi sbagliato tutto? Con la terapia rivista dalla dottoressa Greta, due amiche fantastiche, una prof che trasforma i muri in scale e una famiglia che non la lascia mai sola, Noemi affronta cinque anni di fatica, debiti estivi, gare di robotica e pomeriggi a scuola. Fino al diploma. E fino alla scoperta più importante: non è mai stata diversa. È neurodivergente. Il suo cervello funziona in un altro modo. Ma funziona.",
         grandi=[
             ("Il primo anno è il più difficile", "Il passaggio alle superiori porta giornate più lunghe, più materie, ritmi più veloci e professori nuovi che ancora non conoscono il ragazzo. Per uno studente con ADHD è normale che i primi mesi siano faticosi: non è di per sé il segno di una scelta sbagliata. Conviene darsi un tempo, osservare con il ragazzo cosa funziona e cosa no, e parlarne presto con il coordinatore di classe. Se dopo un periodo ragionevole l'indirizzo non è quello giusto, nel biennio sono previsti passaggi tra percorsi diversi."),
             ("Il PDP alle superiori", "Ogni nuova scuola predispone il proprio Piano Didattico Personalizzato, di norma entro il primo trimestre, e lo aggiorna ogni anno. Alle superiori è prezioso che lo studente partecipi alla stesura: conosce meglio di chiunque i propri bisogni. Misure tipiche per l'ADHD sono le verifiche e le interrogazioni programmate, l'uso di formulari e calcolatrice, tempi aggiuntivi o prove ridotte nella quantità ma non negli obiettivi, e la valutazione del ragionamento oltre che del risultato. Se un docente non applica il piano, è utile parlarne con lui e con il coordinatore o il referente per l'inclusione."),
             ("La terapia farmacologica cresce con il ragazzo", "Quando cambiano età, peso, orari e impegni, lo specialista può rivedere la terapia: è una parte normale del percorso, sempre decisa dal medico insieme alla famiglia, con i controlli periodici previsti. Il farmaco aiuta attenzione e autoregolazione, ma non insegna i contenuti e non sostituisce il metodo di studio: funziona meglio dentro un progetto che comprende scuola, famiglia e, quando serve, un supporto psicologico o educativo."),
             ("Recuperare si può", "Sportelli didattici, corsi di recupero, tutoraggio tra pari, attività pomeridiane e laboratori sono risorse preziose, spesso poco usate. La sospensione del giudizio (il cosiddetto debito) non è una bocciatura: è un'occasione per colmare una lacuna con un obiettivo preciso e una scadenza. Ai ragazzi con ADHD aiutano gli obiettivi piccoli e visibili, il calendario con i progressi segnati, lo studio in compagnia e, soprattutto, il vedere la materia applicata a qualcosa che li appassiona."),
             ("Neurodiversità e neurodivergenza", "Il termine neurodiversità indica la naturale varietà dei cervelli umani. Si dice neurodivergente una persona il cui funzionamento si discosta da quello della maggioranza, come nell'ADHD, nell'autismo, nei disturbi specifici dell'apprendimento o nella plusdotazione. Non è una diagnosi ma un modo di guardare: riconosce le difficoltà reali e il bisogno di supporti, senza ridurre la persona a un difetto. Le parole con cui un ragazzo sente descrivere il proprio cervello diventano, col tempo, le parole con cui descrive sé stesso."),
             ("Dopo il diploma", "Le università italiane hanno servizi dedicati agli studenti con disabilità e con DSA, e molti atenei accolgono anche studenti con ADHD, con strumenti e misure concordate. Vale la pena contattarli prima dell'iscrizione, portando la documentazione aggiornata. Anche gli ITS Academy, percorsi post-diploma molto pratici e legati alle aziende, possono essere un'ottima strada per chi impara facendo."),
         ]),
]


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t


def parse(text):
    chapters = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"(.+?)\s*\{ill=(\w+)\}", head.strip())
        chapters.append(dict(title=m.group(1).strip(), ill=m.group(2), body=body.strip()))
    return chapters


def body_html(body):
    out, first = [], True
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para:
            continue
        if para == "***":
            out.append('<div class="stacco">✦ ✦ ✦</div>')
            continue
        lines = para.split("\n")
        if all(l.startswith(">") for l in lines):
            out.append('<div class="nota">' + "".join("<p>%s</p>" % inline(l[1:].strip()) for l in lines) + "</div>")
            continue
        if para.startswith("*") and para.endswith("*") and len(lines) == 1 and para.count("*") == 2 and len(para) < 40:
            out.append('<p class="continua">%s</p>' % inline(para))
            continue
        text = "<br>".join(inline(l) for l in lines)
        if first and not text.startswith(("—", "<")):
            out.append('<p class="primo"><span class="cap">%s</span>%s</p>' % (text[0], text[1:]))
        else:
            out.append("<p>%s</p>" % text)
        first = False
    return "\n".join(out)


def font_faces():
    # istanze statiche dei font variabili: Chromium incorpora i font variabili come Type 3, che KDP può rifiutare
    f = ROOT / "fonts"
    faces = [f"@font-face {{ font-family: 'Patrick Hand'; src: url('file://{f}/PatrickHand.ttf'); }}",
             # ★ e ✦ da DejaVu Sans (ridotto a questi due simboli), così non si usano font di sistema
             f"@font-face {{ font-family: 'Simboli'; src: url('file://{f}/Simboli.ttf'); }}"]
    for fam, ws in (("Lexend", (330, 340, 600, 700)), ("Fredoka", (300, 400, 500, 600, 700))):
        for w in ws:
            faces.append(f"@font-face {{ font-family: '{fam}'; src: url('file://{f}/static/{fam}-{w}.ttf'); font-weight: {w}; }}")
    return "\n" + "\n".join(faces) + "\n"


def interior_html(b, chapters, page_nums=None):
    acc = b["accent"]
    toc = "".join(
        '<li><span class="n">%d</span><span class="t">%s</span><span class="d"></span><span class="p">%s</span></li>'
        % (i + 1, inline(c["title"]), page_nums[i] if page_nums else "")
        for i, c in enumerate(chapters))
    chaps = ""
    for i, c in enumerate(chapters):
        img = ROOT / "immagini" / ("l%d_cap%02d.jpg" % (b["n"], i + 1))
        chaps += ('<section class="cap-sez"><div class="vign"><img src="file://%s"></div><div class="num">Capitolo %d</div>'
                  '<h2>%s</h2>%s</section>') % (img, i + 1, inline(c["title"]), body_html(c["body"]))
    grandi = "".join("<h3>%s</h3><p>%s</p>" % (inline(t), inline(p)) for t, p in b["grandi"])
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>
{font_faces()}
@page {{ size: 148mm 210mm; margin: 17mm 16mm 19mm 16mm; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font-synthesis: none; font-family: 'Lexend', 'Simboli', sans-serif; font-weight: 330; font-size: {b['font']}pt; line-height: {b['lh']};
       color: #2E2438; hyphens: auto; -webkit-hyphens: auto; }}
p {{ margin: 0 0 .55em; text-align: left; orphans: 2; widows: 2; }}
em {{ font-style: italic; }}
.frontespizio {{ height: 174mm; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; page-break-after: always; }}
.frontespizio .serie {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; letter-spacing: .18em; font-size: 9pt; color: {acc}; text-transform: uppercase; }}
.frontespizio h1 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 30pt; line-height: 1.1; margin: 8mm 0 4mm; color: #3B2A4A; }}
.frontespizio .sub {{ font-family: 'Fredoka', 'Simboli'; font-weight: 400; font-size: 13pt; color: #6B5B7B; }}
.frontespizio .aut {{ margin-top: 10mm; font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 14pt; color: #3B2A4A; }}
.frontespizio .eta {{ margin-top: 16mm; font-family: 'Fredoka', 'Simboli'; font-size: 10pt; color: #fff; background: {acc}; padding: 2mm 6mm; border-radius: 20mm; }}
.dedica {{ height: 174mm; display: flex; align-items: center; justify-content: center; text-align: center; font-family: 'Patrick Hand', 'Simboli'; font-size: 15pt; line-height: 1.5; color: #5A4A6A; page-break-after: always; }}
.indice {{ page-break-after: always; }}
.indice h2 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 22pt; color: {acc}; margin: 6mm 0 8mm; }}
.indice ol {{ list-style: none; padding: 0; margin: 0; }}
.indice li {{ display: flex; align-items: baseline; margin-bottom: 4.2mm; font-size: 11pt; }}
.indice .n {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; color: #fff; background: {acc}; width: 7mm; height: 7mm; border-radius: 50%;
              display: inline-flex; align-items: center; justify-content: center; font-size: 9pt; margin-right: 3mm; flex: none; }}
.indice .t {{ font-family: 'Fredoka', 'Simboli'; font-weight: 500; }}
.indice .d {{ flex: 1; border-bottom: 1.5px dotted #C8BED3; margin: 0 2mm; transform: translateY(-1mm); }}
.indice .p {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; color: #6B5B7B; }}
.cap-sez {{ page-break-before: always; }}
.vign {{ margin: 0 0 4mm; }}
.vign img {{ display: block; width: 100%; height: 62mm; object-fit: cover; border-radius: 4mm; box-shadow: 0 1.5mm 4mm rgba(59,42,74,.18); }}
.num {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 10pt; letter-spacing: .2em; text-transform: uppercase; color: {acc}; text-align: center; }}
h2 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 21pt; line-height: 1.15; text-align: center; color: #3B2A4A; margin: 1.5mm 0 7mm; }}
.primo .cap {{ float: left; font-family: 'Fredoka', 'Simboli'; font-weight: 700; font-size: 3.3em; line-height: .82; margin: .06em .08em 0 0; color: {acc}; }}
.stacco {{ text-align: center; color: {acc}; letter-spacing: .6em; margin: 1.1em 0 1.1em; font-size: 9pt; page-break-after: avoid; }}
.nota {{ font-family: 'Patrick Hand', 'Simboli'; font-size: 1.16em; line-height: 1.45; color: #3B2A4A; background: #FFF8DC;
         background-image: repeating-linear-gradient(transparent, transparent calc(1.45em - 1px), #E9DDB0 calc(1.45em - 1px), #E9DDB0 1.45em);
         border-left: 4px solid {acc}; border-radius: 2mm; padding: 2.5mm 4mm 2mm 5mm; margin: .9em 0 1em; transform: rotate(-.4deg); page-break-inside: avoid; }}
.nota p {{ margin: 0 0 .15em; }}
.continua {{ text-align: right; font-family: 'Fredoka', 'Simboli'; font-weight: 500; color: {acc}; margin-top: 1.5em; font-size: 1.1em; }}
.grandi {{ page-break-before: always; font-size: 10pt; line-height: 1.55; }}
.grandi h2 {{ text-align: left; color: {acc}; font-size: 19pt; margin-bottom: 2mm; }}
.grandi .intro {{ font-style: italic; color: #6B5B7B; margin-bottom: 5mm; }}
.grandi h3 {{ font-family: 'Fredoka', 'Simboli'; font-weight: 600; font-size: 12pt; color: #3B2A4A; margin: 4.5mm 0 1.2mm; }}
</style></head><body>
<div class="frontespizio"><div class="serie">Le storie di Noemi · {b['n']}</div><h1>{html.escape(b['title'])}</h1><div class="sub">{html.escape(b['subtitle'])}</div><div class="aut">{html.escape(AUTORE)}</div><div class="eta">{b['age']}</div></div>
<div class="dedica"><div>{b['dedica']}</div></div>
<div class="indice"><h2>Indice</h2><ol>{toc}<li><span class="n">★</span><span class="t">Per i grandi</span><span class="d"></span><span class="p">{page_nums[-1] if page_nums else ''}</span></li></ol></div>
{chaps}
<section class="grandi"><h2>Per i grandi</h2><p class="intro">Qualche parola per genitori, insegnanti ed educatori che leggono questa storia insieme ai ragazzi.</p>{grandi}</section>
</body></html>"""


# Amazon KDP: abbondanza 0,125" e riquadro codice a barre 2" x 1,2" a 0,25" dal dorso e dal bordo basso
BLEED = 3.175
BARCODE_W, BARCODE_H, BARCODE_GAP = 50.8, 30.48, 6.35
# spessore per pagina (mm) secondo il tipo di interni scelto su KDP (0,002347" e 0,002252" per pagina)
CARTE = {"colori premium": 0.0596, "colori standard": 0.0572}


def cover_html(b, back=False, bl=0.0, br=0.0, bt=0.0):
    """Copertina (o quarta) A5; bl/br/bt aggiungono abbondanza a sinistra, destra, sopra e sotto."""
    W, H = 148 + bl + br, 210 + 2 * bt
    head = f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><style>{font_faces()}
@page {{ size: {W}mm {H}mm; margin: 0; }} html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.in {{ position:absolute; left:{bl}mm; top:{bt}mm; width:148mm; height:210mm; }}"""
    if not back:
        img = ROOT / "immagini" / ("l%d_copertina.jpg" % b["n"])
        lines = "".join('<div>%s</div>' % html.escape(l) for l in b["cover_lines"])
        return head + f"""
.c {{ width:{W}mm; height:{H}mm; position:relative; overflow:hidden; background: url('file://{img}') center/cover no-repeat; }}
.top {{ position:absolute; top:0; left:0; right:0; height:{75 + bt}mm; background: linear-gradient(rgba(255,255,255,.55), rgba(255,255,255,0)); }}
.serie {{ position:absolute; top:9mm; left:0; right:0; text-align:center; }}
.serie span {{ font-family:'Fredoka', 'Simboli'; font-weight:600; font-size:8.5pt; letter-spacing:.2em; color:#fff; background:#3B2A4A; padding:1.6mm 4.5mm; border-radius:10mm; }}
.t {{ position:absolute; top:18mm; left:0; right:0; text-align:center; font-family:'Fredoka', 'Simboli'; font-weight:700; font-size:{b.get('tsize', 46)}pt; line-height:1.0;
      color:{b['palette'][3]}; -webkit-text-stroke: 3mm #3B2A4A; paint-order: stroke fill; letter-spacing:.01em; }}
.autf {{ position:absolute; bottom:18.5mm; left:0; right:0; text-align:center; }}
.autf span {{ font-family:'Fredoka', 'Simboli'; font-weight:500; font-size:8.5pt; letter-spacing:.06em; color:#3B2A4A; background:rgba(255,255,255,.75); padding:.8mm 3.2mm; border-radius:10mm; }}
.sub {{ position:absolute; bottom:9mm; left:0; right:0; text-align:center; }}
.sub span {{ font-family:'Fredoka', 'Simboli'; font-weight:500; font-size:11pt; color:#3B2A4A; background:rgba(255,255,255,.88); padding:2mm 5mm; border-radius:10mm; }}
</style></head><body><div class="c"><div class="top"></div><div class="in"><div class="serie"><span>LE STORIE DI NOEMI · {b['n']}</span></div>
<div class="t">{lines}</div><div class="autf"><span>{html.escape(AUTORE)}</span></div><div class="sub"><span>{html.escape(b['subtitle'])}</span></div></div></div></body></html>"""
    bg1, bg2, acc, _ = b["palette"]
    dots = ''.join('<span class="%s">%d</span>' % ('on' if i == b['n'] else '', i) for i in range(1, len(BOOKS) + 1))
    return head + f"""
.b {{ width:{W}mm; height:{H}mm; position:relative; background: linear-gradient({bg2}, {bg1}); }}
.lay {{ position:absolute; inset:0; padding: 26mm 18mm 46mm; box-sizing: border-box; display:flex; flex-direction:column; justify-content:space-between; }}
.card {{ background: rgba(255,255,255,.88); border-radius: 6mm; padding: 9mm 9mm; font-family: 'Lexend', 'Simboli'; font-weight: 340; font-size: 10.6pt; line-height: 1.58; color:#2E2438; }}
.card h3 {{ font-family:'Fredoka', 'Simboli'; font-weight:700; font-size: 17pt; margin: 0 0 4mm; color:#3B2A4A; }}
.autore {{ position:absolute; left:10mm; bottom:{BARCODE_GAP + 2}mm; font-family:'Fredoka', 'Simboli'; font-weight:500; font-size:9.5pt; letter-spacing:.05em; color:#3B2A4A; }}
.serie {{ font-family:'Fredoka', 'Simboli'; font-weight:600; color:#3B2A4A; text-align:center; font-size: 10pt; letter-spacing:.15em; }}
.serie span {{ display:inline-block; margin: 0 2mm; padding: 1.5mm 4mm; border-radius: 10mm; background: rgba(255,255,255,.6); }}
.serie span.on {{ background:#3B2A4A; color:#fff; }}
.barcode {{ position:absolute; right:{BARCODE_GAP}mm; bottom:{BARCODE_GAP}mm; width:{BARCODE_W}mm; height:{BARCODE_H}mm; background:#fff; }}
</style></head><body><div class="b"><div class="in"><div class="lay"><div class="card"><h3>{html.escape(b['title'])}</h3>{html.escape(b['back'])}</div>
<div class="serie">LE STORIE DI NOEMI<br><br>{dots}</div></div><div class="autore">{html.escape(AUTORE)}</div><div class="barcode"></div></div></div></body></html>"""


RENDER_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(process.argv[2]);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const j of jobs) {
    await page.goto('file://' + j.html, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    const opts = { path: j.pdf, preferCSSPageSize: true, printBackground: true };
    if (j.footer) {
      opts.displayHeaderFooter = true;
      opts.headerTemplate = '<span></span>';
      opts.footerTemplate = '<div style="width:100%;text-align:center;font-family:Helvetica,Arial;font-size:8px;color:#8A7C99;padding-bottom:4mm;"><span class="pageNumber"></span></div>';
    }
    await page.pdf(opts);
  }
  await browser.close();
})();
"""


def render(jobs):
    js = BUILD / "render.js"
    js.write_text(RENDER_JS)
    subprocess.run(["node", str(js), json.dumps(jobs)], check=True)


def find_pages(pdf, chapters):
    reader = PdfReader(str(pdf))
    texts = [p.extract_text() or "" for p in reader.pages]
    nums = []
    for i, _ in enumerate(chapters):
        pat = re.compile(r"CAPITOLO%d(?!\d)" % (i + 1))
        nums.append(next(k + 1 for k, t in enumerate(texts) if k > 2 and pat.search(re.sub(r"\s", "", t).upper())))
    nums.append(next(k + 1 for k, t in enumerate(texts) if "Per i grandi" in t and k > 2 and "Qualche parola" in t))
    return nums, len(reader.pages)


def two_up(src, dst):
    """A4 orizzontale con due pagine A5 affiancate, in ordine di lettura."""
    reader = PdfReader(str(src))
    w5, h5 = float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height)
    writer = PdfWriter()
    pages = list(reader.pages)
    for i in range(0, len(pages), 2):
        a4w, a4h = 841.89, 595.28
        ox, oy = (a4w - 2 * w5) / 2, (a4h - h5) / 2
        sheet = PageObject.create_blank_page(width=a4w, height=a4h)
        for k, pg in enumerate(pages[i:i + 2]):
            sheet.merge_transformed_page(pg, Transformation().translate(tx=ox + k * w5, ty=oy))
        writer.add_page(sheet)
    writer.compress_identical_objects()
    with open(dst, "wb") as f:
        writer.write(f)


MM = 72 / 25.4


def kdp(b, files, n_int):
    """File per Amazon KDP (A5 148x210): interni senza copertine e, per ogni tipo di carta,
    una copertina unica retro+dorso+fronte con abbondanza."""
    tag = "libro%d" % b["n"]
    pagine = n_int + (n_int % 2)
    bg1, bg2, _, _ = b["palette"]
    KDP.mkdir(exist_ok=True)
    fronte, retro = BUILD / f"{tag}_kf.pdf", BUILD / f"{tag}_kb.pdf"
    (BUILD / f"{tag}_kf.html").write_text(cover_html(b, br=BLEED, bt=BLEED), encoding="utf-8")
    (BUILD / f"{tag}_kb.html").write_text(cover_html(b, back=True, bl=BLEED, bt=BLEED), encoding="utf-8")
    jobs = [dict(html=str(BUILD / f"{tag}_kf.html"), pdf=str(fronte)), dict(html=str(BUILD / f"{tag}_kb.html"), pdf=str(retro))]
    dorsi = {}
    for i, (carta, spessore) in enumerate(CARTE.items()):
        dorso = round(pagine * spessore, 2)
        dorsi[carta] = (dorso, BUILD / f"{tag}_ks{i}.pdf")
        (BUILD / f"{tag}_ks{i}.html").write_text(f"""<!DOCTYPE html><html><head><style>@page {{ size: {dorso}mm {210 + 2 * BLEED}mm; margin:0; }}
html,body {{ margin:0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
div {{ width:{dorso}mm; height:{210 + 2 * BLEED}mm; background: linear-gradient({bg2}, {bg1}); }}</style></head><body><div></div></body></html>""", encoding="utf-8")
        jobs.append(dict(html=str(BUILD / f"{tag}_ks{i}.html"), pdf=str(dorsi[carta][1])))
    render(jobs)
    righe = []
    for carta, (dorso, spine_pdf) in dorsi.items():
        W, H = (2 * (148 + BLEED) + dorso) * MM, (210 + 2 * BLEED) * MM
        page = PageObject.create_blank_page(width=W, height=H)
        for pdf, x in ((retro, 0), (spine_pdf, 148 + BLEED), (fronte, 148 + BLEED + dorso)):
            page.merge_transformed_page(PdfReader(str(pdf)).pages[0], Transformation().translate(x * MM, 0))
        w = PdfWriter()
        w.add_page(page)
        w.add_metadata({"/Title": b["title"], "/Author": AUTORE})
        with open(KDP / (b["out"] + f" - copertina KDP ({carta}).pdf"), "wb") as f:
            w.write(f)
        righe.append(f"{carta}: dorso {dorso} mm, copertina {W / MM:.2f} x {H / MM:.2f} mm")
    w = PdfWriter()
    for pg in PdfReader(str(files["int.pdf"])).pages:
        w.add_page(pg)
    w.add_metadata({"/Title": b["title"], "/Author": AUTORE})
    w.compress_identical_objects()
    with open(KDP / (b["out"] + " - interni KDP.pdf"), "wb") as f:
        w.write(f)
    return pagine, righe


def build(b):
    chapters = parse((ROOT / "testi" / b["file"]).read_text(encoding="utf-8"))
    tag = "libro%d" % b["n"]
    files = {k: BUILD / f"{tag}_{k}" for k in ("int.html", "int.pdf", "cov.html", "cov.pdf", "back.html", "back.pdf")}
    files["int.html"].write_text(interior_html(b, chapters), encoding="utf-8")
    render([dict(html=str(files["int.html"]), pdf=str(files["int.pdf"]), footer=True)])
    nums, _ = find_pages(files["int.pdf"], chapters)
    # le pagine interne iniziano dopo la copertina: il numero stampato è quello interno
    files["int.html"].write_text(interior_html(b, chapters, nums), encoding="utf-8")
    files["cov.html"].write_text(cover_html(b), encoding="utf-8")
    files["back.html"].write_text(cover_html(b, back=True), encoding="utf-8")
    render([dict(html=str(files["int.html"]), pdf=str(files["int.pdf"]), footer=True),
            dict(html=str(files["cov.html"]), pdf=str(files["cov.pdf"])),
            dict(html=str(files["back.html"]), pdf=str(files["back.pdf"]))])
    nums2, n_int = find_pages(files["int.pdf"], chapters)
    assert nums2 == nums, (nums, nums2)
    w = PdfWriter()
    for part in ("cov.pdf", "int.pdf"):
        for p in PdfReader(str(files[part])).pages:
            w.add_page(p)
    if (n_int + 2) % 2:  # pagina bianca prima della quarta di copertina, così il totale è pari
        w.add_blank_page()
    for p in PdfReader(str(files["back.pdf"])).pages:
        w.add_page(p)
    w.add_metadata({"/Title": b["title"], "/Author": AUTORE, "/Subject": "Le storie di Noemi · %d" % b["n"]})
    w.compress_identical_objects()
    a5 = OUT / (b["out"] + " (A5 libro).pdf")
    with open(a5, "wb") as f:
        w.write(f)
    a4 = OUT / (b["out"] + " (stampa A4, 2 pagine per foglio).pdf")
    two_up(a5, a4)
    total = len(PdfReader(str(a5)).pages)
    print(f"{b['title']}: {total} pagine A5, {len(chapters)} capitoli, capitoli a pag. {nums}")
    pagine, righe = kdp(b, files, n_int)
    print(f"  KDP: {pagine} pagine interne; " + "; ".join(righe))
    return files["cov.pdf"]


if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:]] or [b["n"] for b in BOOKS]
    for b in BOOKS:
        if b["n"] in which:
            build(b)
