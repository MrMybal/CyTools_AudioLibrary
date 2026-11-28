---
id: overview
title: CyTools_AudioLibrary
description: Organize and search local sound collections without moving the originals. Browse folders, listen to waveforms, add your own tags and notes, and use compatible audio models for semantic search.
section: Guide
order: 0
previous:
next: installation#start
revision: b7a5d6af6ccc18a7
---

Organize and search local sound collections without moving the originals. Browse folders, listen to waveforms, add your own tags and notes, and use compatible audio models for semantic search.

## Getting started {#getting-started}

Work through this sequence with a short or disposable example before running a large job.

```steps
{"items": [{"title": "Index a small folder", "body": "Create a library and choose its cache folder. Add the audio folders you want to reference, then scan the library.", "result": "Its files appear in the library after the scan.", "troubleshooting": "Confirm the folder is enabled and check its scan status."}, {"title": "Analyze the library", "body": "Install the analysis engine and the models you want in Installation. Select the models and analyze the library; follow progress in Analysis Queue.", "result": "Analysis Queue shows jobs for the selected models.", "troubleshooting": "Check Installation if a model is missing or needs access approval."}, {"title": "Find and reuse a sound", "body": "Describe a sound in the search bar. Select a result to listen, inspect its matching segment and edit tags. Export a bundle to copy a selection elsewhere.", "result": "A result can be auditioned and included in an exported bundle."}]}
```

```diagram
{"type": "flow", "title": "First workflow", "description": "See what comes before the first result.", "nodes": [{"id": "step-1", "label": "Index a small folder", "x": 0, "y": 0}, {"id": "step-2", "label": "Analyze the library", "x": 285, "y": 0}, {"id": "step-3", "label": "Find and reuse a sound", "x": 570, "y": 0}], "edges": [{"from": "step-1", "to": "step-2"}, {"from": "step-2", "to": "step-3"}]}
```

[Read the user guide](doc:guide-lisez-moi).

## Choose a topic {#topics}

- [Installation and models](doc:installation)
- [Settings and saved configurations](doc:settings)
- [Troubleshooting](doc:troubleshooting)
- [Automation and API](doc:operations)
