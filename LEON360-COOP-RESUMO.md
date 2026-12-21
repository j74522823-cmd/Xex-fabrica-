# Mini resumo: coop de 2 Leons no RE4 nativo (Xbox 360)

Para passar a outra IA. Detalhes completos: `LEON360-COOP-ESTADO.md` (mesmo repo). Atualizado em 20/12/2026.

## Contexto em 5 linhas
- Usuario brasileiro, iniciante, so tem celular; fala portugues simples, sem pessimismo. Xbox 360 RGH rodando XEX pelo Aurora.
- Repo: https://github.com/j74522823-cmd/Xex-fabrica- (GitHub Actions compila o XEX; baixar artefato `leon360-xex-<n>` do run).
- Base: https://github.com/dougieprishpreed/leon360 (RE4 GameCube debug G4BE08 nativo no 360; GPL-3+, base CubeEvil4 de Andiweli). Roda ~30 FPS. Nossas mudancas ficam em `mods/*.py` (editam a arvore preparada por texto exato; se um trecho nao for achado 1 vez o script aborta e avisa).
- Branch atual de trabalho: `leon360-coop-diag` (tem tudo de `leon360-coop` + logs). Workflow: `.github/workflows/leon360-build.yml` (~5 min).
- Teste no console: `default.xex` novo + ISO + `leon360.env` com `RE4_COOP=1`. Logs: `leon360.log`, `default.log`.

## O que ja funciona (testado pelo usuario)
- Mira laser verde (`mods/laser_color.py`, `RE4_LASER_COLOR=RRGGBB|off`).
- Segundo Leon aparece ao lado (`mods/coop_spawn.py`: `EmMgr.create(0)`, devolve `pPL`, roda dentro de `emMove` trocando `pPL` e o `Key` global).
- Controle 2 do Xbox vai so para o 2o Leon (`mods/pad2.py` + `l360ReadPad2`): atira e usa faca sem copiar o 1o.

## Licoes aprendidas (nao repita)
- O jogo usa `Key` GLOBAL (de `Joy[0]`) para o jogador. Para o 2o Leon: trocar `Key` durante o `move()` dele e calcular os bits de direcao do analogico (JOY_SUP/SDOWN/SLEFT/SRIGHT, gatilhos L/R, substick) como `PadRead` faz.
- NAO alimentar `Joy[1]`: o jogo tem debug la (camera livre, menu de debug com Back). Controle 2 le direto do snapshot (`re4_pad2_snapshot`).
- A mira (`PlWepLockCtrl` e `cPlWep::lockMove` em `src/game/pl_wep.cpp`) le `Joy[0]` direto: trocado por `l360AimJoy()` (usa `l360Joy2` quando `pPL` e o 2o Leon). `repCtr` e static compartilhado.
- O controle principal e o PRIMEIRO controle Xbox conectado: ligar primeiro o do jogador 1.
- Para testar um mod localmente: `python3 tools/prepare.py --ce4 <CubeEvil4 no commit do deps.txt> --out <dir>` e rodar o mod em `<dir>/tree`. Compilar de verdade so no Actions (sem GCC PowerPC local).

## Pendente / ideias (ordem sugerida)
1. (feito, usuario confirmou "mira perfeita") mira do 2o Leon, run 50712924460.
1b. Morte: quando o Leon 1 morre e volta ao checkpoint a sala e refeita, `pPL` muda e o tick recria o 2o Leon depois de ~90 quadros (esperado funcionar, ainda NAO testado). Se o 2o Leon morrer/sumir sozinho, hoje nao volta; ideia: `RE4_COOP_RESPAWN=1` recria depois de alguns segundos (e `0` = modo realista). O 2o Leon nao e alvo dos inimigos e usa a vida compartilhada `pG->pl_life`.
2. Camera: so existe uma (`CamCtrl`, `cam_qfps.cpp` usa `pPL`, `Key.substick`); alterna quando os Leons ficam perto. Emprestar a camera de mira a quem esta mirando, antes de tela dividida.
3. Inimigos reconhecerem o 2o Leon (hoje so miram `pPL`; usuario gosta do modo "ghost"; ideia: opcao `RE4_COOP_ENEMIES`; comecar pelo ganado comum, grupos se dividindo entre os dois).
4. Inventario e vida proprios do 2o Leon (estado global `pG`; telas de inventario so leem `Joy[0]`).
5. Tela de creditos/licenca (obrigatoria ao distribuir): "CubeEvil4 by Andiweli" + link, aviso de versao modificada.
Usuario aceita loading maior e resolucao menor (700p/600p). `L360_SCALE=1` no `leon360.env` reduz custo de GPU.
