# WebCast360

Receptor HTTP experimental para Xbox 360 (XEX), integrado à XEX Fábrica.

## Estado atual

**Etapa 1 — comunicação pela rede local.**

- Abre um servidor HTTP TCP na porta `8080`.
- Exibe no log do console o endereço que deve ser aberto no celular.
- Serve uma página de controle em `http://IP-DO-XBOX:8080/`.
- Implementa `GET /status` e `POST /play`.
- Recebe e valida URLs HTTP/HTTPS e registra o recebimento no log.

## Limitações explícitas

Esta versão **não reproduz vídeos ainda**. O endpoint `/play` apenas confirma o recebimento da URL. Não há navegador moderno, extrator de sites, decodificador ou player integrado nesta etapa.

Próximas etapas planejadas:
1. Testar o acesso à página a partir de um celular na mesma rede.
2. Integrar um player compatível com o Xbox 360 e validar primeiro MP4/H.264 com áudio AAC.
3. Avaliar HLS e seek/buffer após o primeiro formato funcionar.
4. Investigar separadamente como obter URLs diretas de sites. DRM e serviços protegidos não são prometidos.

## Compilação

A pasta usa o fluxo automático da XEX Fábrica: cada diretório em `projetos/` com `CMakeLists.txt` é compilado pelo XSDK.
