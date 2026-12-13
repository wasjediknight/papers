"""Extract text from downloaded PNCP documents and collect evidence snippets per
coding dimension. The output supports (does not replace) manual coding.

Usage: python -P extrair_codificar.py <docs_dir> <out_dir>
Outputs: <out_dir>/<case>.txt (full text, with file/page markers),
         <out_dir>/evidencias.json (snippets per case and dimension),
         <out_dir>/inventario.csv (documents per case, pages, text chars)
"""
import csv
import io
import json
import os
import re
import sys
import unicodedata
import zipfile

import pypdfium2 as pdfium

DIMS = {
    "ia_termos": r"intelig[eê]ncia artificial|\bIA\b|\bI\.A\.|machine learning|aprendizado de m[aá]quina|"
                 r"aprendizagem de m[aá]quina|IA generativa|generativ[ao]|\bLLM|modelos? de linguagem|"
                 r"copilot|chatgpt|gpt-?\d|gemini|assistentes? de (?:c[oó]digo|programa[cç][aã]o)|"
                 r"chatbot|voicebot|redes neurais|deep learning|ci[eê]ncia de dados",
    "ia_ferramenta_dev": r"(?:uso|utiliza[cç][aã]o|emprego) de (?:ferramentas? de )?(?:intelig[eê]ncia artificial|IA)|"
                         r"(?:desenvolvimento|codifica[cç][aã]o|programa[cç][aã]o) assistid[ao]|"
                         r"ferramentas? (?:de|baseadas? em) (?:intelig[eê]ncia artificial|IA)|"
                         r"c[oó]digo gerado|gera[cç][aã]o (?:autom[aá]tica )?de c[oó]digo",
    "portaria_750": r"portaria\s+(?:sgd/mgi\s+)?n?[ºo°]?\s*750|portaria\s+(?:sgd/mgi\s+)?n?[ºo°]?\s*4\.?777|"
                    r"portaria\s+(?:sgd/mgi\s+)?n?[ºo°]?\s*6\.?040|roteiro de m[eé]tricas",
    "metrica": r"pontos? de fun[cç][aã]o|\bPF\b|horas? de servi[cç]o t[eé]cnico|\bHST\b|\bUST\b|"
               r"unidades? de servi[cç]o t[eé]cnico|perfil profissional|postos? de trabalho|"
               r"valor fixo por sprint|por sprint|story points?|pontos? de hist[oó]ria|"
               r"linhas de c[oó]digo funcionais|cat[aá]logo de (?:produtos|servi[cç]os)",
    "produtividade": r"produtividade|fator de ajuste|baseline|linha de base|[ií]ndice de produtividade|"
                     r"horas? por ponto de fun[cç][aã]o|esfor[cç]o estimado",
    "aceite": r"recebimento provis[oó]rio|recebimento definitivo|termo de aceite|crit[eé]rios? de aceita[cç][aã]o|"
              r"\bIMR\b|instrumento de medi[cç][aã]o de resultado|n[ií]veis? m[ií]nimos? de servi[cç]o|glosa",
    "propriedade_intelectual": r"propriedade intelectual|direitos? patrimoniais|direitos? autorais|cess[aã]o de direitos|"
                               r"c[oó]digo[- ]fonte",
    "dados_lgpd": r"\bLGPD\b|13\.709|prote[cç][aã]o de dados|dados pessoais|transfer[eê]ncia internacional|"
                  r"confidencialidade|sigilo",
    "custos_ia": r"tokens?|infer[eê]ncia|licen[cç]as? de (?:uso de )?(?:ferramentas? de )?(?:IA|intelig[eê]ncia artificial)|"
                 r"assinaturas? de (?:IA|intelig[eê]ncia artificial)|custos? (?:com|de) (?:IA|intelig[eê]ncia artificial)",
    "revisao_humana": r"revis[aã]o humana|supervis[aã]o humana|valida[cç][aã]o humana|rastreabilidade|"
                      r"explicabilidade|vi[eé]s(?:es)? algor[ií]tmic|responsabilidade pel[oa]s? (?:resultados|c[oó]digo)",
}
FLAGS = re.IGNORECASE


def norm_ws(s):
    return re.sub(r"\s+", " ", s)


def pdf_text(data):
    out = []
    try:
        pdf = pdfium.PdfDocument(data)
        for i in range(len(pdf)):
            try:
                tp = pdf[i].get_textpage()
                out.append((i + 1, tp.get_text_range() or ""))
            except Exception:
                out.append((i + 1, ""))
    except Exception as e:
        return None, str(e)[:120]
    return out, None


def office_text(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = [n for n in z.namelist() if n in ("word/document.xml", "content.xml")]
        if not names:
            return None
        xml = z.read(names[0]).decode("utf-8", "ignore")
        xml = re.sub(r"</w:p>|</text:p>|<w:br/>", "\n", xml)
        return re.sub(r"<[^>]+>", "", xml)
    except Exception:
        return None


def walk_blob(name, data, depth=0):
    if data[:4] == b"%PDF":
        yield name, "pdf", data
    elif data[:4] == b"PK\x03\x04" and depth < 4:
        t = office_text(data)
        if t is not None:
            yield name, "txt", t
            return
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
        except Exception:
            return
        for zi in z.infolist():
            if zi.is_dir() or zi.file_size > 150 * 1024 * 1024:
                continue
            try:
                inner = z.read(zi)
            except Exception:
                continue
            yield from walk_blob(f"{name}::{os.path.basename(zi.filename)}", inner, depth + 1)


def iter_docs(case_dir):
    for fn in sorted(os.listdir(case_dir)):
        path = os.path.join(case_dir, fn)
        if fn.endswith((".json", ".flag")) or not os.path.isfile(path):
            continue
        yield from walk_blob(fn, open(path, "rb").read())


def main(docs, out):
    os.makedirs(out, exist_ok=True)
    evid = {}
    inv = []
    for case in sorted(os.listdir(docs)):
        cdir = os.path.join(docs, case)
        if not os.path.isdir(cdir) or not os.path.exists(os.path.join(cdir, "done.flag")):
            continue
        full = []
        evid[case] = {k: [] for k in DIMS}
        for name, kind, data in iter_docs(cdir):
            if kind == "pdf":
                pages, err = pdf_text(data)
            else:
                pages, err = [(1, data)], None
            chars = sum(len(t) for _, t in pages) if pages else 0
            inv.append({"case": case, "doc": name, "pages": len(pages) if pages else 0, "chars": chars, "error": err or ""})
            if not pages:
                continue
            for pno, t in pages:
                full.append(f"\n=== {name} | p.{pno} ===\n{t}")
                flat = norm_ws(t)
                for dim, pat in DIMS.items():
                    for m in re.finditer(pat, flat, FLAGS):
                        if len(evid[case][dim]) >= 40:
                            break
                        a, b = max(0, m.start() - 220), min(len(flat), m.end() + 220)
                        evid[case][dim].append({"doc": name, "p": pno, "hit": m.group(0), "ctx": flat[a:b]})
        open(os.path.join(out, f"{case}.txt"), "w", encoding="utf-8").write("".join(full))
        print(case, "docs", len([x for x in inv if x["case"] == case]), flush=True)
    json.dump(evid, open(os.path.join(out, "evidencias.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(out, "inventario.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["case", "doc", "pages", "chars", "error"], delimiter=";")
        w.writeheader()
        w.writerows(inv)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
