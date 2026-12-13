# Coded corpus: Brazilian federal software-development contracts (September 2026)

Supplementary material for the paper under review. All source documents are public
and were retrieved from the National Public Procurement Portal (PNCP) API.

## Selection rule

From the 125 preliminary candidates (see `filtrar_contratos_software.py` and the
preliminary candidate file elsewhere in this repository), the corpus includes every
candidate that was **in force on September 26, 2026** (34) or **signed on or after
June 16, 2026** (7; six also in force). Union: 35 records. One record was excluded
after document review (no custom development), leaving **34 contracts from 28
procurement processes**.

## Files

| File | Content |
|---|---|
| `selected_links.txt` | The 35 selected records (`cnpj/year/sequence` in PNCP). |
| `selection_log.csv` | Record-level log: selection criteria met, inclusion decision, reason. Case ids follow the same `cnpj_year_sequence` pattern. |
| `coding_sheet.csv` | Coding of each record (columns in Portuguese; dictionary below). |
| `document_inventory.csv` | Every document whose text was extracted: case, file (nested archives shown as `outer.zip::inner.pdf`), pages, characters. 415 rows, of which 411 belong to the 34 included contracts. |
| `baixar_pncp.py` | Downloads contract and tender documents from the PNCP API. |
| `extrair_codificar.py` | Extracts text (PDF, DOCX, ODT, nested ZIP) and collects keyword-matched passages that support manual coding. |

CSV files use `;` as separator and UTF-8 encoding.

## Reproduction

```
pip install pypdfium2
python -P baixar_pncp.py selected_links.txt docs
python -P extrair_codificar.py docs txt
```

The scripts only *retrieve* passages; every code in `coding_sheet.csv` was assigned by
reading the documents. PNCP rate-limits requests (HTTP 429); the downloader retries.

## Coding validation

To assess coding reliability, two additional coders independently code four nominal
variables (compensation family, AI role, regulation of the supplier's AI tools, fixed
productivity baseline) for all 34 contracts, without access to the reference coding.
The codebook (`validation/GUIA_CODIFICACAO.md`, in Portuguese) defines each category
and the precedence rules. Agreement among the three coders is computed with
`validation/fleiss_kappa.py` (Fleiss' kappa and percentage agreement per variable;
for a variable with a single observed category, only percentage agreement is reported).
Kappa values are reported before consensus; the consensus coding will replace
`coding_sheet.csv` once validation is complete.

## Coding-sheet dictionary

| Column | Meaning |
|---|---|
| `caso` | Case id (`cnpj_year_sequence`). The PNCP contract page is at pncp.gov.br under the path `app/contratos/<cnpj>/<year>/<sequence>`. |
| `orgao`, `contrato`, `fornecedor` | Contracting body, contract number, supplier. |
| `valor_global`, `assinatura` | Global value (BRL) and signature date, as recorded in PNCP. |
| `licitacao_pncp`, `publicacao_edital` | Originating procurement id and tender publication date. |
| `incluido`, `motivo` | Included (`sim`/`nao`) and reason. |
| `familia_remuneracao` | Compensation family: `A_PF` function points (± technical-service hours); `B_perfil` results-linked professional profiles; `C_postos` dedicated labor posts; `D_sprint` fixed price per sprint; `E_outro` other or mixed. |
| `papel_IA` | AI role: `entregavel` AI as deliverable; `perfil_competencia` AI as profile/competence only; `ferramenta_contratante` AI used by the contracting authority; `nenhuma_mencao` no AI mention. |
| `regula_IA_ferramenta_fornecedor` | Documents govern the supplier's use of AI tools in production (`sim`/`nao`). |
| `cita_portaria_4777` | Cites SGD/MGI Ordinance No. 4,777/2026. |
| `produtividade_base_LOC` | Defines a productivity index against a fixed baseline (function points and/or lines of code per developer-day). |
| `assinado_pos_16jun2026`, `edital_pos_16jun2026` | Contract signed / tender published on or after June 16, 2026. |
| `cita_750`, `cita_6040`, `cita_res615_CNJ` | Cites Ordinance 750/2023, Ordinance 6,040/2025, CNJ Resolution 615/2025. |
| `mencoes_PI`, `mencoes_LGPD` | Number of intellectual-property and data-protection (LGPD) mentions. |
| `texto_chars` | Characters of extracted text. |
| `obs` | Coder notes. |

Seven image-only PDFs (six signed contract instruments and one tender notice, 197 pages)
have no text layer and appear in the inventory with near-zero characters; they were read
with optical character recognition (Windows OCR, Portuguese) before coding.
