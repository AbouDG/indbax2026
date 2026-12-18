# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Assistant juridique sénégalais (hackathon)

Objectif : une question écrite donne une réponse tirée des textes fournis, avec article et page.
Suivre PLAN.md, une étape à la fois. L'équipe est en L2 : expliquer simplement, en français.

## Commandes (PowerShell, `.\venv\Scripts\Activate.ps1` d'abord)
- Installer : `pip install -r requirements.txt` (venv créé avec `py -3.12 -m venv venv`)
- Découper les PDF : `python ingest.py` (affiche articles trouvés, manquants, doublons)
- Tester la recherche sur une question : `python rag.py "Quelles sont les règles du CDD ?"`
- Tester une réponse complète : `python agent.py "la question"`
- Lancer l'application : `python app.py`, puis http://localhost:7860
- Score de la recherche : `python evaluer.py` ; avec les réponses du LLM : `python evaluer.py --llm`

Il n'y a pas de pytest. Le test est `tests/questions.json`. Pour tester une seule question, lancer `rag.py` ou `agent.py` avec cette question.

## Fichiers
- `documents/textes.json` : la liste des PDF à lire. Pour chaque PDF : `pdf`, `titre`, `date` et `statut` (`en vigueur` ou `abrogé`). Un PDF absent de cette liste est ignoré.
- `ingest.py` : PDF vers `data/articles.jsonl`, un article par ligne (`titre`, `date`, `statut`, `fichier`, `page`, `article`, `texte`). La regex `DEBUT` repère le début des articles. Le numéro est normalisé : « premier » devient `1`, et `L.12` ou `49 bis` restent tels quels.
- `rag.py` : recherche par le sens (FAISS) et par les mots (BM25)
- `agent.py` : consigne, appel du LLM, contrôle des citations
- `app.py` : page Gradio
- `evaluer.py` : score sur `tests/questions.json`
- `mcp_server.py` : bonus, pas branché à l'application

## Comment une question devient une réponse
1. `rag.Recherche` lit `articles.jsonl` et coupe chaque article en morceaux de 450 caractères (`TAILLE`), qui se chevauchent de 80 (`RECOUVREMENT`). La recherche porte sur ces morceaux, mais le résultat est toujours l'article entier.
2. Les vecteurs (fastembed, modèle `EMBED_MODEL`) sont gardés dans `data/vecteurs_<md5>.npy`. Le premier lancement télécharge environ 220 Mo.
3. `_classer` fusionne les classements FAISS et BM25 par leur rang (1/(60+rang)). Si la question contient « article N », cet article passe devant.
4. `chercher` renvoie les `k=5` premiers articles « en vigueur ». Avec `comparer`, il renvoie 3 articles en vigueur et 3 abrogés. Dans `agent.py`, `veut_comparer` active `comparer` tout seul quand la question contient « avant », « 1997 », « changé »…
5. `agent.repondre` envoie les articles (coupés à `MAX_CONTEXTE` caractères au total) avec `REGLES` à un serveur compatible OpenAI. `citations_inconnues` crée l'alerte si la réponse cite un article qui n'est pas dans les extraits.

## Réglages (variables d'environnement, à poser dans la même fenêtre PowerShell)
`LLM_URL` (par défaut Ollama `http://localhost:11434/v1`), `LLM_KEY`, `LLM_MODEL` (par défaut `llama3.2:3b`), `MAX_CONTEXTE` (7000, ou 25000 avec Glimmer), `EMBED_MODEL`. Ne jamais écrire la clé dans un fichier ni l'afficher.
Sur ce PC, `LLM_URL`, `LLM_KEY`, `LLM_MODEL` (`muse-glimmer`) et `MAX_CONTEXTE` sont enregistrés dans les variables Windows de l'utilisateur. Chaque commande de Claude s'ouvre dans une nouvelle fenêtre : les recharger d'abord avec `foreach ($v in "LLM_KEY","LLM_URL","LLM_MODEL","MAX_CONTEXTE") { Set-Item "env:$v" ([Environment]::GetEnvironmentVariable($v,"User")) }`. Tester avec le GPU, pas avec Ollama.

## Pièges
- Le cache des vecteurs dépend du modèle, de `TAILLE`, de `RECOUVREMENT` et du contenu de `articles.jsonl` : un changement de l'un d'eux recalcule les vecteurs. Les anciens fichiers `data/vecteurs_*.npy` restent sur le disque et peuvent être supprimés.
- `evaluer.py --llm` compte un refus comme bon seulement si la réponse est exactement `REFUS`. Ne pas reformuler `REFUS` dans `agent.py` sans relancer l'évaluation.
- Les lois écrivent les mots en entier : `SIGLES` dans `rag.py` ajoute leur sens à la question (CDD, CDI). Ajouter un sigle là si une question en contient un.
- `evaluer.py` ne regarde pas le titre du texte : un « article 1 » du Code de la famille compte comme bon pour une question sur le Code du travail.
- `evaluer.py` compare `article` et `statut` mot pour mot avec `articles.jsonl` (`"1"`, pas `"premier"`). Les questions avec `article` vide sont sautées.
- Les scripts appellent `sys.stdout.reconfigure(encoding="utf-8")` pour que les accents s'affichent dans la console Windows. Garder cet appel dans tout nouveau script qui affiche du texte.
- Gradio 6.34 : `theme` et `css` se donnent à `demo.launch()`, pas à `gr.Blocks()`. Les polices doivent être des `gr.themes.Font(...)`, pas du texte (sinon plantage au lancement). Pas de `GoogleFont` : tout reste local.
- Le style de `app.py` vise aussi des classes internes du Chatbot de Gradio 6.34 (`.placeholder-content`, `.examples`, `button.example`, `.example-text`). Après une mise à jour de Gradio, vérifier l'accueil du chat (cartes d'exemples). L'avatar de l'assistant est `assets/assistant.svg`.
- La page sert les PDF de `documents/` (via `allowed_paths`) pour les liens « Ouvrir le PDF à la page N ». Pour tester la page sans navigateur : `gradio_client`, `Client("http://127.0.0.1:7860/").predict(question, [], False, api_name="/envoyer")`.
- `mcp_server.py` : stdout est réservé au protocole MCP, donc rien ne doit s'afficher sur stdout.

## Skills du projet (`.claude/skills/`)
`ingestion-textes` (découpage des PDF), `verifier-rag` (réponse fausse ou mal sourcée), `brancher-glimmer` (GPU ou Llama), `preparer-demo` (vidéo).

## Règles
- Le MVP d'abord : aucune nouvelle fonction avant que `python app.py` marche.
- Changer le minimum, puis relancer la commande de contrôle de l'étape.
- Ne jamais inventer un article, une date ou un statut. Les vérifier dans le PDF.
- Ne jamais modifier un test pour le faire passer.
- Ne pas retirer les sources, l'alerte de citation ni l'avertissement juridique.
- Tout tourne en local : pas d'API externe sans l'accord de l'équipe.
- PC : Windows, 12 Go de RAM. Utiliser PowerShell et l'environnement `venv`.
