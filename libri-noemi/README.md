# Le storie di Noemi

Cinque libri per bambini e ragazzi (dalla prima elementare al diploma) sull'ADHD, raccontati da Noemi.

1. **...e se fosse ADHD?** – prima della diagnosi (prima–terza elementare)
2. **Ho l'ADHD, e adesso?** – la diagnosi, il PDP, la famiglia che impara a conoscerla (terza elementare–prima media)
3. **Ho l'ADHD! E allora?** – le cose belle, il confronto con i compagni, la scelta del farmaco (seconda–terza media)
4. **Plusdotata, io?** – l'orientamento, gli open day, la nuova certificazione (ADHD e plusdotazione) e la scelta della scuola superiore (terza media)
5. **Non sono diversa, sono neurodivergente!** – i cinque anni delle superiori, le difficoltà, le amiche, i prof, il recupero e il diploma

- `pdf/` – i libri pronti: formato A5 (libro) e versione per la stampa su A4 orizzontale con due pagine A5 affiancate
- `testi/` – il testo dei libri (`## Titolo {ill=...}` apre un capitolo, `***` è uno stacco, le righe con `>` sono le note scritte a mano da Noemi)
- `immagini/` – illustrazioni e copertine (stile cartone animato 3D, generate con Canva)
- `build.py` – rigenera i PDF: `NODE_PATH=$(npm root -g) python3 build.py` (serve Chromium/Playwright e `pypdf`)

Caratteri: Lexend (alta leggibilità), Fredoka e Patrick Hand – licenza SIL Open Font License.
