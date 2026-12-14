# Explicit identification step. Use only after the user has confirmed wiring,
# target power and the deliberate hardware BOOT/restart procedure.
# No flash bank, firmware read, SRAM algorithm, reset, resume or unlock command.

proc keebdeck_read_stable {address width label} {
    set first [lindex [read_memory $address $width 1] 0]
    set second [lindex [read_memory $address $width 1] 0]
    if {$first != $second} {
        error "$label is unstable; protection/identity is not established"
    }
    return $first
}

proc keebdeck_identify_boot {} {
    global KEEBDECK_TARGET
    init
    targets $KEEBDECK_TARGET
    halt 1000
    wait_halt 1000

    # Factory identification locations used by the existing STM32F0 driver.
    # OpenOCD stm32f1x.c:747-750,844-852 at commit b9ed84ca01e370968f472e88f12feb59438556a8.
    set idcode [keebdeck_read_stable 0x40015800 32 DBGMCU_IDCODE]
    echo [format "KEEBDECK_IDCODE=0x%08x" $idcode]
    if {($idcode & 0x0fff) != 0x445} {
        error "Unexpected STM32 device identity; expected STM32F04x DEV_ID 0x445"
    }

    set flash_kib [keebdeck_read_stable 0x1ffff7cc 16 FLASH_SIZE]
    echo "KEEBDECK_FLASH_KIB=$flash_kib"
    if {$flash_kib != 32} {
        error "Unexpected physical flash size; expected 32 KiB for STM32F042G6"
    }

    # RM0091 sections 3.5.7/3.5.9: OBR bits2:1=RDPRT, bit0=OPTERR.
    # Only an unambiguous loaded level 0 and matching physical RDP/nRDP pass.
    # https://www.st.com/resource/en/reference_manual/dm00031936.pdf
    set obr [keebdeck_read_stable 0x4002201c 32 FLASH_OBR]
    echo [format "KEEBDECK_FLASH_OBR=0x%08x" $obr]
    if {($obr & 0x7) != 0} {
        error "Read protection is active or option-byte load status is invalid; STOP, no unlock"
    }
    set rdp_pair [keebdeck_read_stable 0x1ffff800 16 RDP_nRDP]
    echo [format "KEEBDECK_RDP_PAIR=0x%04x" $rdp_pair]
    if {$rdp_pair != 0x55aa} {
        error "RDP/nRDP is not the expected level-0 pair 0x55AA; STOP, no unlock"
    }

    # Observe the stopped PC without presuming a boot-ROM address range.
    set registers [get_reg {pc}]
    echo "KEEBDECK_PC=[dict get $registers pc]"
    echo "KEEBDECK_IDENTIFICATION_OK RDP_LEVEL=0 CPU_HALTED=1 FIRMWARE_NOT_READ=1"
}

proc keebdeck_backup_boot {directory} {
    global KEEBDECK_TARGET
    if {![file isdirectory $directory]} {
        error "Backup directory must already exist"
    }
    foreach pass {1 2} {
        # Revalidate identity and protection before every full flash read.
        # No flash driver or target-side RAM algorithm is used by dump_image.
        if {[$KEEBDECK_TARGET curstate] ne "halted"} {
            error "CPU is not halted; backup stopped"
        }
        set idcode [keebdeck_read_stable 0x40015800 32 DBGMCU_IDCODE]
        set flash_kib [keebdeck_read_stable 0x1ffff7cc 16 FLASH_SIZE]
        set obr [keebdeck_read_stable 0x4002201c 32 FLASH_OBR]
        if {($idcode & 0x0fff) != 0x445 || $flash_kib != 32 || ($obr & 0x7) != 0} {
            error "Identity, flash size or protection changed; backup stopped"
        }
        set rdp_pair [keebdeck_read_stable 0x1ffff800 16 RDP_nRDP]
        if {$rdp_pair != 0x55aa} {
            error "RDP/nRDP is not unambiguously level 0; backup stopped"
        }
        set flash_path [file join $directory "flash-read${pass}.bin"]
        set options_path [file join $directory "options-read${pass}.bin"]
        if {[file exists $flash_path] || [file exists $options_path]} {
            error "Refusing to overwrite an existing backup"
        }
        dump_image $flash_path 0x08000000 32768
        dump_image $options_path 0x1ffff800 16
        echo "KEEBDECK_BACKUP_READ_OK PASS=$pass"
    }
}

if {[info exists KEEBDECK_IDENTIFY_LIBRARY] && $KEEBDECK_IDENTIFY_LIBRARY} {
    return
}

if {[catch {
    keebdeck_identify_boot
    if {[info exists ::env(KEEBDECK_BACKUP_DIRECTORY)]} {
        keebdeck_backup_boot $::env(KEEBDECK_BACKUP_DIRECTORY)
    }
} reason]} {
    echo "KEEBDECK_IDENTIFICATION_STOP: $reason"
    shutdown error
}
shutdown
