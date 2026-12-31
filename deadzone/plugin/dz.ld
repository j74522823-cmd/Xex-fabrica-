OUTPUT_FORMAT("elf32-powerpc")
ENTRY(entrada)
SECTIONS
{
	. = 0x91D81000;
	.text : { *(.text) }
	. = 0x91D82000;
	.data : { *(.data) }
	/DISCARD/ : { *(.comment .note.* .gnu.attributes) }
}
