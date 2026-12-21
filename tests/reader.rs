// SPDX-License-Identifier: GPL-3.0-or-later
//! Open the synthetic fixtures through the exact loader used on PS5.
use std::path::PathBuf;
use zakuro_fs::Title;

fn input(ext: &str) -> PathBuf {
    PathBuf::from(std::env::var_os("ALOLA_FIXTURES").unwrap()).join(format!("probe.{ext}"))
}

#[test]
fn all_containers_read_the_same_executable() {
    for (ext, offset) in [
        ("3ds", 0x4000),
        ("cci", 0x4000),
        ("cxi", 0),
        ("cia", 0x3000),
    ] {
        let title = Title::load_alola_card(&input(ext)).unwrap();
        assert_eq!(title.program_id(), 0x0004_0000_0ff3_de00);
        assert_eq!(title.ncch_offset(), offset);
        let code = title.code().unwrap();
        assert_eq!(code.len(), 12);
        assert_eq!(code[8..], 0xe12f_ff1e_u32.to_le_bytes());
        let mut signature = [0; 4];
        title
            .image()
            .read_range(offset as usize + 0xa00, &mut signature)
            .unwrap();
        assert_eq!(&signature, b"IVFC");
        assert!(title.romfs.is_some());
    }
}

#[test]
fn truncated_and_oversized_regions_are_errors() {
    for name in ["short", "oversize", "outside", "invalid"] {
        assert!(Title::load_alola_card(&input(name)).is_err(), "{name}");
    }
}
