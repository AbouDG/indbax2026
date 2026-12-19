"""Rôle 1. Lit les PDF du dossier documents/ et les découpe par article.
Lancer : python ingest.py"""
import json, re, sys
from pathlib import Path
import pypdfium2 as pdfium

sys.stdout.reconfigure(encoding="utf-8")
DOSSIER = Path(__file__).parent
SORTIE = DOSSIER / "data" / "articles.jsonl"

# « Article premier. - », « Article 2. - », « Art. 49. - », « Art.L.1.- »
# Code de la famille : « Article 2 Eléments du nom », « Article 82 (Abrogé…) », « Article 304’ Fin… »
# Un renvoi dans une phrase (« Article 12 du présent code ») est suivi d'une minuscule : ignoré.
DEBUT = re.compile(
    r"(?m)^[ \t]*((?:Article|ARTICLE|Art\.)\s*"
    r"([Pp]remier|1er|L\.?\s*\d+(?:\s*(?:bis|ter))?|\d+(?:\s*(?:bis|ter))?))"
    r"(?=\s*[.\-–—:(’']|\s+[A-ZÀ-ÖØ-Þ]|[ \t]*$)")
ENTETES = re.compile(
    r"(?im)^.*(?:JOURNAL OFFICIEL DE LA REPUBLIQUE|www\.droit-afrique|Code du travail\s+\d+/\d+|page\s+\d+/\d+).*$")
# Code de la famille : « Sénégalais » en haut de page, « CODE DE LA FAMILLE » + numéro en bas
# CGI 2025 : « SENEGAL – CGI annoté Janvier 2025 » + numéro en haut de page
BANDEAUX = re.compile(
    r"\A\s*(?:Sénégalais[ \t]*\n|SENEGAL\s*[–-]\s*CGI[^\n]*\n\s*\d+\s*\n)|CODE DE LA FAMILLE[ \t]*\n\s*\d+\s*\Z")


def nettoyer(t):
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    t = BANDEAUX.sub("", t)
    t = re.sub(r"[\ufffe\u00ad\x02]\s*", "", t)                    # césures de pdfium
    t = re.sub(r"([a-zàâçéèêëîïôûù])-\n([a-zàâçéèêëîïôûù])", r"\1\2", t)  # cé-\nsure
    return ENTETES.sub("", t)


def numero(brut):
    n = re.sub(r"\s+", " ", brut).strip()
    if n.lower() in ("premier", "1er"):
        return "1"
    return re.sub(r"^L\.?\s*", "L.", n)


def lire(chemin):
    pdf = pdfium.PdfDocument(str(chemin))
    texte, debuts_pages = "", []
    for page in pdf:
        debuts_pages.append(len(texte))
        texte += nettoyer(page.get_textpage().get_text_bounded()) + "\n"
    return texte, debuts_pages


def decouper(texte, debuts_pages, meta):
    trouves = list(DEBUT.finditer(texte))
    articles = []
    for i, m in enumerate(trouves):
        fin = trouves[i + 1].start() if i + 1 < len(trouves) else len(texte)
        page = sum(1 for d in debuts_pages if d <= m.start(1))
        articles.append({"titre": meta["titre"], "date": meta["date"], "statut": meta["statut"],
                         "fichier": meta["pdf"], "page": page, "article": numero(m.group(2)),
                         "texte": " ".join(texte[m.start(1):fin].split())})
    return articles


def controler(meta, texte, articles, nb_pages):
    print(f"\n{meta['titre']} : {nb_pages} pages, {len(articles)} articles")
    if len(texte.strip()) < 200 * nb_pages:
        print("  ATTENTION : presque pas de texte. C'est sans doute un scan, il faut un OCR.")
    nums = [int(re.search(r"\d+", a["article"]).group()) for a in articles]
    if nums:
        manquants = sorted(set(range(1, max(nums) + 1)) - set(nums))
        doubles = sorted({n for n in nums if nums.count(n) > 1})
        print(f"  Dernier numéro : {max(nums)} | manquants : {len(manquants)} {manquants[:15]}")
        print(f"  Numéros vus plusieurs fois : {len(doubles)} {doubles[:15]}")


def main():
    textes = json.loads((DOSSIER / "documents" / "textes.json").read_text(encoding="utf-8"))
    tous = []
    for meta in textes:
        chemin = DOSSIER / "documents" / meta["pdf"]
        if not chemin.exists():
            print(f"\nABSENT : documents/{meta['pdf']}")
            continue
        texte, pages = lire(chemin)
        articles = decouper(texte, pages, meta)
        controler(meta, texte, articles, len(pages))
        tous += articles
    if not tous:
        sys.exit("\nAucun article trouvé. Vérifie les noms des PDF dans documents/textes.json.")
    SORTIE.parent.mkdir(exist_ok=True)
    with open(SORTIE, "w", encoding="utf-8") as f:
        for a in tous:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    print(f"\nOK : {len(tous)} articles dans data/articles.jsonl")


if __name__ == "__main__":
    main()
