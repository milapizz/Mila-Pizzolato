# Le storie di Noemi

Cinque libri per bambini e ragazzi (dalla prima elementare al diploma) sull'ADHD, raccontati da Noemi.

1. **...e se fosse ADHD?** – prima della diagnosi (prima–terza elementare)
2. **Ho l'ADHD, e adesso?** – la diagnosi, il PDP, la famiglia che impara a conoscerla (terza elementare–prima media)
3. **Ho l'ADHD! E allora?** – le cose belle, il confronto con i compagni, la scelta del farmaco (seconda–terza media)
4. **Plusdotata, io?** – l'orientamento, gli open day, la nuova certificazione (ADHD e plusdotazione) e la scelta della scuola superiore (terza media)
5. **Non sono diversa, sono neurodivergente!** – i cinque anni delle superiori, le difficoltà, le amiche, i prof, il recupero e il diploma

- `pdf/` – i libri pronti: formato A5 (libro) e versione per la stampa su A4 orizzontale con due pagine A5 affiancate
- `kdp/` – i file per pubblicare il cartaceo su Amazon KDP: per ogni libro gli interni (A5 senza copertine) e la copertina unica in due versioni, per carta a colori premium e a colori standard (retro + dorso + fronte, con 3,175 mm di abbondanza e il riquadro bianco per il codice a barre in basso a destra del retro)
- `kdp/... - Kindle.epub` e `kdp/... - copertina Kindle.jpg` – la versione eBook per Kindle (EPUB 3 a testo adattabile, controllato con EPUBCheck) e la sua copertina da caricare a parte
- `testi/` – il testo dei libri (`## Titolo {ill=...}` apre un capitolo, `***` è uno stacco, le righe con `>` sono le note scritte a mano da Noemi)
- `immagini/` – illustrazioni e copertine (stile cartone animato 3D, generate con Canva)
- `make_epub.py` – rigenera gli EPUB per Kindle (da lanciare dopo `build.py`): `NODE_PATH=$(npm root -g) python3 make_epub.py`
- `build.py` – rigenera i PDF: `NODE_PATH=$(npm root -g) python3 build.py` (serve Chromium/Playwright e `pypdf`)

Caratteri: Lexend (alta leggibilità), Fredoka e Patrick Hand – licenza SIL Open Font License. In `fonts/static/` ci sono istanze statiche di Lexend e Fredoka (i font variabili finirebbero nel PDF come Type 3); `fonts/Simboli.ttf` contiene solo ★ e ✦ presi da DejaVu Sans (licenza libera DejaVu).

## Pubblicare su Amazon KDP

- Formato: 14,8 x 21 cm (A5), carta bianca, interni senza abbondanza, copertina con abbondanza.
- Interni a colori: si carica la copertina della versione che corrisponde al tipo di interni scelto su KDP (premium o standard), perché la larghezza del dorso cambia (`CARTE` in `build.py`).
- Sotto le 80 pagine KDP non permette testo sul dorso, quindi il dorso è solo colorato.
- Il codice a barre lo aggiunge Amazon nel riquadro bianco (5,08 x 3,05 cm) se si usa l'ISBN gratuito di KDP.

## Pubblicare l'eBook Kindle

- Su KDP: + Crea → eBook Kindle. Manoscritto: il file `.epub`; copertina: "Carica un file di copertina che hai già pronto" con il `.jpg`.
- Dichiarare anche qui i contenuti generati con l'IA, come per il cartaceo.
- Il file pesa circa 2 MB: con la royalty del 70% Amazon trattiene un piccolo costo di consegna in base al peso.
