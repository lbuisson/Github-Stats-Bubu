# Maintenance de Github-Stats-Bubu — v1.3.0

Le [tableau de bord](README.md) contient exclusivement des statistiques et leurs sources. Ce dépôt n'est pas un module Foundry. Il ne distribue aucun module et ne touche pas aux fichiers de jeu. Aucun suivi des joueurs, aucune télémétrie.

## Relevés

Les tests automatisés emploient des données et un registre fictifs, indépendants du journal public. Les vérifications de rétention couvrent différentes quantités de versions ; une nouvelle publication ne doit pas faire échouer ces tests.

[Supervision technique](SUPERVISION.md) · Le dépôt central est Github-Stats-Bubu ; tous les liens des badges des modules utilisent cette adresse.

- [Statistiques Bubu](https://github.com/lbuisson/Github-Stats-Bubu/actions/workflows/stats.yml) : relevé complet chaque jour à 21 h 37 UTC (22 h 37 en hiver, 23 h 37 en été à Paris). Tous les jours vers les minutes 07 et 37, un contrôle des identifiants des publications déclenche un relevé si une publication apparaît, change ou disparaît. Retards GitHub possibles. Un événement `repository_dispatch` de type `publication-bubu` peut déclencher un relevé immédiat si un futur processus de publication dispose des droits appropriés.
- Pour rechercher immédiatement une variation : **Actions → Statistiques Bubu → Run workflow → main → manuel**.
- Le relevé contrôle le petit manifeste stable, son identifiant, sa version, sa compatibilité déclarée et le lien ZIP exact. Le ZIP n'est pas téléchargé. Il reste nécessaire de tester une nouvelle version dans Foundry. Les téléchargements de manifestes sont exclus des statistiques.
- Les erreurs entraînent un échec du workflow et une alerte dans les Issues. Une disparition non confirmée est journalisée sans diminuer le cumul. Une alerte de collecte ou d’audit créée par le robot se ferme après contrôle du rétablissement. Les incidents de nettoyage exigent une vérification humaine. Consulter Actions également si le relevé reste ancien.
- Les badges SVG peuvent être mis en cache. Ne pas remplacer le journal `data/releves.jsonl`.

## Nettoyer une ancienne publication

Ne pas supprimer manuellement depuis Releases : utiliser le [workflow Nettoyage sécurisé Bubu](https://github.com/lbuisson/Github-Stats-Bubu/actions/workflows/nettoyage.yml).

1. Ouvrir Actions → Nettoyage sécurisé Bubu → Run workflow sur **main**.
2. Choisir la clé du module dans [modules.json](modules.json) (`calendaria`, `dices`, `station`, `voyages` actuellement), le nombre de versions stables à conserver (2 ou 3), le mode **simulation**. Laisser la version vide pour lister les candidates.
3. Attendre la réussite. Le résumé affiche le plan, les versions protégées, les candidates et les compteurs ; l'artefact du plan reste disponible 90 jours. Le checkpoint est déjà enregistré sur main.
4. Si nécessaire, relancer en mode **supprimer** avec l’identifiant de la simulation réussie de moins de 24 h, la même rétention et la version exacte, par exemple `v1.0.0`, et la confirmation exacte donnée par le plan, par exemple `SUPPRIMER Polaris-Dices-Bubu v1.0.0`. L'exemple ne constitue pas une version actuellement supprimable. Une seule publication par exécution.
5. Le traitement refait le checkpoint et refuse si la version est protégée, le compteur de la cible a évolué, le manifeste est incohérent, la sauvegarde date de plus de dix minutes ou la confirmation n'est pas exacte. Après tentative, le relevé contrôle le cumul. Le tag Git est conservé. Aucune suppression automatique planifiée.
6. Si un traitement échoue, consulter le résumé ; vérifier l'état des publications et relancer un relevé manuel avant toute autre intervention. Ne jamais supprimer Latest.

### Contrôle après retrait

Après acceptation par GitHub, le workflow enregistre le retrait et relit les publications immédiatement, puis après des pauses de 2, 4, 8, 16 et 30 secondes si la cible figure encore à l’identique dans la liste. Seules les lectures sont répétées. Latest, les identifiants des autres publications et ZIP, leurs compteurs et le manifeste stable sont contrôlés. Une anomalie réelle ou une cible encore visible à la sixième lecture provoque une alerte. Le relevé suivant vérifie les statistiques même après une tentative en échec.

Ne pas relancer un nettoyage en échec avec « Re-run jobs ». La nouvelle tentative de suppression est bloquée. Vérifier la liste des publications, le relevé après nettoyage et `data/retraits.jsonl`. Pour un retrait déjà accepté, effectuer uniquement un contrôle de lecture et, au besoin, un relevé manuel. Si le retrait n'a pas eu lieu, comprendre la cause avant une nouvelle simulation.

### Autorisation facultative pour le retrait réel

La simulation et le relevé n'ont besoin d'aucun secret supplémentaire. Pour le retrait réel, créer personnellement un jeton GitHub **fine-grained**, avec uniquement les dépôts de modules sélectionnés et **Contents: Read and write**. Définir une expiration courte adaptée à la maintenance. Dans le dépôt **Github-Stats-Bubu** → Settings → Secrets and variables → Actions → New repository secret, enregistrer le jeton sous `POLARIS_CLEANUP_TOKEN`. Ne pas le coller dans le chat, le code ou les journaux. Révoquer le jeton s'il n'est plus requis. Sans ce secret, le retrait réel échoue sans suppression. Restreindre les droits d'écriture du dépôt central aux personnes de confiance. Ajouter un nouveau dépôt au périmètre du jeton uniquement si nécessaire.
Le jeton dédié est transmis uniquement à la commande DELETE de la publication choisie. Les lectures de l’API utilisent le jeton intégré de GitHub Actions pour limiter les erreurs de quota anonyme ; les autres opérations restent des lectures ou des écritures sur le dépôt de statistiques.

### Si du nettoyage manuel est indispensable

Choisir **Statistiques Bubu → Run workflow → avant-nettoyage**, attendre la réussite et comparer la dernière ligne du journal et le checkpoint avec le compteur de la version à retirer. Préserver Latest, le tag, le manifeste et son ZIP. Relancer ensuite un relevé manuel. Une disparition manuelle déclenche une alerte à examiner ; elle ne détruit pas les cumuls connus. Des téléchargements survenus entre le dernier contrôle et le retrait peuvent échapper au relevé. Les sauvegardes statistiques ne sauvegardent pas le binaire ZIP d'une ancienne version : garder le ZIP hors GitHub si un retour arrière est requis.

## Ajouter un développement pour un autre jeu

Après publication de la première version stable (ZIP officiel et manifeste stable), ajouter une entrée au registre [modules.json](modules.json). Exemple fictif :

```json
"exemple": {
  "nom": "Mon-Module-Bubu",
  "jeu": "Autre jeu",
  "depot": "Mon-Module-Bubu",
  "prefixe_zip": "Mon-Module-Bubu",
  "id_foundry": "mon-module-bubu",
  "couleur": "#b2a1ff"
}
```

Les dépôts sont publics et appartiennent à lbuisson. Versions stables sous forme vX.Y.Z (ou X.Y.Z), ZIP `prefixe_zip-X.Y.Z.zip`, manifeste `module.json` dont le lien stable est `/releases/latest/download/module.json`. Le premier relevé d'un nouveau module établit **son propre point de départ**, sans faux téléchargement dans les périodes. Ne pas supprimer ni renommer une clé déjà suivie. Un module sans publication stable n'est pas encore intégré au registre. Adapter le collecteur avant d'intégrer un autre format de publication ou un projet non Foundry.

Pour Voyages, le registre active `"manifeste_main": true`. Le collecteur lit toujours le manifeste de la dernière publication stable. Si celui-ci indique l’adresse `https://raw.githubusercontent.com/lbuisson/Polaris-Voyages-Bubu/main/module.json`, il vérifie aussi que les deux manifestes JSON sont identiques. Toute divergence bloque le relevé. Lors d’une mise à jour, publier le même manifeste dans les deux emplacements.

Le README, les exports CSV, les graphiques et les badges sont générés automatiquement. Pour modifier ce README statistique, éditer `dashboard.py`, pas le fichier généré. Les liens directs d'installation n'y sont pas affichés. Pour intégrer les badges dans un README de module, utiliser `https://raw.githubusercontent.com/lbuisson/Github-Stats-Bubu/main/badges/CLE-total.svg`, `CLE-version.svg` et `CLE-30j.svg`, avec un lien vers le tableau de bord.

## Sauvegarde et restauration

Le journal est append-only et les checkpoints avant nettoyage sont versionnés. Les fichiers d'une copie externe mensuelle doivent contenir au minimum le journal, les CSV, le registre et les rapports. Vérifier les SHA du journal, la date de chaque copie et le dernier cumul. Ne jamais restaurer une copie ancienne par écrasement du journal : comparer et réconcilier les dernières lignes. Les anciennes archives ne contiennent pas les ZIP des modules.

## Contrôles de sécurité depuis la version 1.2.0

- Dans **Settings → Rules → Rulesets**, importer [la règle de protection](config/protection-main.json), vérifier la cible main, les deux interdictions (suppression et réécriture forcée) et activer. L’audit lit les règles effectives. Il ne modifie aucun droit.
- Les actions externes sont fixées à des commits. Après revue, mettre à jour ensemble les empreintes et les commentaires de version. Les tests et la sauvegarde ont accès en lecture au contenu. Le collecteur et le nettoyage publient les données et gèrent les alertes.
- Déclarer la date d’expiration UTC du jeton dédié dans la variable Actions **POLARIS_CLEANUP_EXPIRES** au format AAAA-MM-JJ. L’audit prévient à sept jours. Cette date déclarative ne vérifie pas les droits réels. Avant renouvellement, vérifier les dépôts autorisés et la permission Contents, remplacer le secret et sa date puis révoquer l’ancien jeton. L’absence de date ou l’arrivée du jour indiqué bloque uniquement les retraits réels.
- Le plan de simulation est conservé dans `plans/` si une cible existe. Le formulaire de suppression exige son numéro d’exécution. Le plan est lié au checkpoint, au dépôt, aux versions et aux identifiants. Tout changement du compteur cible, diminution d’un autre compteur, ZIP manquant sans justification ou changement d’inventaire impose de vérifier la situation. Le workflow conserve au moins deux versions. La commande locale reste une simulation.
- Le fichier [integrite.json](data/integrite.json) conserve les tailles, empreintes SHA-256, identités des modules et cumuls. Vérifier avec `python3 -B integrite.py verifier`. Le collecteur vérifie avant écriture et ne renouvelle les empreintes qu’après validation des préfixes inchangés. Cette vérification suppose une référence Git de confiance. En cas d’écart, comparer le dernier commit sain et les copies hors dépôt avant toute intervention.
- Le workflow **Vérification des sauvegardes et des accès** génère chaque jour une archive, la décompresse en répertoire temporaire, contrôle les checkpoints et les cumuls et reconstruit le tableau. L’artefact contient statistiques.zip et reste disponible 30 jours. Pour refaire le test depuis le commit de référence, utiliser `python3 -B integrite.py tester statistiques.zip`. La restauration réelle reste manuelle. L’archive ne contient aucun ZIP de module.

## Supervision depuis la version 1.3.0

- L’[audit GitHub](https://github.com/lbuisson/Github-Stats-Bubu/actions/workflows/audit.yml) vérifie la fraîcheur des données (48 heures), les badges et les disparitions de ZIP, indépendamment du collecteur. Le résumé signale également les règles de protection manquantes et l’échéance déclarée du jeton.
- Dans le résumé de l’audit et l’artefact **modules-a-valider**, consulter les candidatures. Seuls les dépôts publics de lbuisson sont examinés, hors forks, archives, dépôts désactivés et projets déjà suivis. La vérification couvre les publications stables, le manifeste Foundry et les métadonnées des ZIP. Après validation du jeu et du module, compléter manuellement le registre selon la procédure ci-dessus. Aucun projet n’est inscrit automatiquement.
- Si aucun relevé complet ne couvre la dernière échéance de 21 h 37 UTC, le prochain contrôle périodique effectue un relevé de rattrapage horodaté à l’heure réelle. Un arrêt de plusieurs jours produit un seul relevé. Aucune valeur intermédiaire n’est inventée.
- Le contrôle compare les trois badges de chaque module aux valeurs recalculées. Un fichier absent ou incohérent déclenche un avertissement et un relevé complet, même sans nouvelle publication. Les badges sont relus avant publication. Les caches externes ne sont pas contrôlés.
- Les [rapports mensuels](rapports/) regroupent les hausses observées, les cumuls et les étoiles par module et par jeu. Les mois suivent l’heure de Paris. Le rapport en cours évolue avec les relevés. Seuls les mois observés sont affichés.
- Seuls les tickets ouverts par github-actions[bot] et identifiés par la balise de leur contrôle sont gérés. En cas d’alerte de collecte, le prochain contrôle périodique force un relevé complet. La fermeture attend la vérification distante, l’intégrité du journal, les manifestes, les badges et l’absence de disparition inexpliquée sur tout l’historique. Une alerte d’audit attend un audit réussi. Les tickets manuels, les anciennes alertes non balisées et les incidents de nettoyage restent sous contrôle humain.
