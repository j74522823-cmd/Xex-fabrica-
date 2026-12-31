// Testador de zona morta do RT (xsdk). So le o controle e desenha na tela.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "xsdk/gpu.h"
#include "xsdk/kernel.h"
#include "xsdk/present.h"
#include "xsdk/text.h"

// Ignora ate 'zona' e reescala o resto para 0..255
static uint32_t filtra(uint32_t v, uint32_t zona)
{
	if (v <= zona)
		return 0;
	return (v - zona) * 255 / (255 - zona);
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

	// So leitura: acha XamInputGetState dentro do xam.xex e copia as 4 primeiras instrucoes
	HANDLE xam = 0;
	void *funcao = 0;
	uint32_t w[4] = { 0 };
	if (XexGetModuleHandle("xam.xex", &xam) == ERROR_SUCCESS &&
		NT_SUCCESS(XexGetProcedureAddress(xam, 0x191, &funcao)) && funcao) {
		const volatile uint32_t *p = funcao;
		for (int i = 0; i < 4; i++)
			w[i] = p[i];
	}
	char info[160];
	snprintf(info, sizeof info, "Kernel %u.%u.%u.%u  Funcao %08X\n%08X %08X %08X %08X",
		XboxKrnlVersion->major, XboxKrnlVersion->minor, XboxKrnlVersion->build, XboxKrnlVersion->qfe,
		(unsigned)(uintptr_t)funcao, (unsigned)w[0], (unsigned)w[1], (unsigned)w[2], (unsigned)w[3]);

	uint32_t zona = 86, pico = 0, antes = 0;
	uint32_t oscilou = 0, furou = 0;
	bool mexendo = false, passando = false;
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
		if (novo & INPUT_GAMEPAD_A)
			pico = oscilou = furou = 0;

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
		if (rt > zona && !passando)
			furou++;
		passando = rt > zona;

		uint32_t address;
		if (!NT_SUCCESS(xsdk_present_begin(&address, 5000)))
			break;
		xsdk_gpu_set_target(width, height);

		char tela[256];
		snprintf(tela, sizeof tela,
			"RT cru:    %u\nFiltrado:  %u\nZona:      %u\nPico:      %u\nOscilou:   %u\nFurou:     %u",
			(unsigned)rt, (unsigned)filtra(rt, zona), (unsigned)zona, (unsigned)pico,
			(unsigned)oscilou, (unsigned)furou);
		xsdk_text_draw(100, 80, 3, 0xFFFFFFFF, tela);
		xsdk_text_draw(100, 460, 2, 0xFFAAAAAA,
			"Cima/Baixo: muda a zona\nA: zera pico e contadores\nSTART + BACK: sair");
		xsdk_text_draw(100, 640, 2, 0xFF40FF40, info);
		if (!ligado)
			xsdk_text_draw(100, 590, 2, 0xFFFF4040, "Ligue o controle 1");

		// copia para a tela e limpa de preto para o proximo quadro
		xsdk_gpu_resolve(address, width, height, 0xFF000000);
		xsdk_present_end();
	}
	xsdk_text_close();
	xsdk_present_close();
	xsdk_gpu_close();
	return 0;
}
