# Calor extremo nas cidades, 1983 a 2016

MVP da disciplina Análise de Dados e Boas Práticas, PUC-Rio.
Autor: Wallace Urbano Da Silva Moraes.

## O que o trabalho investiga

- **H1:** as cidades com os maiores aumentos no número anual de dias de calor extremo também tiveram os maiores aumentos na exposição da população?
- **H2:** contar cada dia no ano civil em que ele ocorreu, em vez de atribuí-lo ao ano de início do evento, altera as tendências das cidades?

## Como executar

Abra `MVP_Analise_Dados_Wallace_Moraes.ipynb` no Google Colab e use **Ambiente de execução > Executar tudo**. O notebook lê os dados deste repositório; não precisa de conta, senha ou envio de arquivos.

Para executar no computador: `pip install -r requirements.txt jupyter` e abra o notebook.

## Conteúdo

| Caminho | Conteúdo |
|---|---|
| `MVP_Analise_Dados_Wallace_Moraes.ipynb` | Relatório e análise |
| `dados/wbgtmax28_anual_calendario.csv.gz` | Painel anual, WBGT acima de 28 °C: 373.116 linhas, 10.974 centros |
| `dados/wbgtmax30_anual_calendario.csv.gz` | Painel anual, WBGT acima de 30 °C: 303.518 linhas, 8.927 centros |
| `dados/wbgtmax32_anual_calendario.csv.gz` | Painel anual, WBGT acima de 32 °C: 174.488 linhas, 5.132 centros |
| `scripts/` | Preparação dos painéis a partir da base original |
| `requirements.txt` | Bibliotecas e versões |

O dicionário das variáveis está na seção 2.2 do notebook.

## Origem dos dados

Os painéis derivam da base [UHE-Daily v1](https://doi.org/10.7927/fq7g-ny13), de Tuholske e colaboradores (2021), publicada pela NASA/SEDAC sob licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Alterações feitas: contagem dos dias por ano civil e recálculo da exposição com a população do mesmo ano. As colunas publicadas pelos autores foram mantidas nos arquivos.

O ZIP original tem 1,94 GB e não está no repositório. Os scripts registram como os painéis foram gerados; não são necessários para executar o notebook.
