// SPDX-License-Identifier: GPL-3.0-or-later
// Fade the audible transition, keep feeding samples so the playback clock
// remains stable. The guest still computes sound during fast-forward.
pub struct Gain {
    level: i32,
}
impl Default for Gain {
    fn default() -> Self {
        Self { level: 160 }
    }
}
impl Gain {
    pub fn apply(&mut self, samples: &mut [[i16; 2]], muted: bool) {
        if !muted && self.level == 160 {
            return;
        }
        for pair in samples {
            self.level = if muted {
                (self.level - 1).max(0)
            } else {
                (self.level + 1).min(160)
            };
            for v in pair {
                *v = (i32::from(*v) * self.level / 160) as i16;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn audio_envelope() {
        let mut g = Gain::default();
        let mut b = [[i16::MIN, i16::MAX]; 200];
        g.apply(&mut b, true);
        assert_eq!(b[199], [0, 0]);
        assert!(b[0][1] > 0);
        let mut q = [[100, -100]; 200];
        g.apply(&mut q, false);
        assert_eq!(q[199], [100, -100]);
        assert!(q.windows(2).all(|p| p[0][0] <= p[1][0]));
    }
}
