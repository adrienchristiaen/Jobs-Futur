# Pré-enregistrement v9 : signal « emploi total » (25 novembre 2026)

Écrit avant tout calcul. Complète la v8 (`2026-11-24-v8-quatre-scenarios-et-tableau-de-bord.md`),
dont la limite était connue : S1 et S2 comparent métiers exposés et peu exposés, mais les deux
scénarios IA prévoient un écart du même ordre ; la Rupture IA se distingue par la baisse de
l'emploi **total**.

## Signal S4 : demandeurs d'emploi, tous métiers
Variation sur un an du nombre de demandeurs d'emploi inscrits en catégories A, B, C (France
Travail, API Marché du travail, somme de tous les métiers), au dernier trimestre connu.
Indicateur indirect de l'emploi total, choisi parce qu'il est trimestriel, déjà téléchargé et mis
à jour automatiquement.

**Seuil.** Hausse annuelle des demandeurs prévue par la Rupture IA si chaque emploi perdu
devient un demandeur d'emploi : `H = (emploi total × baisse annuelle) / demandeurs`, avec la
baisse annuelle du scénario (2026-2031) et les niveaux du dernier point connu. Seuil = **H / 2**.

## Verdict global (remplace « signaux contradictoires »)
1. S4 sous le seuil : l'emploi total ne décroche pas, la Rupture IA est écartée.
   - S1 ou S2 hors de la marge du hasard, dans le sens d'un recul des métiers exposés →
     **IA au rythme actuel** ;
   - sinon → **Tendance**.
2. S4 au-dessus du seuil :
   - S3 (offres sur un an) sous −15 % et S1 dans la marge du hasard → **Crise** ;
   - S1 hors de la marge du hasard (exposés en recul) et S3 au-dessus de −15 % → **Rupture IA** ;
   - S1 hors de la marge et S3 sous −15 % → **Crise ou Rupture IA : à surveiller** ;
   - sinon → **Crise**.

S1, S2, S3 et leurs règles restent ceux de la v8.

## Limites déclarées
Les demandeurs d'emploi ne sont pas l'emploi (inscriptions, radiations, réformes de l'assurance
chômage). Le seuil suppose que chaque emploi perdu devient un demandeur : il est volontairement
bas, donc la Rupture IA sera signalée plutôt trop tôt que trop tard.
