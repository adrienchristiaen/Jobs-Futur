# v11 : définition corrigée de « Rupture IA » (30 novembre 2026)

Trouvé pendant l'audit : avec la définition v8, la Rupture IA (cas extrême) était **moins**
sévère que « IA au rythme actuel » pour les familles les plus exposées (ingénieurs de
l'informatique : −16 % contre −33 % d'ici 2030), car elle ne contenait pas le déplacement
d'emplois des métiers exposés vers les autres.

**Nouvelle définition, fixée avant recalcul :** Rupture IA = trajectoire « IA au rythme actuel »
× exp(−k × exposition × (année − 2026)), avec le même `k` qu'en v8 (emploi total −10 % en 5 ans).
Elle contient donc le déplacement d'emplois **et** la baisse de l'emploi total : pour chaque
famille, elle est au moins aussi sévère que « IA au rythme actuel ».

Conséquence pour le tableau de bord : l'écart attendu entre exposés et peu exposés sous Rupture
IA devient celui d'IA au rythme actuel plus celui de la baisse totale. Les règles de verdict v8,
v9 et v10 ne changent pas.
