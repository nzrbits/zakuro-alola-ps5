// SPDX-License-Identifier: GPL-3.0-or-later
//! One immutable texture for the PS5 pause screen, cursor and optional local counters.
use super::ecam_pad::{Layout, State};
use zakuro_gpu::backend::{Overlay, OverlayMesh, OverlayTexture, OverlayVertex};
const TEX: u64 = 74;
const W: u32 = 1024;
const H: u32 = 1336;
const PIXELS: &[u8; (W * H * 4) as usize] = include_bytes!("pause.rgba");

struct Sprites {
    mesh: OverlayMesh,
}
impl Sprites {
    fn quad(&mut self, src: [u32; 4], dst: [f32; 4], tint: [u8; 4]) {
        let [x, y, w, h] = dst;
        if w <= 0. || h <= 0. {
            return;
        }
        let [u, v, a, b] = src;
        debug_assert!(u + a <= W && v + b <= H);
        let start = self.mesh.vertices.len() as u32;
        for (i, j) in [(0, 0), (1, 0), (1, 1), (0, 1)] {
            self.mesh.vertices.push(OverlayVertex {
                position: [x + w * i as f32, y + h * j as f32],
                uv: [(u + a * i) as f32 / W as f32, (v + b * j) as f32 / H as f32],
                color: tint,
            });
        }
        self.mesh
            .indices
            .extend([0, 1, 2, 2, 3, 0].map(|idx| start + idx));
    }
    fn sprite(&mut self, src: [u32; 4], x: f32, y: f32, scale: f32) {
        self.quad(
            src,
            [x, y, scale * src[2] as f32, scale * src[3] as f32],
            [255; 4],
        );
    }
    fn number(&mut self, end: f32, y: f32, scale: f32, value: Option<u32>) {
        let mut v = value.unwrap_or(0).min(999);
        for i in 1..=3 {
            let d = if value.is_some() { v % 10 } else { 10 };
            self.sprite(
                [d * 32 + 2, 982, 32, 42],
                end - 24. * scale * i as f32,
                y,
                scale,
            );
            v /= 10;
            if v == 0 {
                break;
            }
        }
    }
}

#[derive(Default)]
pub struct Ui {
    uploaded: bool,
}

impl Ui {
    pub fn render(
        &mut self,
        s: &State,
        (w, h): (u32, u32),
        numbers: [Option<u32>; 3],
        interpolation: Option<bool>,
        cpu_now: bool,
        cpu_next: bool,
    ) -> Option<Overlay> {
        if !s.menu && !s.show_meter && s.cursor.is_none() {
            return None;
        }
        let mut overlay = Overlay::default();
        if !self.uploaded {
            overlay.textures.push(OverlayTexture {
                id: TEX,
                offset: None,
                size: [W, H],
                pixels: PIXELS.to_vec(),
                linear: true,
            });
            self.uploaded = true;
        }
        let mut b = Sprites {
            mesh: OverlayMesh {
                texture: TEX,
                clip: [0, 0, w, h],
                vertices: Vec::with_capacity(48),
                indices: Vec::with_capacity(72),
            },
        };
        let scale = (w as f32 / 1200.).min(h as f32 / 1080.);
        if s.menu {
            let left = (w as f32 - 840. * scale) / 2.;
            let top = (h as f32 - 818. * scale) / 2.;
            let x = |n: f32| left + n * scale;
            let y = |n: f32| top + n * scale;
            b.quad(
                [996, 5, 8, 8],
                [0., 0., w as f32, h as f32],
                [3, 9, 16, 136],
            );
            b.sprite([2, 2, 840, 818], left, top, scale);
            b.quad(
                [2, 830, 760, 60],
                [
                    x(40.),
                    y(201. + 69. * s.row as f32),
                    760. * scale,
                    60. * scale,
                ],
                [54; 4],
            );
            let mut draw = |row: u32, id: u32| {
                b.sprite(
                    [2 + 324 * (id % 3), 1040 + 58 * (id / 3), 314, 50],
                    x(472.),
                    y(206. + row as f32 * 69.),
                    scale,
                )
            };
            draw(
                1,
                if s.swap && s.layout == Layout::Large {
                    8
                } else {
                    s.layout as u32
                },
            );
            draw(2, 4 + s.swap as u32);
            draw(3, interpolation.map_or(6, |a| 4 + a as u32));
            draw(4, 4 + s.show_meter as u32);
            draw(
                5,
                match (cpu_now, cpu_next) {
                    (true, true) => 9,
                    (false, false) => 10,
                    (false, true) => 11,
                    (true, false) => 12,
                },
            );
            if s.confirm_quit {
                draw(6, 7);
            }
        } else {
            if s.show_meter {
                let z = scale * 0.88;
                let anchor = (w as f32 - 760. * z) / 2.;
                b.sprite([2, 904, 760, 68], anchor, 16. * z, z);
                for (i, end) in [175., 418., 704.].into_iter().enumerate() {
                    b.number(anchor + end * z, 29. * z, z, numbers[i]);
                }
            }
            if let (Some((a, bottom)), Some(r)) = (s.cursor, s.layout.screens(w, h, s.swap)[1]) {
                let x = r.x as f32 + (a as f32 / 319.) * (r.w.saturating_sub(1)) as f32;
                let y = r.y as f32 + (bottom as f32 / 239.) * (r.h.saturating_sub(1)) as f32;
                b.sprite(
                    [380, 976, 56, 56],
                    x - 22.4 * scale,
                    y - 22.4 * scale,
                    scale * 0.8,
                );
            }
        }
        if !b.mesh.indices.is_empty() {
            overlay.meshes.push(b.mesh);
        }
        Some(overlay)
    }
}
