# Pré-enregistrement v8 : quatre scénarios et « quel scénario la réalité suit-elle ? » (24 novembre 2026)

Écrit avant tout calcul du tableau de bord. Le git tag `prereg-v8` fige ce texte.

## 1. Quatre scénarios affichés (les autres restent calculés, non affichés)
| Scénario | Clé | Définition |
|---|---|---|
| Tendance | (référence) | projection publiée (v3), inchangée |
| IA au rythme actuel | `ia-rythme` | inchangé (docs/scenarios/ia-rythme-actuel.md) |
| Crise | `crise-2008` | inchangé : écart à la tendance 3 ans après 2008, appliqué à partir de 2027 |
| Rupture IA | `ia-chomage` | **nouveau**, ci-dessous |

**Rupture IA (thèse « chômage de masse »).** Chaque famille perd de l'emploi au taux
`k × exposition` (exposition = indice d'exposition à l'IA de la famille, entre 0 et 1), sans
gain pour les familles peu exposées : l'emploi total baisse. `k` est fixé pour que l'emploi
total baisse de **10 % en 5 ans** (2026 → 2031), borne basse de la déclaration d'Amodei (chômage
de 10 à 20 % en un à cinq ans, Axios, mai 2025), puis le même taux continue. Hypothèse, pas
prévision : aucun précédent ne permet de la tester sur le passé.

## 2. Tableau de bord (France Travail, API Marché du travail, trimestriel)
Métiers ROME 4.0 rattachés à leur famille ; **« exposés »** = familles dont l'indice d'exposition
est au-dessus de la médiane pondérée par l'emploi ; « peu exposés » = les autres.
Point de départ : **2022T4** (sortie de ChatGPT).

Signaux :
- **S1 offres** : log(offres 12 mois des exposés / des peu exposés), pente annuelle depuis 2022T4.
- **S2 demandeurs** : log(demandeurs ABC des exposés / des peu exposés), pente annuelle, signe
  inversé (plus de demandeurs exposés = effet négatif).
- **S3 conjoncture** : variation sur un an des offres 12 mois, tous métiers.

Bruit : **placebo**. 1 000 partages aléatoires des familles en deux groupes de même poids
d'emploi ; pour S1 et S2, bande = 5e–95e centile des pentes placebo.

Trajectoires attendues (S1, S2) : écart annuel moyen 2025-2030 entre exposés et peu exposés dans
chaque scénario (emploi projeté), en supposant que les offres et les demandeurs suivent
l'emploi (hypothèse déclarée).

## 3. Règle de verdict (affichée telle quelle)
Pour S1 et S2 séparément :
1. pente dans la bande placebo → **« Tendance : pas d'effet de l'IA visible »** ;
2. sinon, scénario IA le plus proche (IA au rythme actuel ou Rupture IA) en écart absolu ;
   s'il est de signe opposé à tous (exposés qui gagnent), **« Tendance (exposés en hausse) »**.

S3 : baisse sur un an de plus de 15 % → **« Crise »** ; sinon **« pas de crise »**.

Verdict global : S1 et S2 d'accord → ce verdict ; sinon **« signaux contradictoires »**,
en affichant les deux.

## 4. Limites déclarées
Séries courtes (depuis 2021) ; refonte du ROME en 2023 ; les offres ne sont pas l'emploi.
Le tableau ne prouve rien seul : il dit lequel des quatre scénarios colle le mieux aux signaux,
et se met à jour chaque trimestre.
