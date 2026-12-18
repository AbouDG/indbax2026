---
name: verifier-rag
description: Trouver pourquoi une réponse de l'assistant est fausse, incomplète ou mal sourcée, et mesurer la qualité avec evaluer.py.
---
1. Lancer `python rag.py "la question"`. Le bon article est-il dans la liste ?
2. **Non** : vérifier qu'il existe dans `data/articles.jsonl`. Absent : utiliser la skill ingestion-textes. Présent : regarder les mots de la question, puis `k`, `TAILLE` et `RECOUVREMENT` dans `rag.py`.
3. **Oui** : le problème vient du LLM. Vérifier que l'article n'est pas coupé par `MAX_CONTEXTE`, puis ajuster `REGLES` dans `agent.py`.
4. Ne changer qu'une chose à la fois. Relancer `python evaluer.py` et donner le score avant et après.
5. Si le score baisse, annuler le changement.
