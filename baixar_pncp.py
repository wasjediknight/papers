"""Download contract + procurement (compra) documents from the PNCP public API
for every contract listed in links.txt (cnpj/ano/seq per line).

Usage: python -P baixar_pncp.py <links.txt> <out_dir>
Outputs per contract: <out_dir>/<cnpj>_<ano>_<seq>/{contrato.json, arquivos.json, files...}
"""
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error

API = "https://pncp.gov.br/api/pncp/v1"
UA = {"User-Agent": "Mozilla/5.0 (research script; public data)"}
MAX_BYTES = 80 * 1024 * 1024


def get(url, raw=False, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read(MAX_BYTES + 1)
                if raw:
                    return data, r.headers.get("Content-Disposition", ""), r.headers.get("Content-Type", "")
                return json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (404, 204):
                return None
            time.sleep(2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    return None


def safe(name):
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE)
    return name[:120] or "arquivo"


def guess_ext(disp, ctype):
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', disp or "")
    if m and "." in m.group(1):
        return "." + m.group(1).rsplit(".", 1)[-1].lower()[:5]
    if "pdf" in (ctype or ""):
        return ".pdf"
    if "zip" in (ctype or ""):
        return ".zip"
    return ".bin"


def download_list(lst, prefix, outdir, log):
    for a in lst or []:
        url = a.get("url") or a.get("uri")
        if not url:
            continue
        url = url.replace("/pncp-api/v1/", "/api/pncp/v1/")
        res = get(url, raw=True)
        if not res:
            log.append({"prefix": prefix, "titulo": a.get("titulo"), "status": "fail", "url": url})
            continue
        data, disp, ctype = res
        if len(data) > MAX_BYTES:
            log.append({"prefix": prefix, "titulo": a.get("titulo"), "status": "too_big", "url": url})
            continue
        fn = f"{prefix}_{a.get('sequencialDocumento')}_{safe(a.get('tipoDocumentoNome') or '')}_{safe(a.get('titulo') or '')}"
        fn = fn[:150] + guess_ext(disp, ctype)
        with open(os.path.join(outdir, fn), "wb") as f:
            f.write(data)
        log.append({"prefix": prefix, "titulo": a.get("titulo"), "tipo": a.get("tipoDocumentoNome"),
                    "file": fn, "bytes": len(data), "status": "ok"})


def main(links_path, out):
    os.makedirs(out, exist_ok=True)
    for line in open(links_path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        cnpj, ano, seq = line.split("/")
        d = os.path.join(out, f"{cnpj}_{ano}_{seq}")
        if os.path.exists(os.path.join(d, "done.flag")):
            continue
        os.makedirs(d, exist_ok=True)
        log = []
        c = get(f"{API}/orgaos/{cnpj}/contratos/{ano}/{seq}")
        json.dump(c, open(os.path.join(d, "contrato.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        download_list(get(f"{API}/orgaos/{cnpj}/contratos/{ano}/{seq}/arquivos"), "CT", d, log)
        termos = get(f"{API}/orgaos/{cnpj}/contratos/{ano}/{seq}/termos")
        json.dump(termos, open(os.path.join(d, "termos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        compra = (c or {}).get("numeroControlePncpCompra")
        if compra:
            m = re.match(r"(\d{14})-1-0*(\d+)/(\d{4})", compra)
            if m:
                ccnpj, cseq, cano = m.groups()
                cj = get(f"{API}/orgaos/{ccnpj}/compras/{cano}/{cseq}")
                json.dump(cj, open(os.path.join(d, "compra.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                download_list(get(f"{API}/orgaos/{ccnpj}/compras/{cano}/{cseq}/arquivos"), "CP", d, log)
        json.dump(log, open(os.path.join(d, "arquivos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(os.path.join(d, "done.flag"), "w").write("ok")
        print(line, len([x for x in log if x["status"] == "ok"]), "files", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
