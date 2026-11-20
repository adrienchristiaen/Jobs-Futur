# Exploration n°1 — Dares FAP 86, horizon 5 ans (20 novembre 2026)

**Statut : EXPLORATOIRE.** Résultat non publiable tel quel (pas de pré-enregistrement).

## Données

- Fichier : Dares, « Dynamique de l'emploi – effectifs de 2004 à 2024 » (FAP 2021), téléchargé
  depuis le portail « Portraits statistiques des métiers » le 20/11/2026.
- SHA-256 du fichier brut : `0d153418abd37caa5826e1258f38f0b6c0fe868195e3e82fcac5b9e13ccdc465`
- Niveau : 86 familles professionnelles. Contrôle : la somme des 86 familles retombe sur le
  total « ENS » chaque année (à l'arrondi près).
- Délai d'information : 1 an (séries probablement lissées sur 3 ans, cf. note Dares d'avril 2026).

## Protocole

- Origines explorées : 2016, 2017, 2018 (données connues jusqu'à 2015, 2016, 2017).
- **Réservé, jamais lancé : origine 2019 → cible 2024.** Ce sera le test final, après
  pré-enregistrement (tag `prereg-*`).
- Référence : modèle naïf (part de chaque métier constante).

## Résultats

| modèle | erreur moyenne (pp) | sens juste | rang (Spearman) | couverture 80 % |
|---|---|---|---|---|
| naïf | 11,39 | — | — | 79–84 % |
| tendance 3 ans | 13,34 | 51–60 % | -0,07 à 0,20 | 70–79 % |
| tendance 5 ans | 11,91 | 62–69 % | 0,14 à 0,18 | 70–77 % |

Décision pour tous les candidats : **NO-GO** (aucun ne bat le modèle naïf sur l'erreur).

## Lecture

1. Prolonger la tendance passée **devine mieux le sens** (environ 2 métiers sur 3) et classe un
   peu les métiers (corrélation de rang positive, faible), mais **se trompe davantage sur
   l'ampleur** : les tendances ne durent pas aussi longtemps qu'on le croit.
2. Les fourchettes du modèle naïf sont **bien calibrées** (79 à 84 % pour une cible de 80 %).
   Celles des modèles de tendance sont un peu trop étroites.
3. Le modèle naïf est une référence difficile à battre à 5 ans : c'est aussi ce que montrent les
   évaluations du BLS.

## Limites

- Trois origines seulement, avec des fenêtres qui se chevauchent : résultats peu indépendants.
- Les cibles 2021–2023 tombent après le changement de nomenclature (codage natif FAP 2021),
  alors que l'historique est rétropolé.
- Le premier « vrai » modèle (exposition des tâches, démographie) reste à construire.
