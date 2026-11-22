---
id: installation
title: Installation and models
description: Prepare the runtime, engines and optional models.
section: Guide
order: 5
parent: overview
revision: 6b592e1919a79d68
---

## Start the application {#start}

Open `CyTools_AudioLibrary.exe` on Windows. If the private runtime is missing, follow the installation steps in [Features and installation](doc:guide-readme). Launchers and engine requirements differ by application; do not assume that a copied source folder is a portable installation.

## Engines and models {#models}

The library and waveform player can be used independently of an AI analysis. Semantic search requires the selected model’s analysis data. The analysis engine uses a private environment; each model keeps its own cache and licence conditions.

Read the licence and source shown for each component before downloading. When access is restricted, open the official model page, obtain access with your account and authenticate locally. Do not paste credentials into generation settings.

## Storage {#storage}

Keep application data and model weights separate from the application files. Check the selected installation folder and available disk space before starting a large download. Changing a download-cache setting does not move existing models.

## Shared models with CyModelHub {#shared-models}

Install [CyModelHub](https://github.com/MrMybal/CyModelHub) separately to share
models on this computer. At startup the application registers the persistent models
it detects. A compatible, verified model can be used at its existing location.
Open **Options → Shared models** to see the last synchronization, review errors
or refresh the catalogue. Existing models remain usable when the Hub is unavailable.

Through CLI/MCP, use `model_hub_sync_status` to read the report, `model_hub_sync`
to refresh and `model_hub_check` to check a model's availability and integrity.
