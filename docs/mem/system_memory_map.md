# Kernel Memory Map


Start address	    Size	Purpose
FFFFFFC000000000	128 GiB	Physical memory direct map
FFFFFFE000000000	64 GiB	vmalloc / ioremap
FFFFFFF000000000	62 GiB	Reserved for future use
FFFFFFFF80000000	2 GiB	Kernel image
