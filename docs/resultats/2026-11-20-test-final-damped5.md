# Test final n°1 — tendance amortie `damped5` (20 novembre 2026)

**Statut : TEST FINAL, lancé une seule fois** sur le code figé au tag `prereg-2026-11-20-damped5`
(pré-enregistrement : `docs/preregistration/2026-11-20-candidats-v1.md`).

- Données : Dares FAP 2021, 86 familles. CSV converti : sha256 `92c1840c…35d8`.
- Origine 2019, données connues jusqu'à 2018, cible 2024 (horizon 5 ans, délai 1 an).

| modèle | erreur (pp) | sens juste | rang (Spearman) | couverture 80 % |
|---|---|---|---|---|
| naïf | 12,54 | — | — | — |
| tendance amortie | **11,03** | 60 % | 0,23 | **69,8 %** (60 métiers sur 86) |

## Décision : NO-GO

- ✅ Erreur plus faible que le naïf (−12 %).
- ✅ Corrélation de rang positive.
- ❌ Fourchettes trop étroites : 69,8 % des valeurs réelles dedans, pour une cible de 80 % ± 10.
  L'échec est de justesse, mais la règle a été fixée à l'avance : elle s'applique.

## Ce qu'on en retient

- La tendance amortie **prévoit mieux** que « rien ne change », y compris sur une période
  jamais vue (2019 → 2024, avec le COVID au milieu).
- Mais elle **sous-estime son incertitude** : on ne peut pas encore afficher ses fourchettes
  comme fiables. Le site ne publiera donc pas ce modèle.
- Corriger la largeur des fourchettes maintenant, puis re-tester sur 2019, serait de la
  triche : la période 2019 → 2024 a été vue. Toute nouvelle version devra être évaluée sur
  une période encore jamais utilisée (par exemple les données 2025 quand elles sortiront,
  ou une autre source).
