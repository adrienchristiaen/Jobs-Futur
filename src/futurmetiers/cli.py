"""Ligne de commande : `futurmetiers backtest ...`.

Codes de sortie : 0 = règle go/no-go réussie, 1 = échouée, 2 = erreur d'usage.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from futurmetiers.adapters.csv_source import CsvEmploymentSource
from futurmetiers.adapters.dares_fap import LEVELS, DaresFormatError, extract_level, read_dares_xlsx
from futurmetiers.adapters.dares_fap2009 import (
    Fap2009FormatError,
    extract_fap2009,
    read_fap2009_xls,
)
from futurmetiers.adapters.preregistration import NotPreregisteredError, check_preregistered
from futurmetiers.domain.backtest import BacktestResult, run_backtest
from futurmetiers.domain.baselines import (
    CombinationModel,
    DampedTrendShareModel,
    EmpiricalBand,
    NaiveShareModel,
    TrendShareModel,
)
from futurmetiers.domain.gate import GateCriteria, evaluate_gate
from futurmetiers.domain.ports import ProjectionModel


def build_model(spec: str) -> ProjectionModel:
    if spec == "naive":
        return NaiveShareModel()
    if match := re.fullmatch(r"trend(\d+)", spec):
        return TrendShareModel(lookback=int(match.group(1)))
    if match := re.fullmatch(r"damped(\d+)", spec):
        return DampedTrendShareModel(lookback=int(match.group(1)), phi=0.8)
    if spec == "combo":
        return CombinationModel((NaiveShareModel(), TrendShareModel(lookback=5)))
    raise ValueError(f"modèle inconnu : {spec} (attendus : naive, trendN, dampedN, combo)")


def _fmt(value: float | None, pattern: str) -> str:
    return "—" if value is None else format(value, pattern)


def _table(results: Sequence[BacktestResult]) -> str:
    rows = [
        "| modèle | données connues → cible | métiers | erreur (pp) | sens juste | rang (Spearman) "
        "| couverture |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        rows.append(
            f"| {r.model_name} | {r.known_year} → {r.target_year} | {r.n_occupations} | "
            f"{r.sum_abs_diff_pp:.2f} | {r.direction_accuracy:.0%} | "
            f"{_fmt(r.spearman, '.2f')} | {_fmt(r.coverage, '.0%')} |"
        )
    return "\n".join(rows)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="futurmetiers")
    sub = parser.add_subparsers(dest="command", required=True)
    bt = sub.add_parser("backtest", help="noter un modèle contre la référence naïve")
    bt.add_argument("--data", type=Path, required=True, help="CSV long occupation,year,employment")
    bt.add_argument("--origins", required=True, help="années d'origine, ex. 2000,2005,2010")
    bt.add_argument("--horizon", type=int, default=10)
    bt.add_argument("--candidate", default="trend5")
    bt.add_argument("--coverage", type=float, default=0.8)
    bt.add_argument(
        "--holdout", action="store_true", help="test final : exige un pré-enregistrement"
    )
    bt.add_argument("--repo", type=Path, default=Path("."))
    bt.add_argument(
        "--data-lag",
        type=int,
        default=0,
        help="années de retard de l'information (1 pour des données lissées sur 3 ans)",
    )
    cv = sub.add_parser("convert-dares", help="convertir le fichier Dares en CSV du moteur")
    cv.add_argument("--xlsx", type=Path, required=True)
    cv.add_argument("--level", choices=sorted(LEVELS), default="fap86")
    cv.add_argument("--out", type=Path, required=True)
    site = sub.add_parser("export-site", help="préparer le fichier de données du site")
    site.add_argument("--fap2021", type=Path, required=True)
    site.add_argument("--ages", type=Path, required=True)
    site.add_argument("--fap2009", type=Path, required=True)
    site.add_argument("--years", type=int, default=6)
    site.add_argument("--out", type=Path, required=True)
    site.add_argument("--ilo", type=Path, help="OIT, document de travail 140 (PDF)")
    site.add_argument("--insee-isco", type=Path, help="Insee, matrice PCS 2020 → ISCO-08 (CSV)")
    site.add_argument("--dares-pcs", type=Path, help="Dares, table PCS 2020 → FAP 2021 (XLSX)")
    site.add_argument("--census", type=Path, help="dossier des fichiers du recensement 2022")
    site.add_argument("--bascule", type=Path, help="Dares, matrices de bascule FAP 2009 → 2021")
    site.add_argument("--rome-fap", type=Path, help="Dares, table ROME → FAP 2021 (CSV)")
    site.add_argument("--rome-dir", type=Path, help="dossier ROME 4.0 (mobilités et codes)")
    site.add_argument(
        "--extras-dir", type=Path, help="dossier des sources complémentaires (voir data/README)"
    )
    site.add_argument("--indeed", type=Path, help="Indeed Hiring Lab, fr_sector.csv")
    site.add_argument("--indeed-map", type=Path, help="correspondance catégories Indeed → FAP 86")
    site.add_argument(
        "--titles-out", type=Path, help="index des intitulés de métiers (ROME) pour la recherche"
    )
    site.add_argument(
        "--survey", type=Path, help="dossier des fichiers détail de l'enquête Emploi (yAAAA/)"
    )
    fd = sub.add_parser("fetch-data", help="télécharger les dernières éditions des sources")
    fd.add_argument("--raw", type=Path, default=Path("data/raw"))
    fd.add_argument("--cache", type=Path, default=Path("data/cache"))
    fd.add_argument("--lock", type=Path, default=Path("data/sources.lock.json"))
    fd.add_argument("--only", nargs="*", help="noms de sources (par défaut : toutes)")
    bs = sub.add_parser("build-site", help="tout recalculer depuis data/raw (chaîne automatique)")
    bs.add_argument("--raw", type=Path, default=Path("data/raw"))
    bs.add_argument("--out", type=Path, default=Path("site/data"))
    bs.add_argument("--lock", type=Path, default=Path("data/sources.lock.json"))
    bs.add_argument("--mappings", type=Path, default=Path("data/mappings"))
    ck = sub.add_parser("check-site", help="refuser la mise en ligne de données douteuses")
    ck.add_argument("--data", type=Path, default=Path("site/data/site-data.json"))
    ck.add_argument("--previous", type=Path, help="version actuellement en ligne")
    up = sub.add_parser("update-postings", help="rafraîchir le pouls des offres (hebdomadaire)")
    up.add_argument("--data", type=Path, required=True, help="site-data.json existant")
    up.add_argument("--indeed", type=Path, required=True)
    up.add_argument("--indeed-map", type=Path, required=True)
    cv7 = sub.add_parser("calibrate-v7", help="tester l'estimation métier sur les registres")
    cv7.add_argument("--out", type=Path, default=Path("docs/resultats/2026-11-23-v7.json"))
    fh = sub.add_parser("fetch-ft-history", help="historique trimestriel par métier (clé requise)")
    fh.add_argument("--out", type=Path, default=HISTORY_FILE)
    old = sub.add_parser("convert-dares-fap2009", help="convertir les séries FAP 2009 d'époque")
    old.add_argument("--xls", type=Path, required=True)
    old.add_argument("--out", type=Path, required=True)
    return parser


REGISTRY_FILE = Path("data/professions/registre.json")


def _write_records(records: list[tuple[str, int, float]], out: Path, label: str) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["occupation", "year", "employment"])
        writer.writerows(records)
    years = sorted({year for _, year, _ in records})
    codes = {code for code, _, _ in records}
    print(f"{len(codes)} familles ({label}), {years[0]}–{years[-1]}, écrit dans {out}")
    return 0


def _convert_dares(xlsx: Path, level: str, out: Path) -> int:
    return _write_records(extract_level(read_dares_xlsx(xlsx), level), out, level)


def rome_file(folder: Path, kind: str) -> Path:
    """Fichier du ROME le plus récent d'un type donné (le numéro de version change)."""
    found = sorted(folder.glob(f"unix_{kind}_v*_utf8.csv"))
    if not found:
        raise FileNotFoundError(f"ROME : aucun fichier {kind} dans {folder}")
    return found[-1]


HISTORY_FILE = Path("data/cache/ft_marche_historique.json")


def _market_inputs() -> tuple[Any, Any, Any]:
    """Offres et demandeurs d'emploi par métier (historique de l'API Marché du travail)."""
    hist = _load(HISTORY_FILE)
    if not hist:
        return None, None, None
    from futurmetiers.metier_counts import latest_counts

    return (
        latest_counts(hist, "offers", "TOFF-CUMUL12MOIS"),
        latest_counts(hist, "seekers", "ABC"),
        hist,
    )


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _fine_group_estimates(args: argparse.Namespace) -> tuple[dict[str, float], dict[str, str]]:
    """Effectifs des 341 familles fines (recensement 2022 × table Dares), mis en cache."""
    from futurmetiers.metier_counts import fap341_estimates, read_pcs_fap341

    labels: dict[str, str] = {}
    with args.rome_fap.open(encoding="cp1252", newline="") as handle:
        for r in csv.DictReader(handle, delimiter=";"):
            if r["FAP341"].strip():
                labels[r["FAP341"].strip()] = r["Intitule_FAP341"].strip()
    if not (args.census and args.dares_pcs):
        return {}, labels
    cache = args.census / "prof_counts_2022.json"
    if cache.exists():
        counts = json.loads(cache.read_text(encoding="utf-8"))
    else:
        from futurmetiers.adapters.census import read_census
        from futurmetiers.scenario_build import census_files

        counts, _ = read_census(census_files(args.census))
        cache.write_text(json.dumps(counts), encoding="utf-8")
    return fap341_estimates(counts, read_pcs_fap341(args.dares_pcs)), labels


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "convert-dares":
        try:
            return _convert_dares(args.xlsx, args.level, args.out)
        except (DaresFormatError, ValueError, OSError) as exc:
            print(f"Erreur : {exc}", file=sys.stderr)
            return 2
    if args.command == "export-site":
        from futurmetiers.site_build import build_site_data

        try:
            scen = None
            if args.ilo:
                from futurmetiers.scenario_build import ScenarioInputs, census_files, survey_files

                scen = ScenarioInputs(
                    args.ilo,
                    args.insee_isco,
                    args.dares_pcs,
                    census_files(args.census),
                    args.bascule,
                    survey_files(args.survey) if args.survey else (),
                    args.rome_fap,
                    rome_file(args.rome_dir, "rubrique_mobilite") if args.rome_dir else None,
                    rome_file(args.rome_dir, "referentiel_code_rome") if args.rome_dir else None,
                )
            data = build_site_data(args.fap2021, args.ages, args.fap2009, args.years, scen)
        except (DaresFormatError, Fap2009FormatError, ValueError, OSError) as exc:
            print(f"Erreur : {exc}", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.extras_dir and args.census and args.bascule:
            from futurmetiers.extras_build import attach_extras, default_inputs

            inputs = default_inputs(args.extras_dir, census_files(args.census), args.bascule)
            attach_extras(cast("dict[str, Any]", data), inputs)
        population = (
            args.extras_dir / "insee_projections_population_2021_2070.xlsx"
            if args.extras_dir
            else None
        )
        if population and population.exists():
            from futurmetiers.public_scenarios import attach_elderly_scenarios, read_population_85

            attach_elderly_scenarios(cast("dict[str, Any]", data), read_population_85(population))
        if args.indeed and args.indeed_map:
            from futurmetiers.postings_build import attach_postings

            attach_postings(cast("dict[str, Any]", data), args.indeed, args.indeed_map)
        args.out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        if args.titles_out and args.rome_dir and args.rome_fap:
            from futurmetiers.adapters.rome import build_title_index

            titles = build_title_index(
                rome_file(args.rome_dir, "referentiel_appellation"), args.rome_fap, digits=5
            )
            args.titles_out.write_text(
                json.dumps(titles, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
            )
            print(f"{len(titles)} intitulés de métiers dans {args.titles_out}")
            full = args.rome_dir.parent / "rome_full"
            if full.exists():
                from futurmetiers.adapters.rome_fiches import build_fiches, split_by_domain

                folder = args.titles_out.parent / "metiers"
                folder.mkdir(exist_ok=True)
                fine_titles = build_title_index(
                    rome_file(args.rome_dir, "referentiel_appellation"), args.rome_fap, digits=6
                )
                estimates, labels = _fine_group_estimates(args)
                offers, seekers, hist = _market_inputs()
                parts = split_by_domain(
                    build_fiches(full), titles, fine_titles, estimates, labels, offers
                )
                if hist:
                    from futurmetiers.metier_counts import market_series

                    group_of = {
                        c: f["group"]["code"]
                        for domain in parts.values()
                        for c, f in domain.items()
                        if "group" in f
                    }
                    market = market_series(hist["codes"], group_of)
                    for domain in parts.values():
                        for c, f in domain.items():
                            if c in market:
                                f["market"] = market[c]
                for letter, fiches in parts.items():
                    (folder / f"{letter}.json").write_text(
                        json.dumps(fiches, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8",
                    )
                print(f"{sum(map(len, parts.values()))} fiches métiers dans {folder}")
                if offers and seekers:
                    from futurmetiers.metier_counts import calibration_report

                    cal = calibration_report(folder, REGISTRY_FILE, seekers)
                    site = json.loads(args.out.read_text(encoding="utf-8"))
                    site["meta"]["v7"] = {k: v for k, v in cal.items() if k != "cases"}
                    site["meta"]["v7"]["source"] = offers.get("source", "")
                    args.out.write_text(json.dumps(site, ensure_ascii=False), encoding="utf-8")
        print(f"{len(data['families'])} métiers exportés dans {args.out}")  # type: ignore[arg-type]
        return 0
    if args.command == "fetch-data":
        from futurmetiers.sources import SOURCES, update_sources

        chosen = [x for x in SOURCES if not args.only or x.name in args.only]
        report = update_sources(args.raw, args.cache, args.lock, sources=chosen)
        for r in report:
            print(f"{r['status']:<45} {r['name']}")
        return 0
    if args.command == "build-site":
        from futurmetiers.pipeline import attach_sources, export_args

        args.out.mkdir(parents=True, exist_ok=True)
        code = main(export_args(args.raw, args.out, args.mappings))
        if code == 0:
            attach_sources(args.out / "site-data.json", args.lock)
        return code
    if args.command == "check-site":
        from futurmetiers.site_check import check_file

        problems = check_file(args.data, args.previous)
        for p in problems:
            print(f"Problème : {p}", file=sys.stderr)
        print("Données saines." if not problems else f"{len(problems)} problème(s).")
        return 1 if problems else 0
    if args.command == "calibrate-v7":
        from futurmetiers.metier_counts import calibration_report

        cal = calibration_report(Path("site/data/metiers"), REGISTRY_FILE, _market_inputs()[1])
        args.out.write_text(json.dumps(cal, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in cal.items() if k != "cases"}, ensure_ascii=False))
        return 0
    if args.command == "fetch-ft-history":
        import os

        from futurmetiers.adapters.ft_marche import fetch_history, latest_release, needs_refresh
        from futurmetiers.adapters.rome_fiches import build_fiches

        cid, secret = os.environ.get("FT_CLIENT_ID"), os.environ.get("FT_CLIENT_SECRET")
        if not (cid and secret):
            print("Marché du travail : pas d'identifiants, on garde les données existantes.")
            return 0
        stored = _load(args.out)
        latest = latest_release(cid, secret)
        if not needs_refresh(stored and stored.get("datMaj"), latest):
            print(f"Marché du travail : déjà à jour ({latest[:10]}).")
            return 0
        partial = args.out.with_suffix(".partial.json")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        hist = fetch_history(sorted(build_fiches(Path("data/raw/rome_full"))), cid, secret, partial)
        partial.replace(args.out)
        print(f"Marché du travail : {len(hist['codes'])} métiers, mise à jour {latest[:10]}.")
        return 0
    if args.command == "update-postings":
        from futurmetiers.postings_build import attach_postings

        data = json.loads(args.data.read_text(encoding="utf-8"))
        attach_postings(data, args.indeed, args.indeed_map)
        args.data.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        print(f"Offres à jour jusqu'à {data['meta']['postings']['last_month']}")
        return 0
    if args.command == "convert-dares-fap2009":
        try:
            return _write_records(extract_fap2009(read_fap2009_xls(args.xls)), args.out, "fap2009")
        except (Fap2009FormatError, ValueError, OSError) as exc:
            print(f"Erreur : {exc}", file=sys.stderr)
            return 2
    try:
        origins = [int(o) for o in args.origins.split(",")]
        candidate = EmpiricalBand(build_model(args.candidate), coverage=args.coverage)
        if args.holdout:
            tag = check_preregistered(args.repo)
            mode = f"TEST FINAL — modèle pré-enregistré sous le tag {tag}"
        else:
            mode = "MODE EXPLORATOIRE — résultat non publiable (pas de pré-enregistrement)"
        source = CsvEmploymentSource(args.data)
        panel = source.load()
        baseline = [
            run_backtest(NaiveShareModel(), panel, o, args.horizon, args.data_lag) for o in origins
        ]
        scored = [run_backtest(candidate, panel, o, args.horizon, args.data_lag) for o in origins]
    except NotPreregisteredError as exc:
        print(f"Refusé : modèle non pré-enregistré. {exc}", file=sys.stderr)
        return 2
    except (ValueError, KeyError, OSError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2

    decision = evaluate_gate(scored, baseline, GateCriteria(coverage_target=args.coverage))
    print(mode)
    print(f"Données : {args.data} (sha256 {source.fingerprint()})")
    lag = args.data_lag
    print(
        f"Horizon : {args.horizon} ans — délai d'information : {lag} an{'s' if lag > 1 else ''}\n"
    )
    print(_table([*baseline, *scored]))
    dropped = sorted({o for r in scored for o in r.dropped_occupations})
    if dropped:
        print(f"\nMétiers non notés (absents à la cible) : {', '.join(dropped)}")
    print(f"\nDécision : {'GO' if decision.passed else 'NO-GO'}")
    for reason in decision.reasons:
        print(f"  - {reason}")
    return 0 if decision.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
