# Root wrapper must validate image+backup and explicitly authorize overwrite.
# Reuse the same identity/protection gates as the non-destructive reader.
set KEEBDECK_IDENTIFY_LIBRARY 1
source scripts/openocd/identify-boot.tcl

proc keebdeck_read_binary {path} {
    set channel [open $path rb]
    fconfigure $channel -translation binary
    set result [read $channel]
    close $channel
    return $result
}

proc keebdeck_program_gate {} {
    global KEEBDECK_TARGET
    if {[$KEEBDECK_TARGET curstate] ne "halted"} { error "CPU must remain halted" }
    set id [keebdeck_read_stable 0x40015800 32 DBGMCU_IDCODE]
    set size [keebdeck_read_stable 0x1ffff7cc 16 FLASH_SIZE]
    set obr [keebdeck_read_stable 0x4002201c 32 FLASH_OBR]
    if {($id & 0x0fff) != 0x445 || $size != 32 || ($obr & 7) != 0} {
        error "Identity, flash bounds or protection not established; no write allowed"
    }
    if {[keebdeck_read_stable 0x1ffff800 16 RDP_nRDP] != 0x55aa} {
        error "RDP not unambiguously level 0; no unlock allowed"
    }
}

proc keebdeck_program_application {} {
    global KEEBDECK_PROGRAM_DIRECTORY KEEBDECK_PROGRAM_SIZE
    if {![info exists ::env(KEEBDECK_PROGRAM_PLAN)] || ![info exists ::env(KEEBDECK_ALLOW_STM32_OVERWRITE)] ||
        $::env(KEEBDECK_ALLOW_STM32_OVERWRITE) ne "1"} { error "Explicit overwrite authorization missing" }
    if {![regexp {^program-runs/[A-Za-z0-9_-]+/write-plan\.tcl$} $::env(KEEBDECK_PROGRAM_PLAN)]} {
        error "Unexpected program plan path"
    }
    source $::env(KEEBDECK_PROGRAM_PLAN)
    if {$KEEBDECK_PROGRAM_SIZE < 1024 || $KEEBDECK_PROGRAM_SIZE > 30720 || $KEEBDECK_PROGRAM_SIZE % 1024 != 0} {
        error "Erase/program range would exceed application page bounds"
    }
    set directory $KEEBDECK_PROGRAM_DIRECTORY
    set image [file join $directory firmware.bin]
    if {[file size $image] != $KEEBDECK_PROGRAM_SIZE} { error "Prepared image size changed" }
    keebdeck_identify_boot
    keebdeck_program_gate
    dump_image [file join $directory eeprom-before.bin] 0x08007800 2048
    dump_image [file join $directory options-before.bin] 0x1ffff800 16
    foreach name {eeprom options} {
        if {[keebdeck_read_binary [file join $directory ${name}-before.bin]] ne
            [keebdeck_read_binary [file join $directory expected-${name}.bin]]} {
            error "Current $name differs from verified original backup; no erase"
        }
    }

    # Use the existing STM32 flash loader after all guards have passed.
    # Like the upstream STM32 target, use temporary RAM without restoring it.
    # The board must be power-cycled before normal application execution.
    $::KEEBDECK_TARGET configure -work-area-phys 0x20000000 -work-area-size 4096 -work-area-backup 0
    # Each destructive operation has a fresh identity/protection gate.
    keebdeck_program_gate
    flash erase_address 0x08000000 $KEEBDECK_PROGRAM_SIZE
    keebdeck_program_gate
    flash write_bank keebdeck.flash $image 0
    keebdeck_program_gate
    dump_image [file join $directory readback.bin] 0x08000000 $KEEBDECK_PROGRAM_SIZE
    dump_image [file join $directory eeprom-after.bin] 0x08007800 2048
    dump_image [file join $directory options-after.bin] 0x1ffff800 16
    echo "KEEBDECK_PROGRAM_READBACK_READY CPU_HALTED=1 AUTOMATIC_RESTART=0"
}

if {[catch {keebdeck_program_application} reason]} {
    echo "KEEBDECK_PROGRAM_STOP: $reason"
    shutdown error
}
shutdown
