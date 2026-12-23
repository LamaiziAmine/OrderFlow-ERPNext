# Cahier des charges — OrderFlow (ERPNext)

## 1. Présentation et objectifs

- **Nom du projet :** OrderFlow – Restaurant Order & Inventory Management
- **Plateforme :** ERPNext v15 (Frappe Framework)
- **Objectif principal :** Centraliser les opérations d'un restaurant (prise de commande, cuisine, facturation, gestion des stocks) tout en automatisant la déduction des matières premières dès la confirmation d'une commande.

---

## 2. Architecture technique

- **Framework :** Frappe Framework / ERPNext (Custom App `orderflow`)
- **Backend :** Python (DocType Controllers, Hooks, Whitelisted APIs)
- **Frontend :** Frappe Desk (Form Scripts JS, Workspaces, Dashboard Charts, Print Formats HTML/Jinja)
- **Base de données :** MariaDB (ORM Frappe)
- **Gestion de versions :** Git & GitHub (`OrderFlow-ERPNext`)

---

## 3. Spécifications fonctionnelles

### 3.1 Gestion du menu
- Création et catégorisation des plats (`Entrées`, `Plats`, `Desserts`, `Boissons`).
- Gestion des prix de vente, descriptions, disponibilité (`Disponible` / `Indisponible`) et temps de préparation estimé.
- **Association Plat ↔ Recette :** Chaque plat est lié à une fiche technique listant les ingrédients nécessaires et leurs quantités exactes.

### 3.2 Gestion des ingrédients
- Fiches ingrédients basées sur le DocType `Item` (unités de mesure : `kg`, `g`, `L`, `ml`, `unité`).
- Définition du seuil minimum de réapprovisionnement (`Reorder Level`) et du coût unitaire.
- Catégorisation (Produits frais, Secs, Boissons, Épices).

### 3.3 Suivi des stocks
- Gestion des entrepôts (`Cuisine`, `Réserve`, `Bar`).
- Consultation en temps réel des quantités disponibles par ingrédient et par entrepôt (`Bin`).
- Entrées de stock (achats fournisseurs) et ajustements d'inventaire (`Stock Reconciliation`).
- Alertes visuelles et notifications lorsque le stock passe sous le seuil minimum.

### 3.4 Gestion des commandes
- Création d'une commande client (`Dine-in` avec numéro de table, `Takeaway`, ou `Delivery`).
- Sélection des plats du menu, quantités et remarques cuisine.
- Calcul automatique du sous-total, des taxes (TVA) et du total.
- **Workflow des statuts :** `Draft` → `Confirmed` → `In Preparation` → `Ready` → `Served` (ou `Cancelled`).

### 3.5 Gestion des clients
- Base de données clients (`Customer`) : nom, téléphone, email, adresse.
- Historique des commandes et du chiffre d'affaires par client.
- Sélection rapide d'un client existant ou création à la volée lors de la prise de commande.

### 3.6 Gestion des factures
- Génération en un clic d'une `Sales Invoice` à partir d'une commande confirmée/servie.
- Enregistrement du paiement (`Payment Entry` : Espèces, Carte bancaire).
- Format d'impression personnalisé (ticket de caisse / facture PDF).

### 3.7 Dashboard des ventes
- Espace de travail dédié (`OrderFlow Workspace`) incluant :
  - **Number Cards :** Chiffre d'affaires du jour/mois, nombre de commandes, panier moyen, ingrédients en alerte stock.
  - **Dashboard Charts :** Évolution des ventes par jour, Top 5 des plats les plus vendus, répartition par catégorie.
  - **Rapports personnalisés :** Rapport de consommation des ingrédients sur une période donnée.

---

## 4. Custom Feature : Automatic Ingredient Stock Deduction After Order Confirmation

Lorsqu'une commande passe à l'état **`Confirmed`** (ou lors de sa soumission `on_submit`) :

1. **Lecture de la commande :** Parcours de chaque ligne de plat commandé (`plat`, `quantité_commandée`).
2. **Résolution de la recette :** Récupération de la recette associée (`BOM` ou `Menu Recipe`) pour obtenir la liste des ingrédients et la quantité unitaire.
3. **Agrégation :** Calcul du besoin total par ingrédient :
   $$\text{Quantité à déduire} = \sum (\text{Quantité plat} \times \text{Quantité ingrédient dans la recette})$$
4. **Contrôle du stock :** Vérification de la disponibilité dans l'entrepôt cible (`Cuisine`). En cas de stock insuffisant, blocage avec message d'erreur explicite listant les ingrédients manquants.
5. **Déduction automatique :** Création et soumission (`submit()`) d'un **`Stock Entry`** de type **`Material Issue`** contenant tous les ingrédients à sortir du stock.
6. **Traçabilité & Annulation :** Liaison du `Stock Entry` à la commande. En cas d'annulation (`on_cancel`), annulation automatique du `Stock Entry` associé pour restituer les ingrédients.

---

## 5. Modèle de données (Mapping ERPNext)

| Besoin | DocType ERPNext / Custom | Rôle |
| :--- | :--- | :--- |
| Plats & Ingrédients | `Item` (Standard) + champs custom | Distinguer `Is Menu Item` vs `Is Ingredient` |
| Recettes | `BOM` (Standard) ou `Menu Recipe` (Custom) | Lier 1 plat à N ingrédients |
| Commandes | `Restaurant Order` + `Restaurant Order Item` | Gérer la prise de commande et les statuts |
| Clients | `Customer` (Standard) | Fiche client et historique |
| Stock & Mouvements | `Warehouse`, `Bin`, `Stock Entry` (Standard) | Niveaux de stock et déductions |
| Factures | `Sales Invoice`, `Payment Entry` (Standard) | Facturation et encaissement |
| Analytics | `Workspace`, `Dashboard Chart`, `Script Report` | Tableaux de bord |

---

## 6. Exigences non fonctionnelles

- **Rôles & Permissions :**
  - *Serveur / Caissier :* Créer commandes, gérer clients, générer factures.
  - *Cuisinier :* Consulter commandes confirmées, mettre à jour le statut (`In Preparation` → `Ready`).
  - *Gérant / Admin :* Gérer menu, recettes, stocks et consulter le dashboard complet.
- **Intégrité des données :** Prévention des doubles déductions si une commande est modifiée après confirmation.
- **Tests :** Tests unitaires Frappe (`FrappeTestCase`) couvrant la logique de déduction automatique et d'annulation.

---

## 7. Répartition équilibrée des tâches (2 personnes)

### Phase 1 : Initialisation & socle commun
- **Personne A :** Création de la Custom App `orderflow`, configuration des `Item Groups` (`Menu`, `Ingrédients`), `Warehouses` (`Cuisine`, `Réserve`) et structure Git (`main` / `dev`).
- **Personne B :** Configuration des rôles utilisateurs (`Serveur`, `Cuisinier`, `Gérant`), des taxes (`Sales Taxes and Charges`) et des paramètres de base de l'entreprise.

### Phase 2 : Développement des modules principaux

#### Personne A — Catalogue, Stock & Automatisation Backend
1. **Gestion des ingrédients :** Configuration des `Item` ingrédients, unités de mesure (`UOM`), seuils de réapprovisionnement (`Reorder Level`).
2. **Gestion du menu & Recettes :** Adaptation du DocType `Item` pour les plats + lien recette (`BOM` ou `Menu Recipe`).
3. **Suivi des stocks :** Vues de stock par entrepôt et alertes de stock bas.
4. **Custom Feature :**
   - Développement du contrôleur Python (`on_submit` / `on_cancel`) sur `Restaurant Order`.
   - Agrégation des ingrédients, vérification du stock, création du `Stock Entry (Material Issue)` et gestion de l'annulation.
   - Rédaction des tests unitaires de déduction de stock.

#### Personne B — Commandes, Clients, Facturation & Dashboard
1. **Gestion des clients :** Adaptation du DocType `Customer` et vue historique des commandes.
2. **Gestion des commandes :** Création du DocType `Restaurant Order` + `Restaurant Order Item` et Script Client JS (calcul des totaux, filtrage des plats disponibles, transitions de statuts).
3. **Gestion des factures :** Génération de `Sales Invoice` depuis `Restaurant Order` + création du Print Format (ticket / facture PDF).
4. **Dashboard des ventes :** Création du `Workspace` OrderFlow, `Number Cards`, `Dashboard Charts` et `Script Report`.

### Phase 3 : Intégration & Tests croisés
- **Personne A** valide le tunnel *Commande → Facture → Dashboard* développé par **B**.
- **Personne B** valide le flux *Recette → Confirmation → Déduction de stock → Annulation* développé par **A**.
- Correction conjointe des bugs d'intégration et ajustement des permissions.

### Phase 4 : Documentation & Livraison
- **Personne A :** Documentation technique (installation, architecture des hooks, déploiement).
- **Personne B :** Guide utilisateur et préparation de la démonstration finale.

### Bonnes pratiques Git en binôme
- Utiliser des branches dédiées (`feature/stock-deduction`, `feature/orders-billing`) puis fusionner sur `main` via Pull Request.
- Exporter régulièrement les configurations via `bench export-fixtures` pour synchroniser l'environnement entre les deux développeurs.
