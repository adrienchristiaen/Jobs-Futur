# Résultats v7 : effectif d'un métier seul (23 novembre 2026)

Pré-enregistrement : `docs/preregistration/2026-11-23-v7-effectif-metier-seul.md` (avec addendum).
Détail par profession : `2026-11-23-v7.json`.

## Données
- Groupe fin : recensement 2022 (Insee) × table PCS 2020 → FAP 2021 (Dares), 341 groupes.
- Offres : API « Marché du travail » de France Travail, extraits déposés sur Zenodo
  (DOI 10.5281/zenodo.24139436), France entière, toutes offres, cumul 12 mois à fin 2026T1.
  Valeurs arrondies à la dizaine par le producteur.

## Test sur les professions à registre (règle fixée avant calcul)
| Variante | Cas | Dans ÷2 à ×2 | Couverture | Facteur pour 70 % |
|---|---|---|---|---|
| Offres (retenue) | 18 | 17 | 94 % | 1,19 |
| Demandeurs d'emploi (variante) | 18 | 15 | 83 % | 1,32 |
| Offres, métier qui partage son groupe (complément non pré-enregistré) | 7 | 6 | 86 % | 1,84 |

**Verdict :** la règle (au moins 70 %) est remplie, la marge ÷2 à ×2 est gardée et affichée.

## Lecture honnête
- 11 des 18 professions occupent presque tout leur groupe (part > 0,8) : pour elles, le test
  vérifie surtout l'effectif du groupe, pas la part. Le complément sur 7 cas est plus parlant, et
  plus juste : 6 sur 7, dont deux au bord de la fourchette (architectes ×1,94, huissiers ×0,50).
- Raté net : avocats, estimés à 36 % du registre. Les professions libérales passent peu par les
  offres d'emploi ; les métiers de ce type sont probablement sous-estimés.
- La marge n'est pas resserrée malgré 94 % : 18 cas, dont seulement 7 vraiment parlants, c'est
  trop peu pour tailler plus fin.

## Exemples affichés
- Data engineer (M1811) : 7 600 à 30 300 (centre 15 100), 9 % des offres de « Experts et
  consultants en SI » (≈ 166 000).
- UX - UI Designer (E1206) : 4 900 à 19 600 (centre 9 800).
- Data scientist (M1405) : 5 300 à 21 300 (centre 10 600).

## Limites
Pas de courbe pour le métier seul (une seule période). LinkedIn non utilisé (pas de données
ouvertes). 147 fiches sur 1 923 n'ont pas d'estimation (trop peu d'offres ou pas de groupe).

## Mise à jour : dernier trimestre 2026T2 et historique (addendum 2)
Historique complet téléchargé par l'API (1 923 codes, 2021T1 → 2026T2, mise à jour producteur du
23 septembre 2026). Même test, même règle :

| Variante | Cas | Dans ÷2 à ×2 | Couverture |
|---|---|---|---|
| Offres 2026T2 (retenue) | 18 | 16 | 89 % |
| Demandeurs d'emploi 2026T2 | 18 | 15 | 83 % |
| Offres, métier qui partage son groupe | 7 | 5 | 71 % |

Toujours au-dessus de 70 %, marge ÷2 à ×2 gardée. Hors fourchette : avocats (×0,36) et huissiers
(×0,42, contre ×0,50 en 2026T1, juste au bord). Le complément sur 7 cas passe tout juste.
Data engineer : 7 600 à 30 400 (centre 15 200) ; sa part des offres de son groupe passe de 4,5 %
(fin 2021) à 9,2 % (mi-2026), ses demandeurs d'emploi de 470 à 2 090.

## Mise à jour : groupe fin d'après la Dares (24 novembre 2026)
Effectif du groupe fin pris dans « Dynamique de l'emploi, effectifs 2004-2024 » (Dares,
portraits statistiques des métiers) ; le recensement ne sert plus que de secours (groupes absents).
Même test, même règle : 16 cas sur 18 dans la fourchette (89 %), 5 sur 7 parmi les métiers qui
partagent leur groupe. Data engineer : 9 900 à 39 600 (centre 19 800).
