---
id: overview
title: CyTools_AudioLibrary
description: Organisez et recherchez vos collections de sons sans déplacer les originaux. Parcourez les dossiers, écoutez les formes d’onde, ajoutez vos tags et vos notes, puis utilisez des modèles audio compatibles pour la recherche sémantiqu
section: Guide
order: 0
previous:
next: installation#start
sourceRevision: b7a5d6af6ccc18a7
---

Organisez et recherchez vos collections de sons sans déplacer les originaux. Parcourez les dossiers, écoutez les formes d’onde, ajoutez vos tags et vos notes, puis utilisez des modèles audio compatibles pour la recherche sémantique.

## Premiers pas {#getting-started}

Suivez ce parcours avec un exemple court ou jetable avant de lancer un traitement important.

```steps
{"items": [{"title": "Indexer un petit dossier", "body": "Créez une bibliothèque et choisissez son dossier de cache. Ajoutez les dossiers audio à référencer, puis lancez l’analyse des fichiers.", "result": "Ses fichiers apparaissent dans la bibliothèque après l’analyse du dossier.", "troubleshooting": "Vérifiez que le dossier est activé et consultez l’état du scan."}, {"title": "Analyser la bibliothèque", "body": "Installez le moteur d’analyse et les modèles souhaités dans Installation. Sélectionnez les modèles et analysez la bibliothèque ; suivez la progression dans Analysis Queue.", "result": "La file d’analyse affiche les traitements des modèles sélectionnés.", "troubleshooting": "Consultez Installation si un modèle est absent ou nécessite une autorisation."}, {"title": "Trouver et réutiliser un son", "body": "Décrivez un son dans la recherche. Sélectionnez un résultat pour l’écouter, examiner le passage correspondant et modifier ses tags. Exportez un bundle pour copier une sélection ailleurs.", "result": "Vous pouvez écouter un résultat et l’ajouter à un lot exporté."}]}
```

```diagram
{"type": "flow", "title": "Premier parcours", "description": "Visualisez les étapes qui précèdent le premier résultat.", "nodes": [{"id": "step-1", "label": "Indexer un petit dossier", "x": 0, "y": 0}, {"id": "step-2", "label": "Analyser la bibliothèque", "x": 285, "y": 0}, {"id": "step-3", "label": "Trouver et réutiliser un son", "x": 570, "y": 0}], "edges": [{"from": "step-1", "to": "step-2"}, {"from": "step-2", "to": "step-3"}]}
```

[Lire le guide d’utilisation](doc:guide-lisez-moi).

## Choisir une rubrique {#topics}

- [Installation et modèles](doc:installation)
- [Réglages et configurations enregistrées](doc:settings)
- [Résoudre un problème](doc:troubleshooting)
- [Automatisation et API](doc:operations)
