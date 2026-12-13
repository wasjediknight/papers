#!/usr/bin/env python3
"""Pre-screen the broad PNCP export for the paper's software-development scope.

This is a metadata/text screen, not a substitute for checking the signed
contract, Terms of Reference, and amendments. Its output is therefore labelled
as preliminary candidates rather than confirmed eligible contracts.
"""

import argparse
import unicodedata

import pandas as pd


REFERENCE_DATE = pd.Timestamp("2026-09-26")
SUPPLEMENTARY_START = pd.Timestamp("2023-01-01")
SUPPLEMENTARY_END = pd.Timestamp("2026-09-30")

SCOPE_INDICATORS = {
    "Agile practices, methods, or development": (
        r"metodos? ageis|praticas ageis|desenvolvimento agil|metodologia agil"
    ),
    "Professional profiles, staffing, or exclusive dedication": (
        r"perfil profissional|alocacao.{0,30}(?:perfil|profissional)|"
        r"dedicacao exclusiva|postos? de trabalho"
    ),
    "Function Points": r"pontos? de funcao",
    "Technical Service Hours": r"horas? de servico tecnico",
    "Explicit AI-related terms": (
        r"\bai\b|\bia\b|inteligencia artificial|ia generativa|"
        r"machine learning|aprendizado de maquina|aprendizagem de maquina|"
        r"copilot|chatgpt|llm|generative ai|artificial intelligence"
    ),
}


def normalize(value):
   value = unicodedata.normalize("NFKD", str(value or "").lower())
   return "".join(char for char in value if not unicodedata.combining(char))


def has(series, pattern):
   return series.str.contains(pattern, regex=True, na=False)


def screen(input_path, output_path, summary_path):
   records = pd.read_csv(input_path, sep=";", dtype=str).fillna("")
   obj = records["objeto"].map(normalize)
   organization = records["orgao"].map(normalize)
   contract_number = records["numero_contrato"].map(normalize)

   software_scope = has(
       obj,
       r"\bsoftware\b|sistemas? de informacao|sistema informatizado|"
       r"aplicativos?|aplicacao web",
   )
   development = has(
       obj,
       r"desenvolv|evoluc|customiz|codific|novas funcionalidades?",
   )
   contracted_service = has(
       obj,
       r"prestacao|servicos?|contratacao|empresa especializada|fabrica de software",
   )

   # Clear false positives for the article's scope: training, event registration,
   # metric-counting-only services, research-project administration, and
   # physical/security systems where software is incidental.
   out_of_scope = has(
       obj,
       r"curso|capacitacao|treinamento|inscricao|udemy|evento|"
       r"renovacao de filiacao|contagem indicativa|mensuracao|"
       r"escritorio de metricas|projeto de pesquisa|finatec|fadusp|fadesp|"
       r"fundacao de apoio|gestao administrativa e financeira|"
       r"manutencao mecanica|audio.{0,20}video|construcao civil|"
       r"controle de acesso e seguranca|suporte sobre metodologias|"
       r"arquiteturas e plataformas de desenvolvimento",
   )

   # Exclude standalone software acquisition/licensing; retain service scopes
   # that explicitly procure development work.
   product_or_license = has(obj, r"licenc|subscric|aquisic|fornecimento|assinatura")
   development_service = has(
       obj,
       r"desenvolv.{0,100}(?:software|sistemas? de informacao|sistema informatizado|"
       r"aplicativos?|aplicacao)|servicos?.{0,60}de desenvolvimento|"
       r"fabrica de software",
   )
   standalone_product = product_or_license & ~development_service

   # Regional/professional councils and state/local authorities are outside the
   # federal institutional scope. The National Council of Justice is retained.
   non_federal_body = has(
       organization,
       r"conselho regional|cons reg|conselho federal(?! de justica)|"
       r"prefeitura|municipio|governo do estado|secretaria de estado|"
       r"assembleia legislativa",
   )
   empenho_record = has(contract_number, r"\b\d{4}ne\d+\b|^ne\d+")

   signature = pd.to_datetime(records["data_assinatura"], errors="coerce")
   start = pd.to_datetime(records["vigencia_inicio"], errors="coerce")
   end = pd.to_datetime(records["vigencia_fim"], errors="coerce")
   in_force = (start <= REFERENCE_DATE) & (end >= REFERENCE_DATE)
   supplementary = signature.between(SUPPLEMENTARY_START, SUPPLEMENTARY_END)

   keep = (
       software_scope
       & development
       & contracted_service
       & ~out_of_scope
       & ~standalone_product
       & ~non_federal_body
       & ~empenho_record
       & (in_force | supplementary)
   )

   candidates = records.loc[keep].copy()
   candidates["em_vigor_em_26_09_2026"] = in_force.loc[keep].astype(int)
   candidates["assinatura_no_periodo_suplementar"] = supplementary.loc[keep].astype(int)
   candidates["sobreposicao_das_amostras"] = (
       candidates["em_vigor_em_26_09_2026"]
       * candidates["assinatura_no_periodo_suplementar"]
   )
   candidates["situacao_amostra_preliminar"] = "Somente suplementar"
   candidates.loc[
       candidates["em_vigor_em_26_09_2026"] == 1,
       "situacao_amostra_preliminar",
   ] = "Em vigor na data de corte"
   candidates["status_validacao"] = (
       "Candidato por objeto/metadados; validar contrato, TR e aditivos"
   )
   candidates.to_csv(output_path, sep=";", index=False, encoding="utf-8-sig")

   summary = (
       candidates.groupby("ministerio_provavel", dropna=False)
       .agg(
           registros_candidatos=("link_pncp", "count"),
           em_vigor_na_data_de_corte=(
               "em_vigor_em_26_09_2026",
               "sum",
           ),
           assinados_no_periodo_suplementar=(
               "assinatura_no_periodo_suplementar",
               "sum",
           ),
           presentes_em_ambas_amostras=(
               "sobreposicao_das_amostras",
               "sum",
           ),
       )
       .reset_index()
       .sort_values("registros_candidatos", ascending=False)
   )
   summary.to_csv(summary_path, sep=";", index=False, encoding="utf-8-sig")
   print(f"Registros de entrada: {len(records)}")
   print(f"Candidatos preliminares: {len(candidates)}")
   candidate_scope = candidates["objeto"].map(normalize)
   print(f"Descrições normalizadas distintas: {candidate_scope.nunique()}")
   print(
       "Frequência da descrição normalizada mais comum: "
       f"{candidate_scope.value_counts().max()}"
   )
   print("Indicadores textuais (menções por registro; categorias podem se sobrepor):")
   for label, pattern in SCOPE_INDICATORS.items():
       matches = has(candidate_scope, pattern)
       print(
           f"  {label}: {int(matches.sum())} registros; "
           f"{candidate_scope[matches].nunique()} descrições normalizadas distintas"
       )
   print("A lista exige validação documental e não é um censo de contratos elegíveis.")


def main():
   parser = argparse.ArgumentParser(description=__doc__)
   parser.add_argument(
       "--input",
       default="prism-uploads/contratos_software_federal (1).csv",
   )
   parser.add_argument(
       "--output",
       default="contratos_software_federal_filtrados_preliminar.csv",
   )
   parser.add_argument(
       "--summary",
       default="resumo_por_ministerio_filtrado_preliminar.csv",
   )
   args = parser.parse_args()
   screen(args.input, args.output, args.summary)


if __name__ == "__main__":
   main()
