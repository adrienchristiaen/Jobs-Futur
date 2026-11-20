# Pré-enregistrement : scénarios IA, crises et budgets (20 novembre 2026)

Écrit **avant** de calculer l'exposition des familles de métiers à l'IA.
Ces scénarios ne sont pas des prévisions : ils répondent à « et si… ». Ils ne modifient pas
la trajectoire centrale publiée, qui reste celle du modèle validé.

## 1. IA générative

**Exposition.** Pour chaque famille (FAP 86) : moyenne, pondérée par l'emploi, du niveau
d'exposition de l'OIT (0 à 4, ramené entre 0 et 1), via la chaîne officielle
recensement 2022 (effectifs par métier Insee) → Dares (PCS 2020 → FAP 2021) →
Insee (PCS 2020 → ISCO-08) → OIT (document de travail 140, 2025, tableau A1).

**Effet.** Les familles plus exposées que la moyenne perdent chaque année `β × (écart
d'exposition)` de croissance, les moins exposées gagnent d'autant : c'est une réallocation,
nulle en moyenne, comme lors des vagues passées où l'automatisation n'a pas détruit d'emplois
au total.

**Calibrage sur les vagues passées (règle fixée ici, avant calcul).**
- Référence : OCDE (Georgieff et Milanez, 2021), 21 pays, 2012-2019 : croissance de l'emploi
  de 6 % dans les métiers à risque élevé d'automatisation contre 18 % dans les métiers à risque
  faible, soit un écart annuel de ln(1,18 / 1,06) / 7.
- On l'applique à l'écart d'exposition entre le quart des familles le plus exposé et le quart le
  moins exposé (moyennes pondérées par l'emploi) : β = écart annuel OCDE / écart d'exposition.

**Trois scénarios.**
1. « Comme les vagues passées » : β.
2. « Deux fois plus vite » : 2β. Hypothèse, sans précédent historique mesuré.
3. « Rupture » : 4β. Hypothèse extrême, pour donner l'ordre de grandeur d'un choc inédit.

**Contrôle descriptif (n'ajuste rien).** Corrélation de rang, sur 2004-2019, entre l'exposition
et l'écart de croissance de chaque famille à la moyenne. Publié tel quel.

## 2. Crises

- Récessions de 1993 et 2008 : écart de chaque famille à sa tendance amortie d'avant crise,
  3 ans après (séries FAP 2009 d'époque, converties en FAP 2021 avec la matrice de bascule Dares,
  sous-familles pondérées à parts égales faute d'effectifs plus fins).
- Bruit habituel : mêmes écarts calculés sur toutes les fenêtres hors crise (1983-2013).
  Un écart de crise qui reste dans la bande 10 %-90 % du bruit est affiché « pas d'effet net ».
- COVID : séries FAP 2021 seules, écart 2 ans après 2019, **sans** bande de bruit (trop peu
  d'années) ; affiché comme écart brut.
- Le scénario applique l'écart mesuré à partir de 2027, jusqu'en 2030.

## 3. Budgets publics

- Part financée publiquement : part de l'emploi de la famille dans le « tertiaire principalement
  non marchand » de l'Insee (administration publique, enseignement, santé humaine, action
  sociale), d'après le recensement 2022.
- « Gel » : cette part ne croît plus à partir de 2024.
- « Rigueur comme la RGPP » : cette part baisse de 1,35 % par an (Sénat : suppressions de
  5,4 % des effectifs de l'État sur 2009-2012).
