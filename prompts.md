# AI Prompts Documentation

## Project
Cloud-Based Facial Recognition Attendance Management System

## Purpose
This document records AI prompts used during infrastructure provisioning, application deployment, and OpenStack Swift object storage configuration.

## Prompt 001 — Terraform Infrastructure Provisioning

**Tool:** To be recorded

**Objective:** Provision cloud infrastructure on OpenStack DevStack using Terraform.

**Prompt:** To be added when used.

**Generated resources:** To be documented.

**Validation results:** To be documented.

---

## Prompt 002 — OpenStack Swift Object Storage

**Tool:** To be recorded

**Objective:** Create and configure Swift containers for student reference photos and classroom images using Terraform.

**Prompt:** To be added when used.

**Generated Terraform files:** To be documented.

**Validation results:** To be documented.

---

## Prompt 003 — Application Deployment

**Tool:** To be recorded

**Objective:** Deploy the microservices with Docker and Kubernetes on OpenStack DevStack.

**Prompt:** To be added when used.

**Deployment commands:** To be documented.

**Validation results:** To be documented.

---

## Prompt 004 — Choisir et tester le modèle de reconnaissance faciale

**Outil** — Codex

**Date** — 29 novembre 2026

**Objectif** — Comparer sur CPU Buffalo S, Buffalo L et YuNet + SFace à 320 et 640 px, puis documenter le choix pour la VM Azure DevStack.

**Prompt de lancement du benchmark local**

> 2. Relancer le benchmark en local
> Ce test sert à valider le code. Lance la commande indiquée dans le README de services/recognition/ (ou demande-la à Codex). Garde le tableau avec le temps, la RAM, les corrects / faux / manqués et le seuil.

**Extraits du prompt de mise à jour du README**

> Contexte : tâche « choisir et tester le modèle de reconnaissance faciale »
> (branche feature/face-model-benchmark). Les mesures sur la VM Azure sont faites.
> Ne lance PAS benchmark.py --update-readme (cela écraserait avec les chiffres du PC),
> ne touche pas à la VM, ne fais pas de git push.

> 2. Ajoute une section « Choix du modèle » : yunet_sface à 320 px. Raisons :
>    seule configuration à 10 corrects / 0 faux / 0 manqué, environ 73 ms par
>    photo et 193 Mio de RAM sur la VM, licences Apache 2.0 (SFace) et MIT
>    (YuNet) contre non commercial pour InsightFace. buffalo_l éliminé
>    (5 fois plus lent, moins précis). buffalo_s est le plan B.

Le prompt de développement initial et les prompts de création des données synthétiques figurent dans [le journal du service de reconnaissance](services/recognition/prompts.md). Le [README du service](services/recognition/README.md) conserve les résultats sur le poste de développement et intègre les mesures Azure fournies, le choix du modèle, ses limites et deux exemples avec galerie.

---

## Documentation Rules

- Record the exact prompts actually submitted to AI tools.
- Record important generated configurations and modifications.
- Explain how the generated code was validated.
- Never include passwords, API tokens, credentials, or private biometric data.
