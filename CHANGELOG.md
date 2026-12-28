# Historique

## 1.3.0 — Autonomie et supervision renforcées

- Détection des modules publics compatibles, avec validation humaine avant inscription.
- Rattrapage des relevés manqués, contrôle et régénération des badges, rapports par mois, par jeu et par module.
- Audit indépendant et clôture des alertes automatiques après rétablissement vérifié.

## 1.2.0 — Sécurité et intégrité des données

- Contrôle des empreintes, cumuls, checkpoints, retraits et identités. Sauvegarde avec essai de restauration isolé.
- Actions épinglées, règle de protection importable, contrôle des règles et rappel d’expiration du jeton.
- Simulation obligatoire avant retrait, vérification de tout l’inventaire et conservation minimale de deux versions.

## 1.1.2 — Vérification après nettoyage

- Répéter uniquement les lectures lorsque GitHub affiche encore la publication retirée, avec six contrôles au maximum.
- Vérifier les versions conservées, les identifiants des ZIP, les compteurs et le manifeste. Bloquer les relances destructives et les retraits déjà enregistrés.
- Utiliser le jeton intégré de GitHub Actions pour les lectures de l’API et réserver le secret de nettoyage à l’unique commande de suppression.
- Conserver les alertes en cas d’écart persistant. Ajouter des tests sans suppression réelle.

## 1.1.1 — Correctif des tests automatisés

- Tests des compteurs et de la supervision isolés du journal réel et du registre courant grâce à des jeux de données fictifs et fixes.
- Tests de rétention pour une, deux et quatre versions, vérification des versions protégées et refus d'une suppression si Latest change après le checkpoint.
- Aucun changement des règles de calcul, de collecte et de nettoyage, ni des publications ou des manifestes des modules.

## 1.1.0 — Github-Stats-Bubu

- Nouveau nom, suivi transversal par jeu, registre extensible sans réinitialisation.
- README exclusivement statistique ; liens vers les dépôts, sans téléchargement direct.
- Fenêtres 7/30/90/365 jours, historique des étoiles, premiers relevés par module.
- Vérification des manifestes, surveillance périodique des publications, journal des disparitions et alertes.
- Nettoyage sécurisé : simulation, confirmation exacte, rétention configurée, checkpoint et contrôle après tentative.
- Compatibilité des neuf badges existants, journal et checkpoints historiques préservés.
