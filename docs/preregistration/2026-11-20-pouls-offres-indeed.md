# Pré-enregistrement — « Le pouls de 2026 » (offres d'emploi Indeed France)

Rédigé le 2026-11-20, **avant** tout calcul de l'écart ci-dessous. Tag Git : `prereg-2026-11-20-pouls-indeed`.

## Données
- Indeed Hiring Lab, indice des offres en ligne par catégorie, France (`fr_sector.csv`, base 100 = 1er février 2020, moyenne mobile 7 jours), variable « total postings ». Licence CC BY 4.0.
- Correspondance des 34 catégories Indeed vers les familles FAP 86 : `data/mappings/indeed_categories_fap86.csv`, faite à la main. 4 catégories sans équivalent net sont exclues (Customer Service, Management, Project Management, Real Estate).
- Exposition à l'IA d'une catégorie : moyenne simple de l'indice d'exposition (OIT 2025) de ses familles.

## Mesure
- Chaque série est ramenée en moyenne mensuelle.
- Catégories « exposées » : exposition au-dessus de la médiane des 30 catégories retenues ; les autres sont « moins exposées ».
- Écart du mois t = moyenne des variations sur 12 mois (en log) des catégories exposées − même chose pour les moins exposées.
- Plage « avant ChatGPT » : écarts des mois de janvier à novembre 2022 (11 valeurs). Elle reste marquée par la reprise post-COVID : c'est une limite connue.

## Lecture décidée à l'avance
- **Signal** : l'écart est sous le minimum de la plage avant ChatGPT pendant au moins 6 des 12 derniers mois disponibles.
- **Signal inverse** : au-dessus du maximum pendant au moins 6 des 12 derniers mois.
- Sinon : **pas de signal net**.
- Les offres ne sont pas l'emploi : une baisse d'offres peut venir des taux d'intérêt, de la conjoncture ou de changements de pratiques de recrutement. Ce test ne mesure pas une cause.

## Fiches métier
Chaque famille rattachée affiche, pour sa ou ses catégories : l'indice actuel (dernier mois) vs novembre 2022, et le même calcul pour la moyenne de toutes les catégories (« marché »).
