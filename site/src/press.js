// Chapitre « Ce qu'on entend / ce qu'on mesure » de l'intro.
// Chaque entrée est résumée avec nos mots, datée, et renvoie à la source d'origine.
export const HEARD = [
  {
    who: 'Le patron d’Anthropic, dans Axios',
    when: 'mai 2025',
    what: 'L’IA pourrait supprimer la moitié des emplois de bureau de débutants et porter le chômage entre 10 et 20 % d’ici 1 à 5 ans.',
    url: 'https://www.axios.com/2025/05/28/ai-jobs-white-collar-unemployment-anthropic',
  },
  {
    who: 'Le patron de l’IA chez Microsoft, repris par Fortune',
    when: 'février 2026',
    what: 'La plupart des tâches de bureau seraient automatisées d’ici 12 à 18 mois.',
    url: 'https://fortune.com/2026/02/13/when-will-ai-kill-white-collar-office-jobs-18-months-microsoft-mustafa-suleyman/',
  },
  {
    who: 'FMI',
    when: 'janvier 2024',
    what: '40 % des emplois dans le monde exposés à l’IA, 60 % dans les pays riches. Exposé ne veut pas dire supprimé : la moitié pourrait en profiter.',
    url: 'https://www.imf.org/fr/Blogs/Articles/2024/01/14/ai-will-transform-the-global-economy-lets-make-sure-it-benefits-humanity',
  },
]

HEARD.push({
  who: 'Fortune',
  when: 'novembre 2026',
  what: 'Krach des valeurs de l’IA : la pire chute de la tech depuis le COVID, les investisseurs doutent de la rentabilité des centres de données.',
  url: 'https://fortune.com/2026/11/05/tech-stocks-are-suffering-the-biggest-selloff-since-covid-as-investors-see-premature-end-to-ai-datacenter-boom/',
})

export const MEASURED = [
  {
    who: 'Budget Lab de Yale et Brookings',
    when: 'octobre 2025',
    what: 'Aux États-Unis, 33 mois après ChatGPT, pas de bouleversement visible du marché du travail dans son ensemble.',
    url: 'https://budgetlab.yale.edu/research/evaluating-impact-ai-labor-market-current-state-affairs',
  },
  {
    who: 'Université Stanford',
    when: 'août 2026',
    what: 'Pas de destruction massive, mais les 22–25 ans des métiers les plus exposés sont 19 % sous leurs pairs : on les embauche moins.',
    url: 'https://digitaleconomy.stanford.edu/news/canariesaug26/',
  },
  {
    who: 'Anthropic, étude de ses propres chercheurs',
    when: 'mars 2026',
    what: 'Pas de hausse générale du chômage dans les métiers les plus exposés depuis fin 2022, quelques signes d’embauches de jeunes ralenties.',
    url: 'https://www.anthropic.com/research/labor-market-impacts',
  },
]

// Combien d'éléments montrer quand le chapitre est avancé de q (0 → 1) : un par un,
// tous visibles avant la fin pour laisser le temps de lire.
export function pressStep(q, n) {
  if (q <= 0) return 0
  return Math.min(n, Math.floor((q / 0.75) * n) + 1)
}

function item(x, esc) {
  return `<li><a href="${esc(x.url)}" rel="noopener" target="_blank"><b>${esc(x.who)}</b>, ${esc(x.when)}</a><span>${esc(x.what)}</span></li>`
}

export function pressHtml(esc) {
  return `<div class="press-cols">
    <div><h3>Ce qu’on entend</h3><ul class="press-heard">${HEARD.map((x) => item(x, esc)).join('')}</ul></div>
    <div><h3>Ce qu’on mesure</h3><ul class="press-measured">${MEASURED.map((x) => item(x, esc)).join('')}</ul></div>
  </div>`
}
