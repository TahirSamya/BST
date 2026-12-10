# Cahier de recette

Résultats des tests automatiques (`tests/test_recipe.py`) sur Odoo 20.0, base neuve.

| N° | Scénario | Résultat |
|---|---|---|
| T01 | Sous-domaine « Client X Test » / « client-x-test » | OK |
| T02 | Sous-domaine « admin » puis « -test » | OK |
| T03 | Doublon de sous-domaine (autre demandeur) | OK |
| T04 | Test de 45 jours | OK |
| T05 | Production sans durée | OK |
| T06 | Soumission et activité du responsable | OK |
| T07 | Modification d’une demande soumise (with_user) | OK |
| T08 | Demandeur : seulement ses demandes | OK |
| T09 | Approbation par un demandeur | OK |
| T10 | Refus sans puis avec motif | OK |
| T11 | Approbation, livraison, e-mail mis en file | OK |
| T12 | Approuver un brouillon | OK |
| T13 | Expiration = livraison + 30 jours | OK |
| T14 | Tâche planifiée lancée deux fois | OK |
| T15 | Instance expirée hier | OK |
| T16 | Prolongation de 15 jours | OK |
| T17 | Suppression puis réutilisation du sous-domaine | OK |
| T18 | Notes techniques illisibles par un demandeur | OK |
| T19 | Compteur « 3 Instances » (valeur testée) | OK |
| T20 | Fiche de livraison sans mot de passe | OK |
| T21 | Interface en français | À vérifier (traduction faite manuellement) |

## Choix RG-UI-01

Le motif du refus est un champ saisi avant le clic sur « Refuse » (pas d’assistant) : moins de code, motif visible dans le formulaire, obligation contrôlée côté serveur.
