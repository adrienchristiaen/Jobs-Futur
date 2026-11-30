# Résultats v13 : projection par métier (30 novembre 2026)

Règles : docs/preregistration/2026-11-30-v13-projection-par-metier.md (poussé avant ce calcul).

## Test sur le passé (Dares 2004-2024, groupes fins dans leur famille, horizon 5 ans)
| Méthode | Erreur médiane | Cas |
|---|---|---|
| M0 : le groupe suit sa famille | **6,9 %** | 2 919 |
| M1 : dynamique propre amortie (φ = 0,8) | 8,8 % | 2 919 |

M1 ne fait mieux que dans 34 % des cas. **Règle appliquée : M1 est écarté**, le site affiche M0
(`b = 0`) : à partir d'aujourd'hui, chaque métier suit sa famille dans chaque scénario.
Le test est recalculé à chaque construction (`meta.v13`) ; la règle reste celle écrite.

Lecture : une part qui monte depuis quelques années ne continue pas à monter, en moyenne. Elle
revient plutôt vers sa tendance longue (retour à la moyenne).

## Ce que montre chaque fiche
- Courbe « personnes en emploi » : estimation passée du métier, point d'aujourd'hui (dernier
  trimestre France Travail), puis les 4 scénarios jusqu'en 2035, avec la marge de l'estimation.
- Courbe trimestrielle des offres et des demandeurs du métier, jusqu'au dernier trimestre publié.
- Mise à jour automatique à chaque trimestre publié.

Exemple, data engineer : ≈ 19 800 aujourd'hui ; 2035 : Tendance ≈ 22 300, Crise ≈ 22 100,
IA au rythme actuel ≈ 13 400, Rupture IA ≈ 2 800.
