from futurmetiers.site_check import check_site_data


def fam(code: str, n: float = 100.0) -> dict:
    return {"code": code, "history": [[2024, n]], "outlook": [[2030, n, n, n]]}


def site(n: float = 100.0, meta: dict | None = None) -> dict:
    return {"meta": meta or {}, "families": [fam(f"F{i:02d}", n) for i in range(86)]}


def test_healthy_data_passes() -> None:
    assert check_site_data(site(), site()) == []


def test_missing_families_and_nan_are_caught() -> None:
    data = site()
    data["families"] = data["families"][:80]
    data["families"][0]["history"] = [[2024, float("nan")]]
    problems = check_site_data(data)
    assert any("80 familles" in p for p in problems) and any("non finie" in p for p in problems)


def test_suspicious_jump_and_lost_block_are_caught() -> None:
    problems = check_site_data(site(200.0), site(100.0, {"extras": {}}))
    assert any("écart suspect" in p for p in problems) and any("extras" in p for p in problems)
