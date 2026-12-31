// Testador de zona morta do RT (xsdk). So le o controle e desenha na tela.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "xsdk/gpu.h"
#include "xsdk/kernel.h"
#include "xsdk/present.h"
#include "xsdk/text.h"

// Ignora ate 'zona'; de 'zona' ate 'fundo' vira 0..255
static uint32_t filtra(uint32_t v, uint32_t zona, uint32_t fundo)
{
	if (v <= zona)
		return 0;
	if (v >= fundo)
		return 255;
	return (v - zona) * 255 / (fundo - zona);
}

// O plugin (plugin/dz.s) fica em endereco fixo: zona em 91D82000 a marca "DZ02" e o fundo depois
#define ZONA_PLUGIN ((volatile uint32_t *)0x91D82000u)
#define FUNDO_PLUGIN ((volatile uint32_t *)0x91D82008u)
#define FUNCAO_CONTROLE ((const volatile uint32_t *)0x816F14E8u)

typedef NTSTATUS (*CarregaModulo)(const char *, uint32_t, uint32_t, HANDLE *);

static bool travado(void)
{
	// primeira instrucao trocada por "lis r11,0x91D8" = nosso gancho
	return XboxKrnlVersion->build == 17559 && FUNCAO_CONTROLE[0] == 0x3D6091D8u && ZONA_PLUGIN[1] == 0x445A3032u;
}

static const char *trava(uint32_t zona, uint32_t fundo)
{
	if (XboxKrnlVersion->build != 17559 || FUNCAO_CONTROLE[0] != 0x7D8802A6u)
		return "Nao travei: kernel diferente ou outro plugin ja usa o controle";
	HANDLE kernel = 0, plugin = 0;
	void *endereco = 0;
	if (XexGetModuleHandle("xboxkrnl.exe", &kernel) != ERROR_SUCCESS ||
		!NT_SUCCESS(XexGetProcedureAddress(kernel, 0x199, &endereco)) || !endereco)
		return "Nao achei XexLoadImage";
	static char erro[80];
	// O kernel so carrega plugin para thread "de sistema": tipo do processo (KTHREAD + 0x73) = 2
	// durante a chamada (xsdk, tests/exfat_load.c). r13 + 0x100 = thread atual.
	uint32_t pcr;
	__asm__ volatile("mr %0, 13" : "=r"(pcr));
	volatile uint8_t *tipo = (volatile uint8_t *)(uintptr_t)(*(volatile uint32_t *)(uintptr_t)(pcr + 0x100) + 0x73);
	uint8_t tipo_antes = *tipo;
	*tipo = 2;
	NTSTATUS st = ((CarregaModulo)endereco)("game:\\dzplugin.xex", 8, 0, &plugin);
	*tipo = tipo_antes;
	if (!NT_SUCCESS(st) || !travado()) {
		snprintf(erro, sizeof erro, "Falhou ao carregar dzplugin.xex: %08X", (unsigned)st);
		return erro;
	}
	if (ZONA_PLUGIN[0] != zona)
		*ZONA_PLUGIN = zona;
	*FUNDO_PLUGIN = fundo;
	return "Travado! Pode sair e abrir o jogo";
}

int main(void)
{
	uint32_t width = 0, height = 0;
	if (!NT_SUCCESS(xsdk_gpu_open()))
		return 1;
	if (!NT_SUCCESS(xsdk_present_open(XSDK_DISPLAY_720P, 2, 1, &width, &height)))
		return 1;
	if (!NT_SUCCESS(xsdk_text_open()))
		return 1;

	uint32_t fundo = 180;
	uint32_t zona = 82, pico = 0, antes = 0;
	uint32_t oscilou = 0, furou = 0;
	bool mexendo = false, passando = false;
	const char *aviso = "X: travar a zona nos jogos";
	if (travado()) {
		zona = ZONA_PLUGIN[0];
		fundo = FUNDO_PLUGIN[0];
		aviso = "Ja esta travado";
	}
	for (;;) {
		INPUT_STATE input = { 0 };
		bool ligado = XamInputGetState(0, 0, &input) == ERROR_SUCCESS;
		if (!ligado)
			input = (INPUT_STATE){ 0 };

		uint32_t agora = input.gamepad.buttons;
		uint32_t novo = agora & ~antes; // apertados neste quadro
		antes = agora;
		if ((agora & INPUT_GAMEPAD_START) && (agora & INPUT_GAMEPAD_BACK))
			break;
		if ((novo & INPUT_GAMEPAD_DPAD_UP) && zona < 250)
			zona++;
		if ((novo & INPUT_GAMEPAD_DPAD_DOWN) && zona > 0)
			zona--;
		if ((novo & INPUT_GAMEPAD_DPAD_RIGHT) && fundo < 255)
			fundo = fundo + 5 > 255 ? 255 : fundo + 5;
		if ((novo & INPUT_GAMEPAD_DPAD_LEFT) && fundo >= 5)
			fundo -= 5;
		if (fundo < zona + 10)
			fundo = zona + 10 > 255 ? 255 : zona + 10;
		if (novo & INPUT_GAMEPAD_A)
			pico = oscilou = furou = 0;

		if ((novo & INPUT_GAMEPAD_X) && !travado()) {
			aviso = trava(zona, fundo);
			pico = oscilou = furou = 0;
		}
		bool preso = travado();
		if (preso && ZONA_PLUGIN[0] != zona)
			*ZONA_PLUGIN = zona; // Cima/Baixo ajusta mesmo depois de travado
		if (preso && FUNDO_PLUGIN[0] != fundo)
			*FUNDO_PLUGIN = fundo;

		// travado, o RT que chega aqui ja vem filtrado pelo plugin
		uint32_t rt = input.gamepad.right_trigger;
		if (rt > pico)
			pico = rt;

		// conta uma oscilacao quando o RT sai do repouso; volta a contar depois que baixar
		if (!mexendo && rt > 10) {
			mexendo = true;
			oscilou++;
		} else if (mexendo && rt <= 5) {
			mexendo = false;
		}
		// conta quando passa da zona (chegaria no jogo)
		if (rt > (preso ? 0 : zona) && !passando)
			furou++;
		passando = rt > (preso ? 0 : zona);

		uint32_t address;
		if (!NT_SUCCESS(xsdk_present_begin(&address, 5000)))
			break;
		xsdk_gpu_set_target(width, height);

		char tela[256];
		snprintf(tela, sizeof tela,
			"%s%u\nFiltrado:  %u\nZona:      %u\nFundo:     %u\nPico:      %u\nOscilou:   %u\nFurou:     %u",
			preso ? "RT jogo:   " : "RT cru:    ",
			(unsigned)rt, (unsigned)(preso ? rt : filtra(rt, zona, fundo)), (unsigned)zona, (unsigned)fundo, (unsigned)pico,
			(unsigned)oscilou, (unsigned)furou);
		xsdk_text_draw(100, 80, 3, 0xFFFFFFFF, tela);
		xsdk_text_draw(100, 460, 2, 0xFFAAAAAA,
			"Cima/Baixo: muda a zona\nEsq/Dir: muda o fundo\nA: zera pico e contadores\nSTART + BACK: sair");
		xsdk_text_draw(100, 600, 2, 0xFF40FF40, aviso);
		if (!ligado)
			xsdk_text_draw(100, 30, 2, 0xFFFF4040, "Ligue o controle 1");

		// copia para a tela e limpa de preto para o proximo quadro
		xsdk_gpu_resolve(address, width, height, 0xFF000000);
		xsdk_present_end();
	}
	xsdk_text_close();
	xsdk_present_close();
	xsdk_gpu_close();
	return 0;
}
