"""Rôle 5. Mesure la qualité. python evaluer.py (recherche) ou python evaluer.py --llm (réponses aussi)"""
import json, sys
from pathlib import Path
from rag import Recherche

sys.stdout.reconfigure(encoding="utf-8")
tests = json.loads((Path(__file__).parent / "tests" / "questions.json").read_text(encoding="utf-8"))
avec_llm = "--llm" in sys.argv
r, ok, total = Recherche(), 0, 0
for t in tests:
    if t.get("hors_sujet"):
        if avec_llm:
            from agent import REFUS, repondre
            bon = repondre(t["question"], r)["reponse"] == REFUS
            total += 1; ok += bon
            print("OK   " if bon else "RATÉ ", "[refus attendu]", t["question"])
        continue
    if not t.get("article"):
        continue
    trouves = r.chercher(t["question"], comparer=t["statut"] != "en vigueur")
    bon = any(a["article"] == t["article"] and a["statut"] == t["statut"] for a in trouves)
    total += 1; ok += bon
    print("OK   " if bon else "RATÉ ", f"[article {t['article']}]", t["question"], "->", [a["article"] for a in trouves])
    if avec_llm:
        from agent import repondre
        res = repondre(t["question"], r)
        print("      ", res["reponse"][:300].replace("\n", " "), "|", res["alerte"])
print(f"\nScore : {ok}/{total}")
