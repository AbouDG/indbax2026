# Plan d'exécution du MVP

**MVP** : une question écrite donne une réponse juste, avec ses articles et leur page.
Le code est déjà écrit. Votre travail : mettre les vrais textes, vérifier, corriger, présenter.

| Étape | Qui | Terminé quand |
|---|---|---|
| 0. Installer | Tous | `pip install` finit sans erreur |
| 1. Mettre les PDF | Rôle 1 | Les 2 PDF sont dans `documents/` |
| 2. Découper | Rôle 1 | Environ 462 articles pour 2026, 5 articles relus |
| 3. Chercher | Rôle 2 | Une question sur le CDD ramène des articles sur le CDD |
| 4. Brancher le GPU et répondre | Rôle 3 | Réponse avec article cité, refus du hors sujet |
| 5. Afficher | Rôle 4 | **MVP : la page de chat marche** |
| 6. Tester | Rôle 5 | Score noté, réponses relues |
| 7. Faire la vidéo | Tous | Vidéo enregistrée, plus aucun changement de code |
| 8. Envoyer | Rôle 5 | Confirmation reçue |

Pendant les étapes 1 à 3, le rôle 5 complète `tests/questions.json` en lisant les lois,
et le rôle 3 teste la connexion au GPU (étape 4).

## 0. Installer (PowerShell, dans le dossier du projet)

```powershell
py -3.12 -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

`(venv)` doit apparaître au début de la ligne. À refaire dans chaque nouvelle fenêtre :
`.\venv\Scripts\Activate.ps1`

## 1. Mettre les PDF

La sélection des organisateurs passe en premier. Sinon :

| À télécharger | Nom exact dans `documents/` |
|---|---|
| https://www.vie-publique.sn/docs/56984d14-34a4-459e-8820-dbca07d9393c/JO-7931-du-17-septembre-2026.pdf | `code_travail_2026.pdf` |
| https://webapps.ilo.org/dyn/travail/docs/839/Code%20du%20travail.pdf | `code_travail_1997.pdf` |

Pour un autre texte : ajouter le PDF, puis une ligne dans `documents/textes.json`
(titre, date, et statut `en vigueur` ou `abrogé`).

## 2. Découper par article

```powershell
python ingest.py
```

- Environ 462 articles pour 2026, peu de numéros manquants : on continue.
- « presque pas de texte » : le PDF est un scan. Prendre une autre version.
- Beaucoup de manquants : demander à Claude Code `/ingestion-textes`.

Ouvrir `data/articles.jsonl` et relire 5 articles, surtout ceux de la démo.

## 3. Chercher

```powershell
python rag.py "Quelles sont les règles du CDD ?"
```

Le premier lancement télécharge un modèle d'environ 220 Mo, puis calcule les vecteurs.
Ensuite, le résultat est gardé dans `data/`. **Faites-le sur un seul PC, puis copiez le
dossier `data/`** sur les autres.

## 4. Brancher le GPU et répondre

Le GPU du bootcamp est déjà en ligne. Dans PowerShell :

```powershell
$env:LLM_URL="https://3rnworg2ulu8jq-8000.proxy.runpod.net/v1"
$env:LLM_KEY="LA_CLE_AFFICHEE_A_L_ECRAN"
(Invoke-RestMethod "$env:LLM_URL/models" -Headers @{Authorization="Bearer $env:LLM_KEY"}).data.id
```

La dernière ligne affiche le nom du modèle. Le recopier exactement :

```powershell
$env:LLM_MODEL="NOM_AFFICHE"
$env:MAX_CONTEXTE="25000"
```

Ces réglages valent pour cette fenêtre seulement : `agent.py`, `app.py` et `evaluer.py` se lancent
dans la même. Ne pas écrire la clé dans un fichier envoyé sur Git.

Puis tester :

```powershell
python agent.py "Quelles sont les règles du CDD ?"
python agent.py "Quelle est la recette du thiéboudienne ?"
```

La deuxième doit répondre : « Je ne trouve pas cette information dans les textes fournis. »

## 5. Afficher : le MVP

```powershell
python app.py
```

À lancer dans la fenêtre de l'étape 4. Ouvrir http://localhost:7860. Si ça marche, enregistrer tout de suite cette version :

```powershell
git init; git add .; git commit -m "MVP qui marche"
```

**Filmez 30 secondes maintenant** : c'est votre secours si quelque chose casse ensuite.

## 6. Tester

```powershell
python evaluer.py
python evaluer.py --llm
```

- RATÉ sur la recherche : rôles 1 et 2.
- Bon article, mauvaise réponse : rôle 3, dans `REGLES` de `agent.py`.

**Secours si le GPU tombe** : Llama sur le PC.

```powershell
ollama pull llama3.2:3b
Remove-Item Env:LLM_URL, Env:LLM_KEY, Env:LLM_MODEL, Env:MAX_CONTEXTE
python app.py
```

## 7. La vidéo

1. Le problème, en une phrase : la loi change et peu de gens savent quel texte s'applique.
2. Une question sur le Code de 2026. Montrer l'article et la page, puis ouvrir le PDF.
3. La comparaison du CDD entre 1997 et 2026.
4. La question hors sujet : l'assistant refuse d'inventer.
5. La suite : la voix, le wolof, d'autres codes.

Relire dans le PDF chaque réponse montrée dans la vidéo.

## 8. Envoyer

Envoyer la vidéo et le projet selon les consignes, puis vérifier la confirmation.

## Si ça bloque

| Problème | Solution |
|---|---|
| `python` introuvable | Utiliser `py -3.12` |
| « Le modèle ne répond pas » | Refaire l'étape 4 dans la même fenêtre |
| Erreur 401 | La clé est fausse ou absente : vérifier `$env:LLM_KEY` |
| Erreur 404 | Le nom du modèle ou l'adresse est mal recopié |
| Réponse très lente avec Llama | `$env:LLM_MODEL="llama3.2:1b"` après `ollama pull llama3.2:1b` |
| Modèle de vecteurs impossible à télécharger | Partage de connexion d'un téléphone, une seule fois |
| Port 7860 occupé | Fermer l'ancienne fenêtre `app.py` |

## Bonus, seulement si le MVP marche

`mcp_server.py` présente déjà la recherche comme un outil MCP, comme dans la démo du formateur.
Il faut `pip install "mcp<2"`. L'application ne l'utilise pas encore : ne dites pas au jury
que Glimmer appelle l'outil tout seul si ce n'est pas branché.
