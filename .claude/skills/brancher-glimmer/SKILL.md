---
name: brancher-glimmer
description: Remplacer Llama local par Muse Glimmer sur le GPU du bootcamp, ou revenir à Llama si le GPU ne répond pas.
---
1. Suivre l'étape 4 de PLAN.md. L'adresse y est déjà.
2. L'équipe tape elle-même la clé dans `$env:LLM_KEY`. Ne jamais l'écrire dans un fichier ni l'afficher.
3. Lire le nom exact du modèle avec `/models`, puis définir `LLM_MODEL` et `MAX_CONTEXTE=25000`.
4. Erreur 401 : la clé. Erreur 404 : l'adresse ou le nom du modèle. Pas de réponse : demander aux mentors si le GPU tourne.
5. Lancer `python agent.py` avec une question juridique, puis une question hors sujet.
6. Lancer `python evaluer.py --llm`.
7. Pas réglé en 10 minutes : utiliser le secours Llama de l'étape 6.
