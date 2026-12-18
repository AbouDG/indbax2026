---
name: ingestion-textes
description: Ajouter un PDF de loi, ou corriger le découpage par article quand ingest.py trouve trop peu d'articles, des manquants ou un texte illisible.
---
1. Lancer `python ingest.py` et lire le nombre d'articles, les manquants et les doublons.
2. Presque pas de texte : c'est un scan. Chercher une autre version du PDF avant de proposer un OCR.
3. Articles manquants : afficher le texte brut autour de 3 numéros manquants, sans deviner le format.
4. Adapter `DEBUT` dans `ingest.py` le moins possible. Les formats connus sont `Article premier. -`, `Article 2. -`, `Art. 49. -` et `Art.L.1.-`. Ne pas prendre les renvois dans une phrase, comme « voir l'article 12 ».
5. Relancer et vérifier que les DEUX codes restent corrects.
6. Afficher 5 articles au hasard et demander à l'équipe de les comparer au PDF.

Nouveau texte : ajouter une ligne dans `documents/textes.json`. Le statut (`en vigueur` ou `abrogé`) vient d'une source officielle, jamais d'une supposition.
