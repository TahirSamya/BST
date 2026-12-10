# bsw_instance_request

Module Odoo 20 de Blackswan Technology pour **demander, approuver, livrer et suivre les instances Odoo** (développement, test, recette, démonstration, formation, production).

Avant ce module, les demandes arrivaient par message ou par appel, et personne ne savait quelles instances existaient, pour qui, avec quelle version, ni quand on pouvait les supprimer. Le module centralise la demande, la validation par le tech lead, la livraison et l'inventaire des instances, avec gestion de l'expiration.

| Élément | Valeur |
|---|---|
| Version Odoo | 20 |
| Nom technique | `bsw_instance_request` |
| Nom affiché | Instance Requests |
| Version du module | `20.0.1.0.0` |
| Licence | LGPL-3 |
| Dépendance | `mail` |
| Langues | Anglais (code) + français (`i18n/fr.po`) |

> **Règles fixes** : Odoo ne crée pas l'instance lui-même (l'équipe technique la crée à la main sur le serveur, puis la livre dans Odoo) et **aucun mot de passe n'est stocké** dans le module.

---

## Fonctionnalités

| N° | Objectif (spécification) | Où dans le module |
|---|---|---|
| O1 | Faire une demande dans un formulaire clair | Menu *Instances > My requests* |
| O2 | La faire approuver par le tech lead | Boutons *Approve* / *Refuse* + activité « Approve instance request » |
| O3 | Livrer l'instance (la demande crée la fiche) | Bouton *Deliver* + e-mail « Your instance is ready » |
| O4 | Tenir l'inventaire des instances | Menu *Instances > Instances*, bouton « Instances » sur la fiche client |
| O5 | Gérer l'expiration | Tâche planifiée quotidienne, assistant *Extend*, bouton *Mark as deleted* |

Autres éléments livrés : fiche de livraison PDF, écran de paramètres, traduction française, tests automatiques du cahier de recette, guide utilisateur.

---

## Installation

Le dossier du module doit se trouver dans un répertoire déclaré dans `addons_path` (fichier `odoo.conf`).

```bash
cd ~/src/odoo20/odoo-server
source ~/src/odoo20/.venv/bin/activate

# Première installation
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev -i bsw_instance_request --stop-after-init

# Mise à jour après une modification du code
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev -u bsw_instance_request --stop-after-init

# Lancer le serveur
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev
```

Après l'installation, l'administrateur est automatiquement **Responsable**. Les autres utilisateurs reçoivent leur rôle depuis leur fiche (*Paramètres > Utilisateurs*, liste déroulante « Instances »).

Le fichier `odoo.conf` contient le mot de passe de la base : il n'est pas versionné (voir `.gitignore`).

---

## Rôles et droits

| Rôle | Groupe | Hérite de | Qui |
|---|---|---|---|
| Demandeur | `group_instance_user` | `base.group_user` | Consultants, chefs de projet |
| Responsable | `group_instance_manager` | Demandeur | Tech lead, équipe technique, directeur |

| Objet | Demandeur | Responsable |
|---|---|---|
| Demande (`instance.request`) | créer / lire / modifier **ses** demandes | tout, sur toutes |
| Instance (`instance.instance`) | lecture | tout |
| Version d'Odoo | lecture | tout |
| Assistant de prolongation | — | tout |

Contrôles faits **côté serveur** (pas seulement dans les vues) :

- un demandeur ne modifie sa demande qu'à l'état **Brouillon** (`write`, RG-SEC-02) et ne peut jamais écrire les champs pilotés par le workflow (`state`, `approver_id`, `instance_id`, `reference`) ;
- approuver, refuser, livrer, prolonger et supprimer sont réservés aux Responsables (`has_group` + `AccessError`, RG-SEC-03) ;
- le champ `technical_note` de l'instance n'est lisible que par les Responsables (`groups` sur le champ, RG-SEC-04), y compris par export.

---

## Cycle de vie d'une demande

```
Draft ──Submit──> Submitted ──Approve──> Approved ──Deliver──> Done
  │                   │
  │                   ├──Refuse (motif)──> Refused
  │                   └──Draft──> Draft   (retour en brouillon, ajout hors spécification)
  └──────Cancel──────────────────────────> Cancelled   (depuis Draft ou Submitted)
```

| Action | De | Vers | Qui |
|---|---|---|---|
| Submit | Draft | Submitted | Demandeur |
| Approve | Submitted | Approved | Responsable |
| Refuse | Submitted | Refused | Responsable (motif obligatoire) |
| Deliver | Approved | Done | Responsable |
| Cancel | Draft, Submitted | Cancelled | Demandeur ou Responsable |

Toute autre transition (par exemple approuver un brouillon) est refusée par la méthode commune `_check_state()` (RG-REQ-10).

À la **livraison**, le module crée la fiche `instance.instance` (nom de base = sous-domaine avec `_` à la place de `-`), relie la demande et l'instance, calcule la date d'expiration (livraison + durée, vide en production) et envoie au demandeur l'e-mail « Your instance is ready » avec l'URL.

## Cycle de vie d'une instance

```
Active ──(tâche planifiée, date dépassée)──> Expired
  ▲  │                                          │
  │  └──Extend──┐                               │
  └─────────────┴──────Extend───────────────────┘
Active / Expired ──Mark as deleted──> Deleted (fiche archivée)
```

Une instance supprimée est **archivée** : Odoo garde la fiche pour l'historique et son sous-domaine redevient disponible pour une nouvelle demande.

---

## Règles de gestion principales

| Réf. | Règle |
|---|---|
| RG-REQ-01 | Le sous-domaine est mis en minuscules et les espaces de début et de fin sont retirés. Il doit faire 3 à 40 caractères (lettres minuscules, chiffres, tirets), sans tiret au début ni à la fin. Un espace au milieu (« Client X Test ») est **refusé**, il faut saisir `client-x-test`. |
| RG-REQ-02 | Le sous-domaine est unique (demandes non refusées/annulées et instances non supprimées). Mots réservés : `www`, `mail`, `admin`, `odoo`, `api`. Le message d'erreur nomme la demande ou l'instance qui l'utilise. |
| RG-REQ-03 | Durée obligatoire hors production, au plus la durée maximale (30 jours par défaut). |
| RG-REQ-09 | Une demande soumise ne peut plus être supprimée. |
| RG-INS-01 | La date d'expiration ne peut pas précéder la date de livraison. |
| — | La date « Needed by » ne peut pas être passée au moment de la soumission. |
| — | L'e-mail de l'administrateur doit avoir un format valide. |
| — | Version au format `20.0` (une saisie `20` est enregistrée `20.0`). Une version archivée n'est plus proposée. |

Chaque règle est citée en commentaire dans le code qui l'implémente (ex. `# RG-REQ-02`).

---

## Paramètres

Menu *Instances > Configuration > Settings* (section « Instances » de l'écran Paramètres).

| Réglage | Paramètre système | Défaut |
|---|---|---|
| Suffixe de domaine | `bsw_instance_request.domain_suffix` | `.blackswan.ma` |
| Durée maximale (jours) | `bsw_instance_request.max_duration` | `30` |
| Rappel avant expiration (jours) | `bsw_instance_request.reminder_days` | `7` |

> Le menu *Settings* est réservé aux Responsables qui sont aussi administrateurs (`base.group_system`), car Odoo n'autorise l'enregistrement de `res.config.settings` qu'aux administrateurs.

---

## Automatisations

- **Tâche planifiée « Instances: expiry »** (quotidienne) : crée une seule fois l'activité « Extend or delete instance » pour le responsable d'une instance qui expire dans les N jours, puis passe à *Expired* les instances dont la date est dépassée (message dans le chatter). Chaque instance est traitée dans un *savepoint* : une erreur est journalisée sans bloquer les autres.
- **Assistant de prolongation** : nombre de jours (> 0 et ≤ durée maximale) et motif obligatoires ; la nouvelle date part de la date actuelle, ou d'aujourd'hui si elle est passée. L'instance repasse *Active*, le compteur de prolongations augmente et le rappel est réarmé.
- **E-mail de livraison** : modèle `mail.template` « Your instance is ready », modifiable dans l'interface.

## Fiche de livraison

Rapport PDF sur l'instance (menu Imprimer > *Delivery sheet*), avec la mise en page de la société : client, URL, environnement, version, édition, dates, modules demandés, rappel de l'invitation par e-mail et contact du support. **Aucun mot de passe.**

---

## Tests

Les scénarios T01 à T20 du cahier de recette sont automatisés dans `tests/test_recipe.py` (utilisateurs de test « Karim », demandeur, et « Sara », responsable). T21 (interface en français) se vérifie à la main.

```bash
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_test \
    -i bsw_instance_request --test-tags /bsw_instance_request --stop-after-init
```

Le résultat de chaque scénario est noté dans `doc/cahier_de_recette.md`.

---

## Structure du module

```
bsw_instance_request/
├── __manifest__.py
├── README.rst                         description du module (écran Applications)
├── models/
│   ├── instance_odoo_version.py       versions d'Odoo
│   ├── instance_request.py            demandes et workflow
│   ├── instance_instance.py           instances livrées, tâche planifiée
│   ├── res_partner.py                 bouton « Instances » sur la fiche société
│   └── res_config_settings.py         paramètres
├── wizard/
│   ├── instance_extend_wizard.py      assistant de prolongation
│   └── instance_extend_wizard_views.xml
├── security/
│   ├── security.xml                   catégorie, privilège et groupes
│   └── ir.access.csv                  droits d'accès
├── data/
│   ├── sequence.xml                   références IR/année/0001 et INS/année/0001
│   ├── version_data.xml               versions de départ (18.0, 19.0, 20.0)
│   ├── mail_template.xml              e-mail « Your instance is ready »
│   ├── activity_type.xml              types d'activité (approbation, expiration)
│   └── ir_cron.xml                    tâche planifiée « Instances: expiry »
├── views/                             listes, formulaires, kanban, recherche, menus, paramètres
├── report/
│   └── instance_delivery_report.xml   fiche de livraison PDF
├── i18n/
│   ├── bsw_instance_request.pot
│   └── fr.po
├── tests/
│   └── test_recipe.py                 cahier de recette automatisé
├── doc/
│   ├── cahier_de_recette.md
│   └── guide_utilisateur.pdf
└── static/description/icon.png
```

---

## Avancement par lot

| Lot | Contenu | Code | Dans Git |
|---|---|---|---|
| 1 | Modèles, versions, séquence, contraintes RG-REQ-01 à 03 | Fait | `main` |
| 2 | Vues et menus de la demande et des versions | Fait | `main` |
| 3 | Groupes, `ir.access.csv`, contrôles côté serveur | Fait | `main` |
| 4 | Workflow, livraison, modèle instance, fiche contact | Fait | `lot-4-workflow-instances` (dernières modifications non commitées) |
| 5 | Paramètres, assistant, tâche planifiée, e-mail | Fait | **Non commité** |
| 6 | Fiche de livraison, traduction, guide utilisateur | Fait | **Non commité** |

La spécification demande **une branche par lot, revue avant fusion**. Pour régulariser :

```bash
git switch lot-4-workflow-instances
git add bsw_instance_request/models bsw_instance_request/views bsw_instance_request/security \
        bsw_instance_request/__init__.py bsw_instance_request/__manifest__.py
git commit -m "Lot 4: finalize workflow and instances"

git switch -c lot-5-settings-wizard-cron
git add bsw_instance_request/wizard bsw_instance_request/data bsw_instance_request/models/res_config_settings.py \
        bsw_instance_request/views/res_config_settings_views.xml
git commit -m "Lot 5: settings, extend wizard, cron, e-mail"

git switch -c lot-6-report-i18n-doc
git add bsw_instance_request/report bsw_instance_request/i18n bsw_instance_request/doc \
        bsw_instance_request/tests README.md bsw_instance_request/README.rst
git commit -m "Lot 6: delivery sheet, French translation, user guide, tests"
```

(Le `__manifest__.py` référence déjà les fichiers des lots 5 et 6 : il faut les commiter avant de fusionner la branche du lot 4, sinon l'installation échoue.)

---

## Choix techniques

- **Motif du refus (RG-UI-01)** : saisi dans l'onglet *Refusal justification* avant le clic sur *Refuse*, plutôt que dans un assistant. Moins de code, motif visible dans le formulaire, obligation contrôlée côté serveur.
- **Retour en brouillon** : bouton *Draft* ajouté pour qu'un demandeur puisse corriger une demande soumise sans la recréer.
- **Référence des instances** (`INS/année/0001`) : ajout hors spécification pour identifier une instance indépendamment de son URL.
- **Unicité du nom de base** : index unique limité aux instances non supprimées, pour que le nom soit réutilisable après suppression.

## Hors périmètre de la V1

Portail client, liste des serveurs et capacité, gabarits, checklist de mise en service, webhook et API JSON-2, facturation par Abonnements. Ces évolutions sont décrites dans la spécification complète (V2).

## Auteur

Samya Tahir — stage chez Blackswan Technology.
