# Estado do projeto: RE4 nativo no Xbox 360 (leon360 + mudancas nossas)

Escrito em 20/12/2026 para qualquer IA ou pessoa continuar o trabalho. Leia inteiro antes de mexer.

## Quem e o dono e como falar com ele
- Brasileiro, iniciante em C, usa o celular (Android, bateria baixa). Escreva em portugues simples, passo a passo, sem pessimismo.
- Xbox 360 RGH (Corona, retail-dash), roda XEX pelo Aurora, pendrive FAT32 + HD interno. Tem medo de brick/NAND.
- Regras dele: nao mexer em NAND; sem XeLL (tudo em XEX); avisar e explicar o motivo antes de mexer em arquivos principais; se nao tiver certeza de uma funcao do xsdk, dizer em vez de inventar.

## O que existe e funciona (testado no console dele)
- Repositorio dele: https://github.com/j74522823-cmd/Xex-fabrica- ("Jojo Engine"). Compila XEX por GitHub Actions (celular, sem PC).
- Compilador pronto: release `toolchain-xsdk` (GCC 15 PowerPC do xsdk). Nao recompilar sem necessidade (~17 min).
- **leon360** (https://github.com/dougieprishpreed/leon360): RE4 do GameCube (disco 1 debug G4BE08) nativo no 360, base CubeEvil4 de Andiweli. Compilado no nosso Actions e RODA: ~30 FPS, jogavel (ele matou o primeiro ganado).
- Branch `leon360-build`: workflow `leon360-build.yml` que gera `default.xex` (~5 min). Aplica `mods/laser_color.py` (mira laser VERDE; `RE4_LASER_COLOR=RRGGBB` ou `off` no `leon360.env`). Confirmado pelo usuario: verde perfeito.
- Branch `leon360-coop` (esta): alem da mira, aplica `mods/coop_spawn.py`: com `RE4_COOP=1` no `leon360.env`, cria um SEGUNDO Leon ao lado do primeiro (~3 s depois). Estado: aparece e e entendivel, mas "meio quebrado"; o usuario acertou dois inimigos com um tiro. Os dois usam o mesmo controle e compartilham estado global (vida, municao).
- Nosso proprio port (`re4/`, branch `re4-ctor-trace`) ainda cai antes do `main` (so tela preta). Ficou em segundo plano; o leon360 esta bem mais adiantado.

## Como compilar (do celular)
1. GitHub > Actions > workflow da branch (`leon360-build` ou `leon360-coop`) > rodar (push em `mods/**` ou `.github/workflows/leon360-build.yml` dispara).
2. Baixar o artefato `leon360-xex-<n>` (zip com `default.xex`).
3. No Xbox: pasta propria com `default.xex`, a ISO (qualquer nome; ele acha pelo conteudo; deve ser ISO inteira, sem compressao), e opcional `leon360.env` (arquivo de texto novo, linhas `CHAVE=VALOR`). Pastas `shaders` e `memcard` sao criadas/guardadas pelo jogo: nao apagar.
4. Logs gerados na mesma pasta: `leon360.log` (log do jogo, mostra memoria livre e FPS) e `default.log` (xsdk; linhas `fault:` mostram onde o jogo caiu).

## Como as mudancas funcionam (importante)
- O leon360 NAO carrega codigo do jogo no repositorio: `tools/prepare.py` gera uma arvore preparada (`/opt/leon360-xsdk/work/prep/tree`) e nossos scripts em `mods/` editam essa arvore por substituicao de texto exata. Se o trecho nao for achado exatamente 1 vez, o script avisa no log e o build segue sem a mudanca.
- Cuidado: o texto na arvore PREPARADA difere do codigo original do CubeEvil4 (ex.: o `pEm->move()` em `emMove` esta dentro de um `if` com `re4_quiet_shot_listen`). Para testar um mod localmente: clonar leon360 e CubeEvil4-Android (commit do `deps.txt`) e rodar `python3 tools/prepare.py --ce4 <CubeEvil4> --out <pasta>`; depois rodar o mod sobre `<pasta>/tree`. Nao ha compilador PowerPC fora do Actions.
- coop: `cEmMgr::construct` cria `cPlLeon` para id 0. O construtor de `cPlayer` faz `pPL = this`, entao `coop_spawn.py` guarda o Leon original e devolve `pPL` depois de `EmMgr.create(0)`. O segundo roda dentro de `emMove` (o player principal nao passa por la), trocando `pPL` temporariamente para ele mesmo durante o `move()` dele. `l360Second`/`l360Main` detectam sala nova (pPL muda).
- O jogo tem `Key` por jogador (keyConfig): proximo degrau e ligar o controle 2 ao segundo Leon.

## Numeros medidos (leon360.log do usuario, vila r100/r101)
- 30 FPS estaveis; logica ~7,5 ms + desenho ~8,2 ms por quadro; folga de ~5 ms.
- Memoria livre normal 77-137 MB; minimo 46 MB (quando o jogo reduz sozinho os orcamentos de textura).
- Resolucao interna: `L360_SCALE=1` no `leon360.env` baixa o custo da GPU (padrao 2x). Saida fixa 720p.

## Proximos degraus do coop (em ordem, testar cada um)
1. (feito, experimental) segundo Leon aparece. Falta: ver o `leon360.log` (linhas `coop:`) e a memoria livre depois.
2. Controle 2 move so o segundo Leon (ligar `Key` do segundo ao pad 2; o primeiro ignora o pad 2).
3. Segundo Leon com vida/arma/municao proprias (hoje compartilha `pG`).
4. Inimigos atacando os dois; camera que mostra os dois; so no fim tela dividida (custa ~2x desenho).
O usuario aceita loading maior e ate resolucao menor (700p/600p) se faltar GPU.

## Licenca (obrigatorio ao distribuir)
leon360 e GPL-3.0 ou posterior com termos extras do CubeEvil4: manter "CubeEvil4 by Andiweli" + https://github.com/Andiweli/CubeEvil4-Android onde mostrar creditos/avisos; dizer claramente que e versao modificada e por quem; nao usar o nome CubeEvil4 para promover. Pendente: tela de creditos no jogo e aviso no README. Nao distribua o XEX sem isso. Nenhum dado do jogo no repositorio.

## Outras coisas em andamento (nao RE4)
- Fabrica de XEX (`xex.yml`, `projetos/<nome>/main.c`, xsdk) funciona; `GUIA-PARA-IA.md` explica o xsdk.
- Ideias nao comecadas: PS2 (God Hand/PCSX2 antigo), emulador GBA com cabo link na rede, navegador.
- Antes de usar o Actions para outro projeto, copie o padrao de `GH_TOKEN`/`GH_REPO` no `env` (senao `gh` falha com HTTP 403).
