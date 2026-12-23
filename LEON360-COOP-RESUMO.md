# Mini resumo: coop de 2 Leons no RE4 nativo (Xbox 360)

Para passar a outra IA. Detalhes completos: `LEON360-COOP-ESTADO.md` (mesmo repo). Atualizado em 23/12/2026.

## Contexto em 5 linhas
- Usuario brasileiro, iniciante, so tem celular; fala portugues simples, sem pessimismo. Xbox 360 RGH rodando XEX pelo Aurora.
- Repo: https://github.com/j74522823-cmd/Xex-fabrica- (GitHub Actions compila o XEX; baixar artefato `leon360-xex-<n>` do run).
- Base: https://github.com/dougieprishpreed/leon360 (RE4 GameCube debug G4BE08 nativo no 360; GPL-3+, base CubeEvil4 de Andiweli). Roda ~30 FPS. Nossas mudancas ficam em `mods/*.py` (editam a arvore preparada por texto exato; se um trecho nao for achado 1 vez o script aborta e avisa).
- Branches (cada uma e cumulativa sobre a anterior): `leon360-build` (so mira verde) -> `leon360-coop` (2o Leon + pad2; OUTRA IA tambem empurrou commits aqui: sempre `git fetch` e olhe o historico antes) -> `leon360-coop-diag` (+ logs, mira do 2o Leon, respawn; run 50719164129, versao SEGURA) -> `leon360-coop-maleta` (+ controle 2 abre maleta/mapa; run 50720177758, TESTADA, funciona). Depois, a partir da maleta: `leon360-coop-arma` (corrige o crash de descartar arma; run 50797953080, TESTADA, sem crash) e a partir dela, em PARALELO e separadas: `leon360-coop-dpad` (D-pad troca rapida, run 50801149067), `leon360-coop-inv2` (maleta propria copiada, run 50801389344, TESTADA parcialmente) e `leon360-coop-2armas` (arma propria por Leon, experimento; run 51319287683, compilou, XEX gerado, AINDA NAO testada no console). `leon360-coop-itens` (2o Leon pega item pela ActBtn) e so reserva. Workflow: `.github/workflows/leon360-build.yml` (~5 min).
- Teste no console: `default.xex` novo + ISO + `leon360.env` com `RE4_COOP=1`. Logs: `leon360.log`, `default.log`.

## O que ja funciona (testado pelo usuario)
- Mira laser verde (`mods/laser_color.py`, `RE4_LASER_COLOR=RRGGBB|off`).
- Segundo Leon aparece ao lado (`mods/coop_spawn.py`: `EmMgr.create(0)`, devolve `pPL`, roda dentro de `emMove` trocando `pPL` e o `Key` global).
- Controle 2 do Xbox vai so para o 2o Leon (`mods/pad2.py` + `l360ReadPad2`): atira e usa faca sem copiar o 1o.

- Respawn do 2o Leon (~5 s depois de morrer): funciona (log `coop: segundo Leon morreu/sumiu` e `criado`).
- Controle 2 abre maleta/mapa, e o 2o Leon pega item dropado e confirma.
- Crash "descartar arma e voltar = Aurora" (sem fault no log, o jogo sai sozinho) CORRIGIDO na `leon360-coop-arma`: depois que o modulo da arma muda, o 2o Leon refaz a tabela com `weaponInit()` (o jogo recarregava a arma so para o Leon principal).
- Maleta propria (`inv2`): copia do `ItemMgr` trocada durante o `move()` do 2o Leon e enquanto o controle 2 esta com a tela aberta. Itens e municao separados; a arma na mao ainda era UMA so.

## Licoes aprendidas (nao repita)
- O jogo tem UM modulo de arma ligado por vez (buffer `WEP_DATA_ADDR`, registro `WepReadModule`, ponteiros `WeaponInitFunc`/`WeaponMoveFunc`/`ObjInitFunc[0x40]`, `pG->pWep`) e ler do disco bloqueia; por isso trocar de arma a cada quadro e inviavel. A `2armas` tenta DOIS modulos com buffer proprio e troca a "foto" desses ponteiros so durante o move do 2o Leon. Riscos: modulos com bss usam o `WepReadModule` global como area fixa; efeitos (`EspDataRelease(EFF_WEPxx)`) sao por tipo de arma.
- Teste no console da `2armas`: com o controle 2 equipar na maleta uma arma DIFERENTE da do Leon 1; ver se o Leon 1 mantem a dele e se descartar no 2 nao afeta o 1. Log: `coop: segundo Leon agora tem arma propria`. `RE4_COOP_2ARMAS=0` e `RE4_COOP_INV=0` desligam.
- O jogo usa `Key` GLOBAL (de `Joy[0]`) para o jogador. Para o 2o Leon: trocar `Key` durante o `move()` dele e calcular os bits de direcao do analogico (JOY_SUP/SDOWN/SLEFT/SRIGHT, gatilhos L/R, substick) como `PadRead` faz.
- NAO alimentar `Joy[1]`: o jogo tem debug la (camera livre, menu de debug com Back). Controle 2 le direto do snapshot (`re4_pad2_snapshot`).
- A mira (`PlWepLockCtrl` e `cPlWep::lockMove` em `src/game/pl_wep.cpp`) le `Joy[0]` direto: trocado por `l360AimJoy()` (usa `l360Joy2` quando `pPL` e o 2o Leon). `repCtr` e static compartilhado.
- O controle principal e o PRIMEIRO controle Xbox conectado: ligar primeiro o do jogador 1.
- Para testar um mod localmente: `python3 tools/prepare.py --ce4 <CubeEvil4 no commit do deps.txt> --out <dir>` e rodar o mod em `<dir>/tree`. Compilar de verdade so no Actions (sem GCC PowerPC local).

## Pendente / ideias (ordem sugerida)
1. (feito, usuario confirmou "mira perfeita") mira do 2o Leon, run 50712924460.
1c. (feito no codigo, NAO testado) `RE4_COOP_RESPAWN` (padrao 1; 0 = realista): o tick detecta `!l360Second->isAlive()`, loga `coop: segundo Leon morreu/sumiu` e recria em ~5 s. Risco conhecido: slot do pool pode ser reaproveitado por um inimigo antes da deteccao. Ideia do usuario: sempre que um Leon morrer recriar, e nunca deixar dois.
1d. (feito, NAO testado) maleta: `l360PadHook()` (chamada no fim de `PadRead`) calcula o Key do controle 2 todo quadro; `l360SubClaim()` (em `SubScreenCall`) deixa o controle 2 abrir maleta/mapa e vira dono (`l360SubOwner=2`, `Key = l360Key2` enquanto aberta). Itens e vida continuam compartilhados (`pG`).
1b. Morte: quando o Leon 1 morre e volta ao checkpoint a sala e refeita, `pPL` muda e o tick recria o 2o Leon depois de ~90 quadros (esperado funcionar, ainda NAO testado). Se o 2o Leon morrer/sumir sozinho, hoje nao volta; ideia: `RE4_COOP_RESPAWN=1` recria depois de alguns segundos (e `0` = modo realista). O 2o Leon nao e alvo dos inimigos e usa a vida compartilhada `pG->pl_life`.
2. Camera: so existe uma (`CamCtrl`, `cam_qfps.cpp` usa `pPL`, `Key.substick`); alterna quando os Leons ficam perto. Emprestar a camera de mira a quem esta mirando, antes de tela dividida.
3. Inimigos reconhecerem o 2o Leon (hoje so miram `pPL`; usuario gosta do modo "ghost"; ideia: opcao `RE4_COOP_ENEMIES`; comecar pelo ganado comum, grupos se dividindo entre os dois).
4. Vida propria do 2o Leon (a maleta ja e propria na `inv2`; vida continua `pG->pl_life` compartilhada). Fundir `dpad` + `inv2` + `2armas` num so XEX depois que cada uma for testada sozinha (o D-pad tem que usar o 2o modulo quando o controle 2 aperta). Mercador: ver se compra a mesma arma 2 vezes (nao verificado).
5. Tela de creditos/licenca (obrigatoria ao distribuir): "CubeEvil4 by Andiweli" + link, aviso de versao modificada.
Usuario aceita loading maior e resolucao menor (700p/600p). `L360_SCALE=1` no `leon360.env` reduz custo de GPU.
