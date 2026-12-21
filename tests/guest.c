/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Synthetic input only. Never executes player-supplied code on the build host. */
#include "recomp.h"
#include <stdio.h>
extern const Entry recomp_entries[];
extern const uint32_t recomp_entry_count;
int main(void) {
    if (recomp_entry_count!=1 || recomp_entries[0].address!=0x00100000u) return 1;
    Context cpu={0};
    cpu.budget=100;
    cpu.r[14]=0x100040u;
    cpu.r[15]=0x100000u;
    uint32_t ret=recomp_entries[0].code(&cpu);
    if(cpu.r[0]!=42 || ret!=cpu.r[14] || cpu.r[15]!=ret || cpu.budget!=97) return 2;
    puts("OK. ARM test returned 42 and consumed three guest instructions on the build host.");
    return 0;
}
