"""Inter-coder agreement for the 34-contract coding (three or more coders).

Usage: python fleiss_kappa.py codificador_A_referencia.csv codificador_B.csv codificador_C.csv

For each nominal variable it reports Fleiss' kappa, the percentage of contracts on
which all coders agree, pairwise percentage agreement, and the list of disagreements.
Only standard-library Python is used.
"""
import csv
import itertools
import sys

VARS = {
    "familia_remuneracao": {"A_PF", "B_perfil", "C_postos", "D_sprint", "E_outro"},
    "papel_IA": {"entregavel", "perfil_competencia", "ferramenta_contratante", "nenhuma_mencao"},
    "regula_IA_ferramenta_fornecedor": {"sim", "nao"},
    "produtividade_base": {"sim", "nao"},
}


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["caso"].strip(): r for r in csv.DictReader(f, delimiter=";")}


def norm(value, valid):
    v = (value or "").strip()
    for c in valid:  # tolerate case differences
        if v.lower() == c.lower():
            return c
    return None


def fleiss(table, n):
    """table: list of {category: count} per item; n: raters per item."""
    N = len(table)
    cats = set().union(*table)
    P_i = [(sum(c * c for c in row.values()) - n) / (n * (n - 1)) for row in table]
    P_bar = sum(P_i) / N
    p_j = {k: sum(row.get(k, 0) for row in table) / (N * n) for k in cats}
    P_e = sum(p * p for p in p_j.values())
    if abs(1 - P_e) < 1e-12:
        return None, P_bar, P_e
    return (P_bar - P_e) / (1 - P_e), P_bar, P_e


def label(k):
    if k is None:
        return "undefined (single category)"
    for lim, name in [(0, "poor"), (0.2, "slight"), (0.4, "fair"), (0.6, "moderate"), (0.8, "substantial")]:
        if k <= lim:
            return name
    return "almost perfect"


def main(paths):
    if len(paths) < 3:
        sys.exit("Give at least three coder files.")
    coders = [load(p) for p in paths]
    names = [p.rsplit("/", 1)[-1].rsplit("\\", 1)[-1] for p in paths]
    cases = sorted(set.intersection(*(set(c) for c in coders)))
    missing = set.union(*(set(c) for c in coders)) - set(cases)
    if missing:
        print(f"Warning: {len(missing)} case(s) not in all files, ignored: {sorted(missing)}")
    n = len(coders)
    print(f"Coders: {n} | contracts compared: {len(cases)}\n")
    for var, valid in VARS.items():
        table, disagreements, invalid = [], [], []
        for case in cases:
            vals = [norm(c[case].get(var), valid) for c in coders]
            if None in vals:
                invalid.append((case, [c[case].get(var, "") for c in coders]))
                continue
            row = {}
            for v in vals:
                row[v] = row.get(v, 0) + 1
            table.append(row)
            if len(row) > 1:
                disagreements.append((case, vals))
        if not table:
            print(f"== {var}: no valid codes\n")
            continue
        k, p_obs, p_exp = fleiss(table, n)
        full = sum(1 for row in table if len(row) == 1) / len(table)
        ks = "n/a" if k is None else f"{k:.3f}"
        print(f"== {var}  (valid contracts: {len(table)})")
        print(f"   Fleiss' kappa = {ks} [{label(k)}] | all coders agree: {full:.1%} | mean pairwise agreement P = {p_obs:.3f}")
        for (i, a), (j, b) in itertools.combinations(enumerate(coders), 2):
            ok = [norm(a[c].get(var), valid) == norm(b[c].get(var), valid) for c in cases
                  if norm(a[c].get(var), valid) and norm(b[c].get(var), valid)]
            print(f"   {names[i]} x {names[j]}: {sum(ok) / len(ok):.1%} agreement")
        if invalid:
            print(f"   Missing or invalid codes ({len(invalid)}): " + "; ".join(f"{c} {v}" for c, v in invalid))
        for case, vals in disagreements:
            print(f"   - {case}: " + " | ".join(f"{names[i]}={v}" for i, v in enumerate(vals)))
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
