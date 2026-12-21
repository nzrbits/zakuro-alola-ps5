// SPDX-License-Identifier: GPL-3.0-or-later
//! A small, read-only cartridge window for the Alola console profile.
//! Keep the executable and directory tables contiguous. RomFS streaming can
//! then use bounded reads, including at the end of a 4 GiB cartridge.
use std::fs::File;
use std::io::{self, Read, Seek, SeekFrom};
use std::path::Path;
use std::sync::Mutex;

const BOOT: usize = 8 * 1024 * 1024;
const PAGE: usize = 64 * 1024;
const SLOTS: usize = 8;

struct Pages {
    file: File,
    tags: [Option<usize>; SLOTS],
    bytes: Vec<u8>,
}

pub(super) struct Card {
    pub(super) boot: Vec<u8>,
    pub(super) len: usize,
    pages: Mutex<Pages>,
}

impl Card {
    pub(super) fn open(path: &Path) -> io::Result<Self> {
        let mut file = File::open(path)?;
        let len = usize::try_from(file.seek(SeekFrom::End(0))?)
            .map_err(|_| io::Error::other("cartridge size out of range"))?;
        file.seek(SeekFrom::Start(0))?;
        let mut boot = vec![0; BOOT.min(len)];
        for chunk in boot.chunks_mut(256 * 1024) {
            file.read_exact(chunk)?;
        }
        Ok(Self {
            boot,
            len,
            pages: Mutex::new(Pages {
                file,
                tags: [None; SLOTS],
                bytes: vec![0; SLOTS * PAGE],
            }),
        })
    }

    pub(super) fn read(&self, mut at: usize, mut dst: &mut [u8]) -> io::Result<()> {
        if at > self.len || dst.len() > self.len - at {
            return Err(io::Error::from(io::ErrorKind::UnexpectedEof));
        }
        if at < self.boot.len() {
            let n = dst.len().min(self.boot.len() - at);
            dst[..n].copy_from_slice(&self.boot[at..at + n]);
            at += n;
            dst = &mut dst[n..];
        }
        if dst.is_empty() {
            return Ok(());
        }
        let mut pages = self
            .pages
            .lock()
            .map_err(|_| io::Error::other("card cache unavailable"))?;
        let Pages { file, tags, bytes } = &mut *pages;
        while !dst.is_empty() {
            let number = at / PAGE;
            let slot = number % SLOTS;
            let start = number * PAGE;
            let page = &mut bytes[slot * PAGE..(slot + 1) * PAGE];
            if tags[slot] != Some(number) {
                tags[slot] = None;
                let count = PAGE.min(self.len - start);
                file.seek(SeekFrom::Start(start as u64))?;
                file.read_exact(&mut page[..count])?;
                tags[slot] = Some(number);
            }
            let skip = at - start;
            let n = dst.len().min(PAGE - skip);
            dst[..n].copy_from_slice(&page[skip..skip + n]);
            at += n;
            dst = &mut dst[n..];
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    #[test]
    fn large_sparse_cartridge_and_corrupt_offsets() {
        // A sparse file exercises the 4 GiB boundary without a retail image.
        let path = std::env::temp_dir().join(format!("zakuro-window-{}", std::process::id()));
        let mut file = File::create_new(&path).unwrap();
        let size = (1usize << 32) + 37;
        file.set_len(size as u64).unwrap();
        let samples = [
            (BOOT - 2, b"boot"),
            (BOOT + PAGE - 1, b"page"),
            (BOOT + PAGE * SLOTS - 1, b"evic"),
            (size - 39, b"wide"),
            (size - 4, b"tail"),
        ];
        for (offset, marker) in samples {
            file.seek(SeekFrom::Start(offset as u64)).unwrap();
            file.write_all(marker).unwrap();
        }
        drop(file);
        let card = Card::open(&path).unwrap();
        std::fs::remove_file(path).unwrap();
        assert_eq!(card.boot.len(), BOOT);
        assert_eq!(card.len, size);
        for (offset, marker) in samples.into_iter().chain(samples.into_iter().rev()) {
            let mut out = [0; 4];
            card.read(offset, &mut out).unwrap();
            assert_eq!(&out, marker);
        }
        card.read(size, &mut []).unwrap();
        for offset in [size - 1, size, usize::MAX] {
            let mut out = [0; 2];
            assert_eq!(
                card.read(offset, &mut out).unwrap_err().kind(),
                io::ErrorKind::UnexpectedEof
            );
        }
    }
}
