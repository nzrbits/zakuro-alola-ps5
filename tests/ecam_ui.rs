// SPDX-License-Identifier: GPL-3.0-or-later
// Verify the actual HUD meshes offline, with the same Zakuro overlay types.
#[path = "../src/ecam_pad.rs"]
mod ecam_pad;
#[path = "../build/source/zakuro/crates/zakuro-core/src/ecam_ui.rs"]
mod ecam_ui;
use ecam_pad::{Layout, State};
use ecam_ui::Ui;

#[test]
fn menu_sizes_and_all_choices() {
    let mut ui = Ui::default();
    let mut s = State::new(Layout::Large, false);
    assert!(ui
        .render(&s, (1920, 1080), [None; 3], Some(false), true, true)
        .is_none());
    s.menu = true;
    let mut uploads = 0;
    for (w, h) in [(1280, 720), (1920, 1080), (3840, 2160), (2560, 1440)] {
        for row in 0..ecam_pad::MENU_ROWS {
            for cpu in [false, true] {
                for next in [false, true] {
                    for interpolate in [None, Some(false), Some(true)] {
                        s.row = row;
                        s.confirm_quit = row == ecam_pad::MENU_ROWS - 1;
                        s.layout = s.layout.cycle(false);
                        s.swap = next;
                        let o = ui
                            .render(&s, (w, h), [None; 3], interpolate, cpu, next)
                            .unwrap();
                        uploads += o.textures.len();
                        for t in o.textures {
                            assert_eq!(t.size, [1024, 1336]);
                            assert_eq!(t.pixels.len(), 1024 * 1336 * 4);
                            assert!(t
                                .pixels
                                .chunks_exact(4)
                                .all(|p| p[..3].iter().all(|c| *c <= p[3])));
                        }
                        assert_eq!(o.meshes.len(), 1);
                        let m = &o.meshes[0];
                        assert_eq!(m.clip, [0, 0, w, h]);
                        assert!(m.indices.iter().all(|i| (*i as usize) < m.vertices.len()));
                        for v in &m.vertices {
                            let [x, y] = v.position;
                            assert!(x >= 0. && y >= 0. && x <= w as f32 && y <= h as f32);
                            assert!(v.uv.iter().all(|p| (0.0..=1.0).contains(p)));
                        }
                    }
                }
            }
        }
    }
    assert_eq!(uploads, 1);
}

#[test]
fn counters_and_cursor() {
    let mut s = State::new(Layout::Large, true);
    let mut ui = Ui::default();
    s.cursor = Some((42, 20));
    for values in [
        [None; 3],
        [Some(0), Some(0), Some(0)],
        [Some(30), Some(30), Some(100)],
        [Some(60), Some(0), Some(98)],
    ] {
        let hud = ui
            .render(&s, (1920, 1080), values, Some(true), true, true)
            .unwrap();
        let m = &hud.meshes[0];
        assert!(m.vertices.len() >= 20);
        assert!(m.indices.iter().all(|i| (*i as usize) < m.vertices.len()));
        for v in &m.vertices {
            assert!(v.uv.iter().all(|p| (0.0..=1.0).contains(p)));
        }
        let cursor = &m.vertices[m.vertices.len() - 4..];
        // The touch point is the centre of a sprite that can overlap the edge.
        let cx = (cursor[0].position[0] + cursor[2].position[0]) * 0.5;
        let cy = (cursor[0].position[1] + cursor[2].position[1]) * 0.5;
        assert!((cx - 1642.0).abs() < 0.01 && (cy - 800.0).abs() < 0.01);
    }
}
