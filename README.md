# Github-Stats-Bubu

**Statistiques et suivi des développements de Laurent BUISSON « bubu » · v1.3.0** · Relevé du 02/01/2027 à 14 h 03 (Paris) · [État des relevés](https://github.com/lbuisson/Github-Stats-Bubu/actions/workflows/stats.yml)

[Présentation](#présentation-rapide) · [Installation](#installation-et-mise-à-jour) · [Manuel](#manuel-utilisateur) · [Journal](#journal-des-modifications) · [Crédits](#crédits)

## Présentation rapide

Combien de ZIP ont été téléchargés depuis le début du suivi ? Le graphique donne le cumul par module et son évolution. Le [classement](#classement-des-modules) distingue la version actuelle des précédentes.

![Classement des téléchargements par module et évolution du total](visuels/classement.svg)

*Le graphique et les tableaux sont produits à partir du même relevé GitHub.*

## Installation et mise à jour

Consultez cette page sans installation. La date en tête indique le dernier relevé, en heure de Paris. Si un badge semble en retard, comparez le tableau à [l’historique des relevés](data/releves.jsonl) avant de signaler un écart.

## Manuel utilisateur

- **Comparer deux modules** — utilisez la même colonne. « ZIP cumulés » additionne les versions suivies. « ZIP de cette version » concerne la seule version affichée.
- **Mesurer une évolution** — consultez les [nouveaux téléchargements](#nouveaux-téléchargements). Les fenêtres se chevauchent. Ne les additionnez pas.
- **Retrouver une ancienne version** — cherchez son numéro dans [l’historique](#historique-par-version). Une ligne archivée reste dans le cumul.
- **Vérifier un écart** — comparez le [premier relevé](#début-du-suivi-par-module) aux exports. Par exemple, 10 ZIP au départ puis 13 au relevé suivant donnent 3 nouveaux téléchargements. Pour un relevé manquant, consultez la [supervision](SUPERVISION.md) et les [incidents](https://github.com/lbuisson/Github-Stats-Bubu/issues).

**Après une mise à jour**, la colonne « ZIP de cette version » peut afficher zéro alors que le cumul reste élevé. Retrouvez le numéro précédent dans [Historique par version](#historique-par-version). Pour connaître les téléchargements de toutes les versions sur une période, utilisez plutôt les [exports par jour](data/jours.csv) ou [par mois](data/mois.csv).

**Un projet manque au classement ?** Vérifiez d’abord la [liste des modules suivis](SUPERVISION.md). La publication d’un dépôt public ne suffit pas à faire apparaître un compteur.

### Classement des modules

| Jeu | Module | Version | ZIP cumulés | ZIP de cette version | 30 jours | Étoiles |
|---|---|---|---:|---:|---:|---:|
| Polaris | [Polaris-Calendaria-Bubu](https://github.com/lbuisson/Polaris-Calendaria-Bubu) | v3.9.0 | **64** | 4 | 63 | 0 |
| Polaris | [Polaris-Dices-Bubu](https://github.com/lbuisson/Polaris-Dices-Bubu) | v1.7.0 | **31** | 3 | 26 | 0 |
| Polaris | [Polaris-Station-Bubu](https://github.com/lbuisson/Polaris-Station-Bubu) | v1.3.2 | **18** | 1 | 14 | 0 |
| Polaris | [Polaris-Voyages-Bubu](https://github.com/lbuisson/Polaris-Voyages-Bubu) | v0.9.8 | **6** | 1 | 0 | 0 |

Les compteurs mesurent les téléchargements des ZIP officiels, y compris les mises à jour et les essais. Une même personne peut télécharger plusieurs fois. Aucun suivi des joueurs dans Foundry.

**Début du suivi le 27/12/2026.** Les cumuls incluent les téléchargements déjà observés au premier relevé de chaque module ; les périodes ne comptent que les écarts constatés ensuite. Les publications supprimées avant le suivi sont exclues. Les modules couvrent plusieurs jeux au fur et à mesure des développements.

**Total des ZIP suivis : 119** · **4 modules** · **1 jeu**

### Statistiques par jeu

| Jeu | Modules | ZIP cumulés | 30 jours | Étoiles |
|---|---:|---:|---:|---:|
| Polaris | 4 | 119 | 103 | 0 |

### Nouveaux téléchargements

| Module | 7 jours | 30 jours | 90 jours | 365 jours |
|---|---:|---:|---:|---:|
| Polaris-Calendaria-Bubu | 63 | 63 | 63 | 63 |
| Polaris-Dices-Bubu | 26 | 26 | 26 | 26 |
| Polaris-Station-Bubu | 14 | 14 | 14 | 14 |
| Polaris-Voyages-Bubu | 0 | 0 | 0 | 0 |
| **Total** | 103 | 103 | 103 | 103 |

Les fenêtres se terminent au dernier relevé et couvrent seulement l’historique disponible.

#### Par jour

| Période | Polaris-Calendaria-Bubu | Polaris-Dices-Bubu | Polaris-Station-Bubu | Polaris-Voyages-Bubu | Total |
|---|---:|---:|---:|---:|---:|
| 2027-01-02 | 2 | 0 | 2 | 0 | **4** |
| 2027-01-01 | 2 | 0 | 3 | 0 | **5** |
| 2026-12-31 | 8 | 6 | 0 | 0 | **14** |
| 2026-12-30 | 15 | 10 | 3 | 0 | **28** |
| 2026-12-29 | 11 | 5 | 2 | 0 | **18** |
| 2026-12-28 | 8 | 0 | 3 | 0 | **11** |
| 2026-12-27 | 17 | 5 | 1 | 0 | **23** |

#### Par mois

| Période | Polaris-Calendaria-Bubu | Polaris-Dices-Bubu | Polaris-Station-Bubu | Polaris-Voyages-Bubu | Total |
|---|---:|---:|---:|---:|---:|
| 2027-01 | 4 | 0 | 5 | 0 | **9** |
| 2026-12 | 59 | 26 | 9 | 0 | **94** |

Les écarts sont rattachés au jour du relevé en heure de Paris. Les 30 jours comprennent la journée en cours et les 29 précédentes, dans la limite de l’historique disponible.

[Rapports mensuels par module et par jeu](rapports/) · [Export journalier](data/jours.csv) · [Export mensuel](data/mois.csv) · [Cumuls](data/cumuls.csv) · [Relevés GitHub](data/releves.jsonl)

### Étoiles GitHub

| Module | Étoiles | Variation depuis le début du suivi |
|---|---:|---:|
| Polaris-Calendaria-Bubu | 0 | +0 |
| Polaris-Dices-Bubu | 0 | +0 |
| Polaris-Station-Bubu | 0 | +0 |
| Polaris-Voyages-Bubu | 0 | +0 |

[Historique journalier des étoiles](data/etoiles.csv)

### Début du suivi par module

| Module | Premier relevé | ZIP déjà observés au départ |
|---|---|---:|
| Polaris-Calendaria-Bubu | 2026-12-27 | 1 |
| Polaris-Dices-Bubu | 2026-12-27 | 5 |
| Polaris-Station-Bubu | 2026-12-27 | 4 |
| Polaris-Voyages-Bubu | 2027-01-02 | 6 |

### Historique par version

| Module | Version | ZIP cumulés | Publication |
|---|---|---:|---|
| Polaris-Calendaria-Bubu | v3.9.0 | 4 | Actuelle |
| Polaris-Calendaria-Bubu | v3.8.2 | 5 | Disponible |
| Polaris-Calendaria-Bubu | v3.8.1 | 5 | Disponible |
| Polaris-Calendaria-Bubu | v3.8.0 | 3 | Disponible |
| Polaris-Calendaria-Bubu | v3.7.2 | 2 | Disponible |
| Polaris-Calendaria-Bubu | v3.7.1 | 2 | Disponible |
| Polaris-Calendaria-Bubu | v3.7.0 | 6 | Disponible |
| Polaris-Calendaria-Bubu | v3.6.1 | 2 | Disponible |
| Polaris-Calendaria-Bubu | v3.6.0 | 4 | Disponible |
| Polaris-Calendaria-Bubu | v3.4.1 | 3 | Archivée |
| Polaris-Calendaria-Bubu | v3.5.0 | 2 | Disponible |
| Polaris-Calendaria-Bubu | v3.4.0 | 2 | Disponible |
| Polaris-Calendaria-Bubu | v3.3.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v3.2.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v3.1.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v3.0.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v2.3.1 | 4 | Archivée |
| Polaris-Calendaria-Bubu | v2.1.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v2.2.0 | 2 | Archivée |
| Polaris-Calendaria-Bubu | v2.3.0 | 5 | Archivée |
| Polaris-Calendaria-Bubu | v2.0.1 | 3 | Archivée |
| Polaris-Dices-Bubu | v1.7.0 | 3 | Actuelle |
| Polaris-Dices-Bubu | v1.6.2 | 2 | Disponible |
| Polaris-Dices-Bubu | v1.6.1 | 4 | Archivée |
| Polaris-Dices-Bubu | v1.6.0 | 2 | Archivée |
| Polaris-Dices-Bubu | v1.5.0 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.4.2 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.4.1 | 4 | Archivée |
| Polaris-Dices-Bubu | v1.4.0 | 2 | Archivée |
| Polaris-Dices-Bubu | v1.3.1 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.3.0 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.2.2 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.2.1 | 2 | Archivée |
| Polaris-Dices-Bubu | v1.2.0 | 1 | Archivée |
| Polaris-Dices-Bubu | v1.1.0 | 6 | Archivée |
| Polaris-Station-Bubu | v1.3.2 | 1 | Actuelle |
| Polaris-Station-Bubu | v1.3.0 | 2 | Archivée |
| Polaris-Station-Bubu | v1.3.1 | 2 | Disponible |
| Polaris-Station-Bubu | v1.2.4 | 2 | Disponible |
| Polaris-Station-Bubu | v1.2.3 | 3 | Disponible |
| Polaris-Station-Bubu | v1.2.2 | 1 | Archivée |
| Polaris-Station-Bubu | v1.2.1 | 1 | Archivée |
| Polaris-Station-Bubu | v1.2.0 | 1 | Archivée |
| Polaris-Station-Bubu | v1.1.0 | 5 | Archivée |
| Polaris-Voyages-Bubu | v0.9.5 | 1 | Disponible |
| Polaris-Voyages-Bubu | v0.9.6 | 1 | Disponible |
| Polaris-Voyages-Bubu | v0.9.7 | 3 | Disponible |
| Polaris-Voyages-Bubu | v0.9.8 | 1 | Actuelle |

## Journal des modifications

La version 1.3.0 ajoute les rapports mensuels, le rattrapage des relevés manqués et le contrôle des badges. Retrouvez [l’historique du tableau de bord](CHANGELOG.md) et la [méthode de collecte](MAINTENANCE.md).

## Crédits

---
Laurent BUISSON « bubu » · Données GitHub, sans télémétrie Foundry VTT.
