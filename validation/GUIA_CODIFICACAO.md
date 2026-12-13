# Guia de codificação: validação independente (34 contratos)

## Objetivo

Codificar, de forma **independente**, quatro variáveis nominais para cada um dos 34
contratos do corpus. As codificações de três pessoas (A = primeiro autor, B e C) serão
comparadas com o **Fleiss' kappa** e o **percentual de concordância**.

**Regras de independência**
- Não abra a planilha de referência do primeiro autor antes de terminar. Ela não está nesta pasta.
- Não discuta os casos com os outros codificadores até todos entregarem.
- Não abra a planilha do outro codificador. Use só a sua (B ou C, conforme combinado).
- Codifique apenas pelo que está escrito nos documentos, e não pelo que você sabe do órgão.

## O que ler em cada contrato

Use os dois links da planilha:
1. **link_contrato**: a página do contrato no PNCP. Em *Arquivos*, abra o contrato assinado.
2. **link_licitacao**: a página da licitação. Em *Arquivos*, abra o edital, o
   **Termo de Referência (TR)** e os anexos, como o modelo de remuneração, o
   catálogo de serviços e o IMR/ANS. Os editais costumam vir em ZIP.

O TR é o documento principal. Para localizar trechos, busque (Ctrl+F) por: `inteligência
artificial`, `IA`, `machine learning`, `generativ`, `copilot`, `LLM`, `chatbot`, `ponto de
função`, `UST`, `sprint`, `perfil`, `posto`, `dedicação exclusiva`, `produtividade`,
`linhas de código`, `ICPLC`, `ICPTF`.

Registre em **trecho_evidencia** o documento, a página ou item e um trecho curto que
justifique cada código. Use **observacoes** para dúvidas.

## Variáveis e categorias

Preencha **exatamente** com os códigos abaixo (minúsculas, sem acento).

### 1. `familia_remuneracao`: como o fornecedor é pago pelo desenvolvimento

| Código | Quando usar |
|---|---|
| `A_PF` | Pagamento por **pontos de função**, isolado ou complementado por horas de serviço técnico (HST/UST). |
| `B_perfil` | **Perfis profissionais vinculados a resultados**, sem dedicação exclusiva de mão de obra (modelo da Portaria SGD/MGI 750/2023). |
| `C_postos` | **Postos de trabalho ou equipe com dedicação exclusiva**, pagos por alocação (mensal, por posto ou por dia-desenvolvedor). |
| `D_sprint` | **Valor fixo por sprint** executada. |
| `E_outro` | Combinações em que nenhum modelo predomina, ou outro modelo (por exemplo, licença com serviços). |

Se o documento listar vários modelos só como alternativas analisadas (comum no ETP), use
o modelo **efetivamente adotado** no TR ou no contrato.

### 2. `papel_IA`: o papel **mais forte** da IA no contrato

Use o primeiro da lista que se aplicar (ordem de precedência):

| Código | Quando usar |
|---|---|
| `entregavel` | O escopo inclui **sistemas, modelos ou serviços de IA** a entregar (por exemplo, chatbot, modelo preditivo, item de catálogo de treinamento de modelo, evolução de um sistema de IA). |
| `perfil_competencia` | A IA aparece **só como habilidade ou perfil** exigido da equipe (por exemplo, "Engenheiro de IA", conhecimento em machine learning), sem entregáveis de IA. |
| `ferramenta_contratante` | O **órgão contratante** usa IA (por exemplo, para validar entregas), sem entregáveis de IA nem perfis. |
| `nenhuma_mencao` | Nenhuma menção a IA nos documentos. |

Não contam como IA: "tokens" de autenticação, "regras de inferência" de banco de dados,
"inteligência de negócio" (BI) e "inteligência" em nomes de empresa.

### 3. `regula_IA_ferramenta_fornecedor`: o documento regula o uso de IA **pelo fornecedor para produzir o software**?

| Código | Quando usar |
|---|---|
| `sim` | Há cláusula que **autoriza, proíbe, limita, precifica** ou impõe condições ao uso de ferramentas de IA pelo fornecedor no desenvolvimento. Exemplos: quais dados ou código podem ser enviados a ferramentas de IA, quem paga licenças ou inferência, revisão humana ou rastreabilidade do código gerado por IA. |
| `nao` | Nenhuma cláusula desse tipo. Cláusulas gerais de LGPD, sigilo ou propriedade intelectual que não mencionam IA **não** contam. |

### 4. `produtividade_base`: existe **produtividade-base fixa**?

| Código | Quando usar |
|---|---|
| `sim` | O TR define um **índice de produtividade** comparado a uma **linha de base fixa** em pontos de função ou linhas de código por desenvolvedor ou dia (por exemplo, ICPTF/ICPLC, "produtividade-base de 0,58 PF/dia"), com meta ou efeito no pagamento. |
| `nao` | Não há linha de base desse tipo. Metas genéricas de "produtividade" sem base numérica fixa **não** contam. |

## Como preencher e entregar

As planilhas CSV não são editáveis dentro do Overleaf. Para preencher:
1. Na pasta `validacao`, selecione a sua planilha e baixe (ícone de download).
2. Abra no Excel ou no LibreOffice Calc com separador `;` e codificação UTF-8.
3. Preencha as colunas de código, `trecho_evidencia` e `observacoes`.
4. Salve como CSV com separador `;` (no Excel: *CSV UTF-8*) mantendo o mesmo nome.
5. Envie de volta pelo menu *Upload* do Overleaf, dentro da pasta `validacao`, substituindo o arquivo.

Avise o primeiro autor quando terminar. Tempo estimado: 4 a 6 horas para os 34 contratos.

## Cálculo da concordância (primeiro autor)

```
python fleiss_kappa.py codificador_A_referencia.csv codificador_B.csv codificador_C.csv
```

O script informa, por variável: o Fleiss' kappa, a concordância percentual (as três
pessoas iguais) e a lista de divergências para discussão. Depois do cálculo, as
divergências são resolvidas por consenso, e o artigo reporta os valores **antes** do
consenso.

Observação: se uma variável tiver uma única categoria para todos (por exemplo,
`regula_IA_ferramenta_fornecedor` = `nao` nos 34), o kappa não é definido (paradoxo da
prevalência). Nesse caso, reporte só a concordância percentual.
