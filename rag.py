"""Rôle 2. Retrouve les articles utiles : par le sens (FAISS) et par les mots (BM25).
Essayer : python rag.py "Quelle est la durée maximale d'un CDD ?" """
import hashlib, json, os, re, sys, unicodedata
from pathlib import Path
import faiss
import numpy as np
from rank_bm25 import BM25Okapi

DOSSIER = Path(__file__).parent
ARTICLES = DOSSIER / "data" / "articles.jsonl"
MODELE = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
TAILLE, RECOUVREMENT = 450, 80   # petits morceaux pour chercher, article entier pour répondre
VIDES = set("le la les un une des de du d l et ou a au aux en est ce que qui quel quelle quels quelles "
            "dans pour par sur avec son sa ses il elle on je mon ma mes se ne pas plus comment".split())


# Les lois écrivent les mots en entier : on ajoute le sens du sigle à la question.
SIGLES = {
    "cdd": "contrat de travail à durée déterminée",
    "cdi": "contrat de travail à durée indéterminée",
    "tva": "taxe sur la valeur ajoutée",
    "cgi": "code général des impôts",
}


def developper(question):
    return re.sub(r"\b(CDD|CDI|TVA|CGI)\b", lambda m: f"{m.group(0)} ({SIGLES[m.group(0).lower()]})", question, flags=re.I)


def mots(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [m for m in re.findall(r"[a-z0-9]+", t) if m not in VIDES]


def morceaux(t):
    pas = TAILLE - RECOUVREMENT
    return [t[i:i + TAILLE] for i in range(0, max(1, len(t) - RECOUVREMENT), pas)]


class Recherche:
    def __init__(self, encodeur=None):
        if not ARTICLES.exists():
            raise SystemExit("data/articles.jsonl absent : lance d'abord python ingest.py")
        brut = ARTICLES.read_text(encoding="utf-8")
        self.articles = [json.loads(l) for l in brut.splitlines() if l.strip()]
        self.parents, textes = [], []
        for i, a in enumerate(self.articles):
            for m in morceaux(a["texte"]):
                self.parents.append(i)
                textes.append(m)
        if encodeur is None:
            from fastembed import TextEmbedding
            modele = TextEmbedding(MODELE)
            encodeur = lambda liste: np.array(list(modele.embed(liste)), dtype="float32")
        self.encodeur = encodeur
        cle = hashlib.md5((MODELE + str(TAILLE) + str(RECOUVREMENT) + brut).encode()).hexdigest()[:10]
        cache = DOSSIER / "data" / f"vecteurs_{cle}.npy"
        if cache.exists():
            v = np.load(cache)
        else:
            print(f"Calcul de {len(textes)} vecteurs (une seule fois, patiente)...", flush=True)
            v = self._encoder(textes)
            np.save(cache, v)
        self.index = faiss.IndexFlatIP(v.shape[1])
        self.index.add(v)
        self.bm25 = BM25Okapi([mots(t) or ["vide"] for t in textes])

    def _encoder(self, liste):
        v = np.ascontiguousarray(self.encodeur(liste), dtype="float32")
        faiss.normalize_L2(v)
        return v

    def _classer(self, question):
        """Fusionne les deux classements : un article bien placé dans les deux gagne."""
        question = developper(question)
        _, ids = self.index.search(self._encoder([question]), len(self.parents))
        scores = self.bm25.get_scores(mots(question))
        par_mots = [j for j in np.argsort(-scores, kind="stable") if scores[j] > 0]
        points = {}
        for classement in (ids[0], par_mots):
            uniques = list(dict.fromkeys(self.parents[j] for j in classement))
            for rang, p in enumerate(uniques, 1):
                points[p] = points.get(p, 0) + 1 / (60 + rang)
        # « que dit l'article 49 ? » : le numéro demandé passe devant
        for n in re.findall(r"article\s+(?:L\.?\s*)?(\d+)", question, re.I):
            for i, a in enumerate(self.articles):
                if a["article"].replace("L.", "") == n:
                    points[i] = points.get(i, 0) + 1
        return sorted(points, key=points.get, reverse=True)

    def chercher(self, question, comparer=False, k=5):
        ordre = [self.articles[i] for i in self._classer(question)]
        vigueur = [a for a in ordre if a["statut"] == "en vigueur"]
        anciens = [a for a in ordre if a["statut"] != "en vigueur"]
        return vigueur[:3] + anciens[:3] if comparer else vigueur[:k]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    q = " ".join(sys.argv[1:]) or "Quelle est la durée maximale d'un CDD ?"
    for a in Recherche().chercher(q, comparer=True):
        print(f"\n[{a['statut']}] {a['titre']}, article {a['article']}, p. {a['page']}\n  {a['texte'][:220]}")
