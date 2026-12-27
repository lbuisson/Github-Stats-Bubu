# Maintenir les statistiques Polaris

[Tableau de bord](README.md) · [Lancer un relevé](https://github.com/lbuisson/Polaris-Stats-Bubu/actions/workflows/stats.yml) · [Archives](sauvegardes)

## Avant de retirer une ancienne version

Utiliser la procédure ci-dessous pour chaque nettoyage de Calendaria, Dices ou Station. Une suppression directe dans GitHub contourne ces contrôles. Aucun traitement automatique ne supprime de publication à heure fixe.

### Depuis GitHub

1. Ouvrir **Actions → Statistiques Polaris → Run workflow** sur la branche **main** de ce dépôt.
2. Choisir **avant-nettoyage** et cliquer sur **Run workflow**. Le relevé inclut les trois modules.
3. Attendre la coche verte. Dans le résumé, suivre le lien vers la sauvegarde et vérifier le dépôt, la version, le ZIP, son identifiant et son compteur. Vérifier également le commit et la dernière ligne de [releves.jsonl](data/releves.jsonl).
4. Comparer les compteurs avec les fichiers de la publication à retirer. Si un chiffre a changé, si un fichier manque ou si le traitement échoue, recommencer avant de poursuivre.
5. Conserver la publication **Latest**, son étiquette, son manifeste et son ZIP. Vérifier que le manifeste stable pointe vers ce ZIP. Retirer seulement les anciennes publications prévues. Après retrait, relancer un relevé **manuel** et contrôler le cumul.

### Depuis le terminal avec vérification automatique

Dans une copie à jour du dépôt de statistiques, utiliser Python 3.11 ou supérieur et [GitHub CLI](https://cli.github.com/) connecté au compte autorisé. Choisir **calendaria**, **dices** ou **station** et une étiquette encore publiée.

```bash
python3 nettoyage.py calendaria v1.0.0
```

L’exemple illustre la syntaxe. Remplacer la version par celle à contrôler. La commande lance une sauvegarde, attend la fin du traitement, relit la copie et le journal depuis le même commit, puis vérifie la version et le compteur. Elle s’arrête sans supprimer la publication par défaut.

Pour retirer effectivement une ancienne publication, ajouter `--supprimer` puis confirmer son étiquette. Cette opération refait la sauvegarde et vérifie aussi le manifeste actif. La commande conserve l’étiquette Git. Ne la retirer séparément que si elle est devenue inutile. Les téléchargements qui surviennent entre le dernier contrôle et le retrait peuvent échapper au relevé.

## Règles de calcul

- Le traitement quotidien est programmé à **21 h 37 UTC**. L’affichage suit l’heure de Paris. Vérifier les exécutions dans Actions si le relevé reste ancien.
- Seuls les ZIP officiels des publications stables publiques des trois dépôts sont admis. La lecture des métadonnées n’entraîne aucun téléchargement des ZIP.
- Chaque identifiant de ZIP est compté une seule fois au dernier niveau connu. Un remplacement sous un nouvel identifiant s’ajoute au précédent. Une baisse du compteur, un nouveau format de nom ou une publication incomplète bloque le relevé pour examen.
- Les relevés du même jour sont regroupés. Les CSV des jours et des mois mesurent les écarts depuis le premier relevé. Les journées absentes ne sont pas estimées.
- Les fichiers du tableau et les neuf badges SVG sont régénérés par [dashboard.py](dashboard.py). Modifier ce script pour changer leur présentation. Les README des modules affichent les badges de la branche principale. Un cache d’images peut en retarder l’actualisation.
- Les données sont conservées dans Git. Ne pas réinitialiser le journal. Le traitement ne reçoit aucun identifiant de joueur ou de serveur Foundry.

[API des fichiers de publication](https://docs.github.com/en/rest/releases/assets) · [Planification GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
