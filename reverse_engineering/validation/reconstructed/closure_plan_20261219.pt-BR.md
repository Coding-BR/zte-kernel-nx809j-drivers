# Como concluir a reconstrução dos drivers NX809J

## Estado observado

O inventário do snapshot de origem contém 24 árvores com candidatos. O
mapa é uma medida de cobertura estrutural. A aprovação semântica e a
validação no aparelho exigem evidências adicionais.

A comparação somente leitura de 2026-12-19 encontrou 12 hashes iguais às
referências, 7 diferentes e 5 arquivos não encontrados em
`/vendor_dlkm/lib/modules`. A ausência nesse diretório não comprova ausência
no aparelho. Alguns módulos podem vir de outras partições.

O kernel ativo informou `6.12.38-android16-OP-WILD`. A configuração de
referência do repositório identifica `6.12.23`. A comparação foi de arquivos
no diretório consultado. Ela não identifica todos os módulos carregados nem
certifica compatibilidade com o kernel ativo.

O relatório está em
`reverse_engineering/validation/reconstructed/live_stock_comparison_20261219.json`.
O snapshot usado está identificado pelo commit dentro do relatório.

## Ordem de trabalho

1. Definir a versão alvo e preservar uma referência por módulo. Para o
   aparelho atual, obter a configuração, os símbolos e os módulos
   correspondentes ao kernel e à ROM escolhidos. Verificar primeiro as sete
   diferenças por seção ELF, símbolos e versões. Hash diferente pode resultar
   de empacotamento ou assinatura. Localizar os cinco módulos ausentes nas
   partições de origem antes de classificá-los.
2. Separar os alvos por identidade do stock e do kernel. Os 12 arquivos
   iguais podem reaproveitar a análise de código, com nova verificação de
   ABI, KMI, CRC, dependências e configuração do kernel. Registrar as
   referências por hash.
3. Priorizar `zte_tpd`. No snapshot de origem, o manifesto ainda tem 34
   entradas `HARDENED_STOCK_DEVIATION` em 367 funções. Revisar as diferenças
   deliberadas de ciclo de vida e chamadas com evidências stock. O relatório
   de status citado no snapshot conta 35. Reconciliar essa diferença antes
   de promover o candidato. A auditoria também registra divergências de
   imports no build completo.
4. Para cada função, comparar Ghidra/P-Code, Assembly, relocations, KCFI e
   layouts. Executar análise Joern e testes diretos com sanitizadores quando
   aplicáveis. Conservar desvios explícitos e sua justificativa. Revisar
   concorrência, referências, callbacks e caminhos de erro com revisão
   independente.
5. Sincronizar fontes e mapas com o snapshot de compilação Docker. Fazer
   dois builds limpos com a mesma toolchain e configuração. Comparar
   conteúdo de execução, metadados, exports, imports e versões. Registrar os
   hashes e os gates pendentes. A imagem e o volume Docker originais do
   protocolo não estavam disponíveis nesta estação e precisam ser
   restaurados ou reproduzidos antes desse passo.
6. Planejar validação física separada para cada classe de risco, com
   recuperação preparada. Drivers de reboot, energia e firmware exigem
   atenção especial. Manter o candidato fora do aparelho até a revisão de
   compatibilidade e do plano de retorno.

## Repetir a comparação de arquivos

Com o aparelho autorizado no ADB e o repositório na revisão desejada, executar
na raiz do projeto com um caminho de saída novo.

~~~powershell
python workspace_tools/reconstruction_pipeline/audit_live_stock.py --output live_stock_local.json
~~~

O script consulta somente o kernel e hashes no diretório informado pelo
próprio script. Ele não carrega módulos e não grava no aparelho. O relatório
não inclui o identificador ADB. Para múltiplos dispositivos, use `--serial`
para selecionar um deles. O identificador permanece fora do relatório.
