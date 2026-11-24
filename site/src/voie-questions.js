// Mises en situation : chaque réponse correspond à un type d'intérêts (RIASEC),
// le même classement que France Travail associe à chaque métier.
export const SITUATIONS = [
  { q: 'Ta classe organise une fête de fin d\'année. Tu te retrouves à…', a: {
    R: 'monter la scène et brancher la sono', I: 'comprendre pourquoi les enceintes grésillent', A: 'faire l\'affiche et la déco',
    S: 'veiller à ce que personne ne reste dans son coin', E: 'convaincre le principal et trouver des sponsors', C: 'tenir le budget et le planning' } },
  { q: 'Un samedi entièrement libre. Tu…', a: {
    R: 'bricoles, jardines ou fais du sport dehors', I: 'enchaînes les vidéos de science ou une énigme', A: 'dessines, composes, écris ou filmes',
    S: 'donnes un coup de main à un proche ou une asso', E: 'organises une sortie et embarques tout le monde', C: 'ranges, fais tes comptes, prépares ta semaine' } },
  { q: 'Travail de groupe : sans qu\'on te le demande, tu deviens…', a: {
    R: 'celui ou celle qui fabrique la maquette', I: 'celui ou celle qui cherche les infos', A: 'celui ou celle qui rend la présentation belle',
    S: 'celui ou celle qui vérifie que tout le monde suit', E: 'le porte-parole devant la classe', C: 'celui ou celle qui tient le planning' } },
  { q: 'Un ami a un souci avec son ordinateur. Tu…', a: {
    R: 'l\'ouvres pour voir ce qui cloche', I: 'cherches la cause, méthodiquement', A: 'en profites pour lui refaire un fond d\'écran stylé',
    S: 'le rassures et restes avec lui', E: 'appelles le service client et négocies', C: 'notes les étapes et sauvegardes ses fichiers' } },
  { q: 'Le compliment qui te fait le plus plaisir :', a: {
    R: '« Tu es vraiment habile de tes mains »', I: '« Tu comprends tout, toi »', A: '« Tu as une imagination folle »',
    S: '« On peut toujours compter sur ton écoute »', E: '« Tu sais embarquer les gens »', C: '« Avec toi, tout est carré »' } },
  { q: 'Stage d\'une semaine : tu choisis…', a: {
    R: 'un atelier, un chantier ou une ferme', I: 'un laboratoire', A: 'un studio de création',
    S: 'une école ou un hôpital', E: 'une jeune entreprise qui se lance', C: 'un service qui gère les comptes ou les dossiers' } },
  { q: 'Face à une tâche que tu n\'as jamais faite :', a: {
    R: 'tu essaies tout de suite, les mains dedans', I: 'tu veux d\'abord comprendre comment ça marche', A: 'tu la fais à ta façon',
    S: 'tu demandes à qui ça va servir', E: 'tu fixes l\'objectif et tu motives l\'équipe', C: 'tu suis les consignes étape par étape' } },
  { q: 'Dans un jeu vidéo, ce que tu préfères :', a: {
    R: 'construire un monde bloc par bloc', I: 'résoudre les énigmes', A: 'créer ton personnage et ton univers',
    S: 'jouer en équipe et soigner les autres', E: 'diriger une équipe ou bâtir un empire', C: 'optimiser ton inventaire et tes stats' } },
  { q: 'Ce qui t\'énerve le plus :', a: {
    R: 'rester assis toute la journée', I: 'qu\'on te réponde « c\'est comme ça »', A: 'devoir tout faire comme tout le monde',
    S: 'voir quelqu\'un mis à l\'écart', E: 'qu\'on n\'avance pas', C: 'le désordre et les oublis' } },
  { q: 'Dans dix ans, tu serais fier ou fière d\'avoir…', a: {
    R: 'construit ou réparé quelque chose de solide', I: 'découvert ou inventé quelque chose', A: 'créé une œuvre qui te ressemble',
    S: 'aidé des gens à aller mieux', E: 'monté ton projet ou mené une équipe', C: 'fait tourner une organisation sans accroc' } },
]

// « Ce qui compte pour moi » : chaque question correspond à une donnée réelle du métier.
export const PRIORITIES = [
  { key: 'studies', q: 'Les études après le bac ?', options: [['short', 'Plutôt courtes'], ['any', 'Peu importe'], ['long', 'Longues, ça me va']] },
  { key: 'salary', q: 'Bien gagner sa vie ?', options: [[0, 'Pas le plus important'], [1, 'Important'], [2, 'Essentiel']] },
  { key: 'stable', q: 'Un emploi stable (CDI) ?', options: [[0, 'Pas le plus important'], [1, 'Important'], [2, 'Essentiel']] },
  { key: 'weekends', q: 'Garder ses week-ends ?', options: [[0, 'Pas le plus important'], [1, 'Important'], [2, 'Essentiel']] },
  { key: 'future', q: 'Un métier qui recrute à l\'avenir ?', options: [[0, 'Pas le plus important'], [1, 'Important'], [2, 'Essentiel']] },
]
