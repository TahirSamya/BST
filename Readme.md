# bsw_instance_request

Module Odoo 20 pour **demander, approuver, livrer et suivre les instances Odoo** de Blackswan Technology (développement, test, démo, formation, production).

Avant, les demandes arrivaient par message ou par appel et personne ne savait quelles instances existaient, pour qui, avec quelle version, ni quand les supprimer. Ce module règle ce problème.

## Ce que fait le module

1. Un **demandeur** remplit une demande d'instance (client, version, sous-domaine, durée...).
2. Un **responsable** l'approuve ou la refuse (avec un motif).
3. À la **livraison**, la fiche de l'instance est créée automatiquement et un e-mail est envoyé au demandeur.
4. Toutes les instances sont dans un **inventaire** (URL, client, version, édition, environnement, date d'expiration).
5. Les instances temporaires ont une date d'expiration : on peut les prolonger ou les marquer comme supprimées.

> Odoo ne crée pas l'instance lui-même : l'équipe technique la crée sur le serveur, puis la livre dans Odoo. Aucun mot de passe n'est stocké.

## Installation

Le dossier du module doit être dans le `addons_path` du fichier `odoo.conf`.

```bash
cd ~/src/odoo20/odoo-server
source ~/src/odoo20/.venv/bin/activate

# première installation
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev -i bsw_instance_request --stop-after-init

# après une modification du code
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev -u bsw_instance_request --stop-after-init

# lancer Odoo
python odoo-bin -c ~/src/odoo20/projets/STAGE/odoo.conf -d bsw_dev
```

Le fichier `odoo.conf` contient le mot de passe de la base : il n'est pas versionné (voir `.gitignore`).

## Les deux rôles

| Rôle        | Groupe                       | Ce qu'il peut faire ;|
|------------ |----------------------------- |---------------------                                                 |
| Demandeur   | `group_instance_user`        | Créer et suivre **ses** demandes, voir les instances et les versions |
| Responsable | `group_instance_manager`     | Tout voir, approuver, refuser, livrer, supprimer, gérer les versions |

Deux contrôles côté serveur :

- Un demandeur ne peut modifier sa demande que tant qu'elle est en **Brouillon**.
- Seul un responsable peut approuver, refuser ou livrer (sinon `AccessError`).

La note technique d'une instance n'est visible que par les responsables.

## Cycle de vie d'une demande

```
Draft --Submit--> Submitted --Approve--> Approved --Deliver--> Done
                      |
                      +--Refuse--> Refused

Draft ou Submitted --Cancel--> Cancelled
```

| Action   | De                 | Vers      | Qui |
| -------- | ------------------ | --------- | ----- |
| Submit   | Draft              | Submitted | Demandeur |
| Approve  | Submitted          | Approved  | Responsable                     |
| Refuse   | Submitted          | Refused   | Responsable (motif obligatoire) |
| Deliver  | Approved           | Done      | Responsable                     |
| Cancel   | Draft, Submitted   | Cancelled | Demandeur ou responsable        |

Une instance passe de `Active` à `Expired` (date dépassée), puis à `Deleted` (bouton « Mark as deleted », elle est archivée).

## Règles importantes

- **Sous-domaine** : mis en minuscules, espaces remplacés par des tirets (`Client X Test` devient `client-x-test`). 3 à 40 caractères, lettres, chiffres et tirets seulement, pas de tiret au début ni à la fin.
- **Unicité** : un sous-domaine ne peut pas être réutilisé par une demande en cours ou une instance existante. Mots réservés : `www`, `mail`, `admin`, `odoo`, `api`.
- **Durée** : obligatoire hors production, 30 jours maximum.
- **Version** : toujours au format `16.0` (si on saisit `16`, elle est enregistrée `16.0`). Une version archivée n'est plus proposée ; pour l'utiliser de nouveau, on la désarchive.
- **Suppression** : une demande soumise ne peut plus être supprimée.
- **Transitions** : toute action non prévue est refusée (par exemple approuver un brouillon).

## Paramètres

Il n'y a pas d'écran Paramètres. Les valeurs sont définies dans le code (avec `ir.config_parameter`) :

| Paramètre                                | Valeur par défaut |
| -----------------------------------      | ----------------- |
| `bsw_instance_request.domain_suffix`     | `.blackswan.ma`   |
| `bsw_instance_request.max_duration`      |      `30`         |
| `bsw_instance_request.reminder_days`     |      `7`          |

## Structure du module

bsw_instance_request/
├── **manifest**.py
├── models/
│   ├── instance_odoo_version.py   versions d'Odoo
│   ├── instance_request.py        demandes et workflow
│   ├── instance_instance.py       instances livrées
│   └── res_partner.py             bouton « Instances » sur la fiche client
├── security/
│   ├── security.xml               groupes
│   └── ir.access.csv              droits d'accès
├── data/
│   ├── sequence.xml               référence IR/année/0001
│   ├── version_data.xml           versions de départ
│   └── mail_template.xml          e-mail « Your instance is ready »
└── views/                         vues et menus

## Avancement

| Lot | Contenu                                                         | État                                               |
|-----|-----------------------------------------------------------------|----------------------------------------------------|
| 1   | Modèles, champs, contraintes, données                           | Fait                                               |
| 2   | Vues et menus                                                   | Fait                                               |
| 3   | Sécurité                                                        | Fait, tests en cours                               |
| 4   | Workflow, livraison, instances, fiche client                    | Fait, tests en cours                               |
| 5   | Prolongation (assistant), tâche planifiée, e-mail               | E-mail fait ; assistant et tâche planifiée à faire |
| 6   | Fiche de livraison PDF, traduction française, guide utilisateur | À faire                                            |

## Tests

Les scénarios de test (T01 à T21) sont dans la spécification, section 12. Deux utilisateurs servent aux tests : « Karim » (demandeur) et « Sara » (responsable).

## Git

La derniere version "actuel"  est enregistrer dans la branche: 'lot-4-workflow-instances'

## Auteur

Samya Tahir
