"""I cinque libri illustrati in PDF da mandare ad amici e parenti, con i nomi del romanzo.

Uso: python3 make_amici.py [numeri dei libri]   (dopo build.py, di cui usa grafica e funzioni)

Per ogni libro crea pdf/"N - titolo (per amici e parenti).pdf": copertina, interni A5 e quarta.
I nomi sono quelli di NOMI_CELLULARE in make_romanzo.py; si correggono anche le omonimie
tra i libri (RINOMINE di make_integrale.py) e l'età del nonno nel libro 5.
I file per KDP e i PDF dei libri pubblicati restano con i nomi originali.
"""
import re
import sys

from pypdf import PdfReader, PdfWriter

from build import BOOKS, BUILD, OUT, AUTORE, parse, interior_html, cover_html, render, find_pages
from make_integrale import RINOMINE, RACCORDI
from make_romanzo import NOMI_CELLULARE

# l'età del nonno nel libro 5 era sbagliata (nei libri 3 e 4 ha undici anni)
CORREZIONI = [r for r in RACCORDI if r[0] == 5 and "anni" in r[1]]


def testi_amici():
    testi = {b["n"]: (OUT.parent / "testi" / b["file"]).read_text(encoding="utf-8") for b in BOOKS}
    assert len(CORREZIONI) == 2
    for n, vecchio, nuovo in CORREZIONI:
        assert testi[n].count(vecchio) == 1, (n, vecchio[:60])
        testi[n] = testi[n].replace(vecchio, nuovo)
    for n, vecchio, nuovo, volte in RINOMINE:
        testi[n], quante = re.subn(r"\b%s\b" % vecchio, nuovo, testi[n])
        assert quante == volte, (n, vecchio, quante)
    for vecchio, nuovo, volte in NOMI_CELLULARE:
        quante = 0
        for n in testi:
            testi[n], k = re.subn(r"\b%s\b" % vecchio, nuovo, testi[n])
            quante += k
        assert quante == volte, (vecchio, quante)
    return {n: parse(t) for n, t in testi.items()}


def libro_amici(b, chapters):
    tag = "amici%d" % b["n"]
    f = {k: BUILD / f"{tag}_{k}" for k in ("int.html", "int.pdf", "cov.html", "cov.pdf", "back.html", "back.pdf")}
    f["int.html"].write_text(interior_html(b, chapters), encoding="utf-8")
    render([dict(html=str(f["int.html"]), pdf=str(f["int.pdf"]), footer=True)])
    nums, _ = find_pages(f["int.pdf"], chapters)
    f["int.html"].write_text(interior_html(b, chapters, nums), encoding="utf-8")
    f["cov.html"].write_text(cover_html(b), encoding="utf-8")
    f["back.html"].write_text(cover_html(b, back=True), encoding="utf-8")
    render([dict(html=str(f["int.html"]), pdf=str(f["int.pdf"]), footer=True),
            dict(html=str(f["cov.html"]), pdf=str(f["cov.pdf"])),
            dict(html=str(f["back.html"]), pdf=str(f["back.pdf"]))])
    nums2, n_int = find_pages(f["int.pdf"], chapters)
    assert nums2 == nums, (nums, nums2)
    w = PdfWriter()
    for part in ("cov.pdf", "int.pdf"):
        for p in PdfReader(str(f[part])).pages:
            w.add_page(p)
    if (n_int + 2) % 2:
        w.add_blank_page()
    for p in PdfReader(str(f["back.pdf"])).pages:
        w.add_page(p)
    w.add_metadata({"/Title": b["title"], "/Author": AUTORE, "/Subject": "Le storie di Noemi · %d" % b["n"]})
    w.compress_identical_objects()
    dst = OUT / (b["out"] + " (per amici e parenti).pdf")
    with open(dst, "wb") as fh:
        w.write(fh)
    print(f"{dst.name}: {len(w.pages)} pagine")


if __name__ == "__main__":
    which = [int(a) for a in sys.argv[1:]] or [b["n"] for b in BOOKS]
    testi = testi_amici()
    for b in BOOKS:
        if b["n"] in which:
            libro_amici(b, testi[b["n"]])
