// Mise en forme des chiffres et verdict en langage clair.

const intFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 })

export function fmtInt(n) {
  return intFormat.format(Math.round(n))
}

export function fmtChange(from, to) {
  const pct = Math.round((to / from - 1) * 100)
  if (pct === 0) return '0\u202f%'
  return `${pct > 0 ? '+' : '−'}${Math.abs(pct)}\u202f%`
}

export function fmtShare(x) {
  return `${Math.round(x * 100)} %`
}

// Fourchette à 80 % entièrement au-dessus (ou au-dessous) du niveau actuel :
// hausse (ou baisse) probable. Sinon, la tendance centrale ne donne qu'une inclinaison.
export function verdict(family, target = null) {
  const now = family.history.at(-1)[1]
  const [year, central, lower, upper] = (target && family.outlook.find((o) => o[0] === target)) || family.outlook.at(-1)
  const change = central / now - 1
  const lean = Math.abs(change) < 0.02 ? 'plutôt stable' : change > 0 ? 'plutôt en hausse' : 'plutôt en baisse'
  if (family.fragile?.length) return { kind: 'fragile', title: 'Chiffres trop fragiles pour trancher', year, now, central, lower, upper, lean, reasons: family.fragile }
  if (lower > now) return { kind: 'up', title: 'Hausse probable', year, now, central, lower, upper, lean }
  if (upper < now) return { kind: 'down', title: 'Baisse probable', year, now, central, lower, upper, lean }
  return { kind: 'uncertain', title: 'Impossible de trancher', year, now, central, lower, upper, lean }
}
