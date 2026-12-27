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

## Edizione integrale con copertina rigida

`make_integrale.py` unisce i 5 libri in un unico volume, *Le storie di Noemi – Dalla prima elementare al diploma*:

```
NODE_PATH=$(npm root -g) python3 make_integrale.py
```

- I testi dei singoli libri non cambiano. I `RACCORDI` nello script riscrivono solo la fine di ogni libro e l'inizio del successivo, così la storia scorre senza «Continua...», «Fine.» e «Se avete letto...».
- La storia è divisa in 5 parti, ognuna con la sua illustrazione di copertina come apertura, e i capitoli sono numerati da 1 a 50. Le note «Per i grandi» stanno tutte alla fine.
- Il formato è 6 × 9 pollici (15,24 × 22,86 cm), perché l'A5 non è disponibile per la copertina rigida. Gli interni sono a colori premium, senza abbondanza.
- La copertina rigida ha 15 mm di risvolto, 10 mm di cerniera e un dorso pari a pagine × 0,0572 mm + 4,8 mm. Prima di caricarla, confronta le misure con il modello KDP.
- Crea anche il PDF da leggere o stampare in `pdf/`: `... (A5 libro).pdf`, con copertina, interni impaginati in A5 e quarta, e la versione A4 con due pagine per foglio.
- I file prodotti sono in `kdp/`: `Le storie di Noemi - edizione integrale - interni copertina rigida.pdf` e `... - copertina rigida.pdf`. I ritratti della copertina sono in `immagini/integrale/`.
- `make_integrale_epub.py`, da lanciare dopo `make_integrale.py`, crea l'eBook Kindle dell'edizione integrale: `kdp/... - Kindle.epub`, con indice diviso per parti. La copertina `... - copertina Kindle.jpg` è il fronte della copertina rigida, 1800 × 2700 px. Le immagini sono più leggere che nei libri singoli, per contenere la tariffa di consegna Kindle.

## Edizione romanzo (bianco e nero): "Il luna park nella mia testa"

`make_romanzo.py` crea la stessa storia integrale in versione romanzo, solo testo, per una copertina flessibile economica:

```
NODE_PATH=$(npm root -g) python3 make_romanzo.py
```

- Titolo: *Il luna park nella mia testa*, sottotitolo *La storia di Noemi, dalla prima elementare al diploma*.
- In tutti i formati del romanzo alcuni nomi sono quelli scelti dall'autrice (`NOMI_CELLULARE` in `make_romanzo.py`): la maestra Glenda, la mamma Mila, il papà Matteo, l'amica Elide, il gatto Pepe, l'agnellino Daisy. L'edizione integrale e i 5 libri restano con i nomi dei testi.
- Il testo e i raccordi sono quelli dell'edizione integrale. I dialoghi passano dalla lineetta ai caporali « », con la funzione `dialoghi()`.
- Prima della parte prima c'è la pagina "Prima di cominciare" (`PROLOGO` in `make_romanzo.py`): la Noemi diciottenne ritrova il quaderno segreto e lascia la parola alla bambina, così si capisce che la voce cresce con lei.
- La storia è divisa in 5 parti da 10 capitoli. Ogni parte si apre su una pagina destra con un disegno anime in bianco e nero di Noemi, da `immagini/romanzo/parteN.jpg`, e sotto la dedica del libro corrispondente. `immagini/romanzo/finale.jpg` (l'abbraccio del diploma) chiude la storia, prima di "Per i grandi". `foto_bn.py` non serve più: rilanciarlo sovrascriverebbe i disegni.
- Il formato è 5,5 × 8,5 pollici (13,97 × 21,59 cm), con interni in bianco e nero su carta crema, senza abbondanza e con margini a specchio. Il carattere è Caladea, in `fonts/caladea/`.
- Copertina: il disegno panoramico di Noemi che guarda il luna park (Nano Banana, `immagini/romanzo/copertina_originale.png`). `prepara_copertina()` lo sistema su retro, dorso e fronte (Noemi e la ruota sul fronte), allunga il cielo stellato verso l'alto per il titolo e lo ingrandisce per la stampa in `copertina.jpg`. Il file si rifà a ogni build, perché dipende dalla larghezza del dorso.
- I file prodotti sono in `kdp/`: `Il luna park nella mia testa - romanzo - interni KDP.pdf` e `... - copertina KDP.pdf`, quest'ultima con abbondanza e dorso di pagine × 0,0635 mm. In `pdf/` ci sono anche il PDF da leggere e la versione A4 con due pagine per foglio.
- Versione da leggere sul cellulare: `make_romanzo.py` crea anche `pdf/Il luna park nella mia testa - romanzo (per cellulare).pdf`, con pagine strette e lunghe come lo schermo di un telefono (7,2 × 14,8 cm) e la copertina davanti. È la versione per amici e parenti: il testo è allineato a sinistra e il nome dell'autrice è più piccolo. `make_romanzo_epub.py` ne crea anche l'eBook, `pdf/Il luna park nella mia testa - romanzo (eBook per amici e parenti).epub`.
- eBook Kindle: `python3 make_romanzo_epub.py`, dopo `make_romanzo.py`. Crea `kdp/Il luna park nella mia testa - romanzo - Kindle.epub` (testo adattabile, con i disegni delle parti, le dediche e il disegno finale) e la copertina `... - copertina Kindle.jpg`, ritagliata dal fronte della copertina stampata.
- Copertina rigida: con gli stessi interni, `make_romanzo.py` crea anche `kdp/Il luna park nella mia testa - romanzo - copertina rigida KDP.pdf`, con risvolti di 15 mm, cerniere di 10 mm e dorso di pagine × 0,0635 mm + 4,8 mm di cartone. Il disegno è `immagini/romanzo/copertina_rigida.jpg`. Le misure vanno confrontate con il modello KDP.

## I cinque libri per amici e parenti

`python3 make_amici.py` (dopo `build.py`) crea in `pdf/` i cinque libri illustrati in PDF, `N - titolo (per amici e parenti).pdf`, con copertina, interni A5 e quarta. Hanno i nomi del romanzo (`NOMI_CELLULARE` in `make_romanzo.py`), le omonimie tra i libri corrette (`RINOMINE` in `make_integrale.py`) e l'età giusta del nonno nel libro 5. I file per KDP e i PDF dei libri pubblicati restano con i nomi originali.
