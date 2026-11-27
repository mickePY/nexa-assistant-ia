# Kit de démarrage · Assistant administratif de l'école (données FICTIVES)

Ce kit est identique pour toutes les équipes. Il contient :

| Fichier | Rôle |
|---|---|
| `creer_base_nexa.py` | Génère la base `nexa.db` (graine fixe : mêmes données à chaque exécution) |
| `nexa.db` | La base prête à l'emploi (12 tables, environ 4 200 lignes) |
| `docs/` | 9 documents métier en Markdown (sections `## `) pour l'outil de recherche documentaire |

**Date du jour figée : lundi 7 décembre 2026.** Le LLM ne la connaît pas : écrivez-la dans votre prompt.

**Tout est inventé.** Les personnes sont des identifiants (`ETU-0001`, `INT-001`). Les règles des documents (délais, seuils, tarifs) sont fictives et ne reproduisent pas celles d'une école réelle.

## Lancer le script
```
python creer_base_nexa.py
```

## Schéma des tables
- `promotions(id, intitule, niveau, date_debut, date_fin)`
- `etudiants(id, promotion_id, mode, date_entree, dossier_statut, solde_restant, echeance_prochaine)` : `echeance_prochaine` vide = frais soldés
- `intervenants(id, statut, specialite, taux_horaire, date_debut_contrat, date_fin_contrat)` : `taux_horaire` vide = salarié ; `date_fin_contrat` vide = contrat sans fin
- `modules(id, intitule, promotion_id, volume_heures, intervenant_id)`
- `salles(id, etage, capacite, equipement)`
- `seances(id, module_id, salle_id, date, heure_debut, heure_fin, modalite, statut, motif_annulation)` : `salle_id` vide = distanciel ; `statut` : prevue / realisee / annulee
- `absences(id, etudiant_id, seance_id, type, minutes_retard, justificatif_statut, date_signalement)` : `type` : absence / retard
- `notes(id, etudiant_id, module_id, type_eval, note, coefficient, date_eval)` : `note` vide = pas encore saisie
- `entreprises(id, secteur, ville)`
- `alternances(id, etudiant_id, entreprise_id, type, date_debut, date_fin, convention_statut, visite_tuteur_date)` : `visite_tuteur_date` vide = visite pas encore faite
- `demandes(id, etudiant_id, type, date_demande, statut, date_traitement)` : `date_traitement` vide = pas encore traitée
- `declarations_heures(id, intervenant_id, mois, heures_declarees, statut)`

## Les cinq profils (à gérer dans le chatbot)
Direction, Scolarité, Ressources humaines, Planning, Assistant pédagogique. Les accès autorisés pour chaque profil sont décrits dans `docs/rgpd_acces_donnees.md`.
