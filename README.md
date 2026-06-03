# SIPJ-V1

Sistema Inteligente de Producao Juridico-Policial.

## Finalidade

O SIPJ-V1 e um ambiente local de apoio a analise e producao de pecas juridico-policiais. Ele consolida ocorrencia, oitivas, antecedentes e outros textos, realiza tipificacao penal preliminar e prepara pecas para revisao, edicao, copia e posterior insercao no sistema oficial da PCDF.

Este sistema nao substitui o sistema oficial da PCDF. A assinatura, protocolo, exportacao formal e atos oficiais continuam ocorrendo no ambiente institucional competente.

## Como abrir

Execute o arquivo:

`Abrir_SIPJ.bat`

Depois acesse:

`http://127.0.0.1:8000/#painel`

## Estrutura

`frontend` - tela do painel.

`backend` - servidor local e regras de processamento.

`backend/app/prompts` - prompts das pecas e da tipificacao penal.

`referencias` - modelos e documentos de referencia.

`storage` - textos e pecas geradas localmente.

## Pecas configuradas

- Despacho Ordinatorio
- Relatorio Final
- Representacao Preventiva
- Deliberacao do Delegado Historico
- Checklist de Pendencias

## Observacao sobre IA

A estrutura ja esta preparada para uso com IA generativa. A versao atual ainda possui partes simuladas/localmente programadas. Para obediencia rigorosa aos prompts, o proximo passo tecnico e conectar um provedor de IA ao backend.

## Trabalho pelo Codex

O Codex pode continuar sendo usado para evoluir este projeto: ajustar interface, melhorar prompts, conectar IA, revisar pecas, testar fluxos e organizar a pasta.
