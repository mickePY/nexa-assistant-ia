# NEXA — Intelligent Administrative Assistant

Projet individuel de **EBANDA EZEMBE YVES AIME** — M2 Data & IA, NEXA Digital School.

> Application publique : non déployée à ce stade. Un compte Render et un dépôt Git sont nécessaires pour produire puis vérifier une URL publique réelle. Aucune URL n'est inventée.

## Démarrage en cinq minutes

Prérequis : Python **3.11 à 3.13** (le Docker fourni utilise Python 3.12), puis :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python ui.py
```

Ouvrir `http://127.0.0.1:7860`. L’application est une IA de démonstration utilisant exclusivement des données fictives. La sélection de profil simule les droits : ce n’est pas une authentification.

Tests :

```powershell
python test_projet.py
```

La dernière vérification a exécuté **28 tests avec succès**, sans clé API. Les diagnostics et réponses chiffrées sont déterministes ; Gemini est optionnel et n’est jamais nécessaire pour le parcours de démonstration.

## Secrets et IA distante

Copier `.env.example` vers `.env` seulement si Gemini doit être activé, puis définir `GEMINI_API_KEY`. Ne pas versionner ni mettre ce fichier dans le ZIP. Sans clé, le prototype reste en mode démonstration local et affiche un message contrôlé si le client distant est explicitement appelé.

## Architecture

- `ui.py` : interface Gradio, trois onglets et huit exemples.
- `agent.py` : routage à règles, refus, limite de cinq tours et sources.
- `tools.py` : SQL catalogué en lecture seule, RAG TF-IDF léger, calculs, brouillons.
- `security.py` : droits de profils avant les outils et protections d’injection.
- `data_quality.py` : contrôles de complétude, validité, cohérence, intégrité, temps et conflits.

La base est ouverte par SQLite avec `mode=ro`; les requêtes sont paramétrées et affichent au plus 20 lignes. Les brouillons ne sont jamais envoyés et aucune fonctionnalité n’écrit dans la base.

## Déploiement Render (à effectuer par le porteur)

1. Créer un dépôt Git privé/public sans `.env`, puis pousser ce dossier.
2. Dans Render, créer un **Blueprint** depuis le dépôt ou un Web Service Docker et sélectionner le plan Free.
3. Renseigner `GEMINI_API_KEY` dans les variables Render uniquement si nécessaire ; le mode déterministe marche sans secret.
4. Déployer, ouvrir l’URL `onrender.com`, choisir un profil, tester une question et le diagnostic qualité.

`render.yaml` et `Dockerfile` sont fournis. Le plan Free peut se mettre en veille après inactivité et ne convient pas à une production durable. La base est embarquée, non modifiée et recréée à chaque déploiement.

## Limites connues

- Pas d’authentification réelle : prévoir SSO, journalisation centralisée, HTTPS et étude RGPD avant toute donnée réelle.
- Les réponses libres restent volontairement limitées aux intentions couvertes et au RAG documentaire.
- La validation locale de Gradio n’a pas été possible sous Python 3.14 ; utiliser Python 3.12/3.13 ou Docker.

