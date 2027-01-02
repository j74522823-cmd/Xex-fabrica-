# Plugin "RT bloqueado com LT, RB atira" para o kernel 2.0.17559.0.
# Tudo em assembly, sem usar registradores que o jogo precisa manter.
# XamInputGetState (816F14E8) passa a chamar "gancho".

	.section .text,"ax"

# DllMain(r3 = modulo, r4 = motivo): 1 = carregando
	.globl entrada
entrada:
	cmpwi %r4,1
	bne ok
	# so instala se as 4 instrucoes forem exatamente as esperadas
	lis %r6,0x816F
	ori %r6,%r6,0x14E8
	lwz %r7,0(%r6)
	lis %r8,0x7D88
	ori %r8,%r8,0x02A6
	cmpw %r7,%r8
	bne falha
	lwz %r7,4(%r6)
	lis %r8,0x4803
	ori %r8,%r8,0xBED1
	cmpw %r7,%r8
	bne falha
	lwz %r7,8(%r6)
	lis %r8,0x9421
	ori %r8,%r8,0xFF60
	cmpw %r7,%r8
	bne falha
	lwz %r7,12(%r6)
	lis %r8,0x3BC0
	cmpw %r7,%r8
	bne falha
	# monta: lis r11 / ori r11 / mtctr r11 / bctr
	lis %r9,gancho@h
	ori %r9,%r9,gancho@l
	lis %r7,0x3D60
	rlwimi %r7,%r9,16,16,31
	lis %r8,0x616B
	rlwimi %r8,%r9,0,16,31
	lis %r10,0x7D69
	ori %r10,%r10,0x03A6
	lis %r11,0x4E80
	ori %r11,%r11,0x0420
	stw %r7,0(%r6)
	stw %r8,4(%r6)
	stw %r10,8(%r6)
	stw %r11,12(%r6)
	dcbst 0,%r6
	addi %r7,%r6,12
	dcbst 0,%r7
	sync
	icbi 0,%r6
	icbi 0,%r7
	sync
	isync
ok:
	li %r3,1
	blr
falha:
	li %r3,0
	blr

# r3 = controle, r4 = flags, r5 = estado
gancho:
	mflr %r12
	stw %r12,-8(%r1)
	stwu %r1,-112(%r1)
	stw %r5,96(%r1)
	bl original
	cmpwi %r3,0
	bne fim
	lwz %r5,96(%r1)
	cmpwi %r5,0
	beq fim
	# RB sempre atira; RT so vale com o LT solto e acima de 87
	lhz %r6,4(%r5)		# botoes
	lbz %r7,6(%r5)		# LT
	lbz %r4,7(%r5)		# RT
	andi. %r8,%r6,0x0200	# RB apertado?
	bne cheio
	cmplwi %r7,30		# LT apertado: RT bloqueado
	bgt zerar
	cmplwi %r4,87
	bgt cheio
zerar:
	li %r4,0
	b guardar
cheio:
	li %r4,255
guardar:
	rlwinm %r6,%r6,0,23,21	# tira o RB, o jogo so ve o RT
	sth %r6,4(%r5)
	stb %r4,7(%r5)
fim:
	addi %r1,%r1,112
	lwz %r12,-8(%r1)
	mtlr %r12
	blr

# as 4 instrucoes originais; o "bl" vira chamada absoluta para 8172D3BC
original:
	mflr %r12
	lis %r11,0x8172
	ori %r11,%r11,0xD3BC
	mtctr %r11
	bctrl
	stwu %r1,-160(%r1)
	li %r30,0
	lis %r12,0x816F
	ori %r12,%r12,0x14F8
	mtctr %r12
	bctr

	.section .data,"aw"
	.long 0
	.long 0x445A3035	# "DZ05"
