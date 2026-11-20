# Pré-enregistrement des candidats v1 (20 novembre 2026)

Écrit **avant** de lancer les calculs sur ces candidats. Toute modification ultérieure
fera l'objet d'un nouveau document daté, l'ancien restant visible.

## Données et protocole (inchangés)

- Dares, FAP 2021, 86 familles, 2004–2024 (SHA-256 `0d153418…c465`).
- Horizon 5 ans, délai d'information 1 an.
- Exploration : origines 2016, 2017, 2018. **Test final : origine 2019 → 2024, lancé une seule fois.**
- Référence à battre : modèle naïf. Règle go/no-go inchangée (`domain/gate.py`).

## Candidats, paramètres fixés à l'avance

1. **Tendance amortie** (`damped5`) : pente du log de la part sur 5 ans, amortie avec
   φ = 0,8 (Gardner & McKenzie, 1985). Une tendance ne dure pas indéfiniment : chaque année,
   on n'en garde que 80 %. Choix a priori : forte amortisation, adaptée à des séries courtes
   et annuelles. φ ne sera **pas** réglé sur les résultats.
2. **Combinaison** (`combo`) : moyenne géométrique, à poids égaux, du modèle naïf et de la
   tendance 5 ans. Les combinaisons simples figurent parmi les méthodes les plus robustes
   des compétitions de prévision (M3, M4).
3. **Démographie** et **exposition des tâches** : prévues dans une v2, quand les données
   seront disponibles. Elles feront l'objet d'un pré-enregistrement séparé.

## Règle de choix

Parmi les candidats qui battent le modèle naïf sur les trois origines d'exploration, on
retient celui dont l'erreur moyenne est la plus faible. On le fige (tag `prereg-*`), puis on
lance le test final une seule fois. Si aucun candidat ne bat le naïf en exploration, on ne
lance pas le test final : on le dit, et on passe à la v2.
