# LEON360 v32 experimental

Base: v31 (acumulada sobre v26). Não altera a branch principal.

Durante o move do P2, com RE4_COOP_WEP2=1, salva/restaura weapon_no, weapon_type e bullet_type. Sem a variável, mantém o comportamento da v31.

Limitações: não isola o módulo da arma, seus buffers, ponteiros, HUD, vida, inventário ou recarga. A troca de arma pelo D-pad e a maleta ainda usam caminhos compartilhados. Não é uma solução completa de armas independentes.

Status: código gerado; compilação e teste no Xbox não verificados. Não há garantia de ausência de crash. Testar com cópia dos saves e manter a versão anterior disponível.

Registro: adicionada troca de três campos globais no entorno do move do P2, com restauração ao sair. Nenhuma alteração intencional nas funcionalidades anteriores.
