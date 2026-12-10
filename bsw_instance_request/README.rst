=================
Instance Requests
=================

Module ``bsw_instance_request`` pour Odoo 20, développé par Blackswan Technology.

Il permet de **demander, approuver, livrer et suivre les instances Odoo**
(développement, test, recette, démonstration, formation, production) et de
gérer l'expiration des instances temporaires.

.. note::

   Odoo ne crée pas l'instance lui-même : l'équipe technique la crée sur le
   serveur, puis la livre dans Odoo. Aucun mot de passe n'est stocké.

Fonctionnalités
===============

* Formulaire de demande : client, environnement, version et édition d'Odoo,
  sous-domaine, modules à installer, e-mail de l'administrateur, durée.
* Contrôles du sous-domaine : format, unicité, mots réservés.
* Workflow : Brouillon, Soumise, Approuvée, Livrée (ou Refusée, Annulée),
  avec une activité d'approbation pour chaque Responsable.
* Livraison : création automatique de la fiche d'instance et e-mail
  « Your instance is ready » au demandeur.
* Inventaire des instances : URL, client, version, édition, environnement,
  responsable, date d'expiration, jours restants.
* Expiration : rappel automatique avant l'échéance, passage à l'état Expirée,
  assistant de prolongation, suppression avec archivage.
* Bouton « Instances » sur la fiche des sociétés clientes.
* Fiche de livraison PDF, sans mot de passe.
* Interface traduite en français.

Rôles
=====

**Demandeur** (``group_instance_user``)
    Crée et suit ses propres demandes ; consulte les instances et les versions.
    Il ne peut modifier une demande qu'à l'état Brouillon.

**Responsable** (``group_instance_manager``)
    Voit toutes les demandes ; approuve, refuse, livre, prolonge et supprime ;
    gère les versions d'Odoo ; seul à lire les notes techniques.

L'administrateur est Responsable dès l'installation. Le rôle des autres
utilisateurs se choisit sur leur fiche, dans la liste déroulante « Instances ».

Configuration
=============

*Instances > Configuration > Settings* :

* **Domain suffix** : ajouté après le sous-domaine pour construire l'URL
  (défaut ``.blackswan.ma``) ;
* **Maximum duration (days)** : durée maximale d'une instance hors
  production et d'une prolongation (défaut ``30``) ;
* **Reminder before expiry (days)** : délai du rappel avant expiration
  (défaut ``7``).

Les versions proposées se gèrent dans *Instances > Configuration > Odoo versions*.

Utilisation
===========

#. Le demandeur ouvre *Instances > My requests*, crée une demande et clique sur
   **Submit**.
#. Le Responsable reçoit une activité ; il clique sur **Approve**, ou saisit un
   motif dans l'onglet *Refusal justification* puis clique sur **Refuse**.
#. Le Responsable crée l'instance sur le serveur, puis clique sur **Deliver** :
   la fiche d'instance est créée et le demandeur reçoit l'URL par e-mail.
#. Sur la fiche d'instance : **Extend** prolonge l'expiration, **Mark as deleted**
   archive la fiche après suppression sur le serveur, **Request a copy** prépare
   une demande similaire.

Le guide utilisateur détaillé se trouve dans ``doc/guide_utilisateur.pdf``.

Informations techniques
=======================

* Version : ``20.0.1.0.0``
* Dépendance : ``mail``
* Licence : LGPL-3
* Tests : ``--test-tags /bsw_instance_request`` (cahier de recette T01 à T20)

=======

Auteur : Samya Tahir, Blackswan Technology.
