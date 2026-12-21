// SPDX-License-Identifier: GPL-3.0-or-later
// An entirely local pad/TV/sound test. Does not touch the 3DS emulation.
pub const WIDTH: usize = 1280;
pub const HEIGHT: usize = 720;
const PICTURE: &[u8; WIDTH * HEIGHT * 4] = include_bytes!("testbild.rgba");
pub struct TestScreen {
    pub image: Vec<u8>,
    held: [u8; 4],
    x_was_down: bool,
}
impl TestScreen {
    pub fn new() -> Self {
        Self {
            image: PICTURE.to_vec(),
            held: [0; 4],
            x_was_down: false,
        }
    }
    pub fn tick(&mut self, keys: [bool; 4], audio: bool) -> bool {
        for (i, key) in keys.iter().enumerate() {
            if *key {
                self.held[i] = 15;
            } else {
                self.held[i] = self.held[i].saturating_sub(1);
            }
            let color = match (self.held[i], i, audio) {
                (_, 3, false) => [255, 139, 92, 255],
                (0, _, _) => [99, 125, 140, 255],
                _ => [113, 255, 197, 255],
            };
            for y in 520..=540usize {
                for x in 317..=337usize {
                    let d = x.abs_diff(327).pow(2) + y.abs_diff(530).pow(2);
                    if d > 89 {
                        continue;
                    }
                    let n = (x + 280 * i + y * WIDTH) * 4;
                    self.image[n..n + 4].copy_from_slice(&color);
                }
            }
        }
        let play = audio && keys[3] && !self.x_was_down;
        self.x_was_down = keys[3];
        play
    }
}
// Gentle 180 ms two-note sound in the core's input sample rate.
// Queue after resampling stays below the 12288-stereo-frame capacity.
pub fn tone() -> Vec<[i16; 2]> {
    (0..5891)
        .map(|i| {
            let t = i as f64 / 32728.498;
            let env = ((i.min(5890 - i) as f64) / 440.).clamp(0., 1.);
            let sine = |freq: f64| (std::f64::consts::TAU * t * freq).sin();
            let value = (env * (2400. * sine(523.25) + 1150. * sine(659.25))) as i16;
            [value, value]
        })
        .collect()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn indicators_and_tone_edge() {
        let mut screen = TestScreen::new();
        assert_eq!(screen.image.len(), WIDTH * HEIGHT * 4);
        for i in 0..4 {
            let at = (530 * WIDTH + 327 + 280 * i) * 4;
            assert_eq!(screen.image[at..at + 4], [99, 125, 140, 255]);
        }
        assert!(screen.tick([true; 4], true));
        assert!(!screen.tick([true; 4], true));
        let at = (530 * WIDTH + 327) * 4;
        assert_eq!(screen.image[at..at + 4], [113, 255, 197, 255]);
        for _ in 0..15 {
            assert!(!screen.tick([false; 4], true));
        }
        assert_eq!(screen.image[at..at + 4], [99, 125, 140, 255]);
        assert!(!screen.tick([true; 4], false));
    }
    #[test]
    fn soft_tone() {
        let t = tone();
        assert_eq!(t[0], [0, 0]);
        assert_eq!(t[t.len() - 1], [0, 0]);
        assert!(t.len() * 3 / 2 < 12288);
        assert!(t.iter().any(|s| s[0] > 3000));
        assert!(t.iter().all(|s| s[0] == s[1] && s[0].abs() <= 3550));
    }
}
