// SPDX-License-Identifier: GPL-3.0-or-later
//! Portable PS5 controls and screen geometry for the Alola profile.
//! Inputs are physical pad masks. None of the shortcuts send game actions.
pub const CREATE: u32 = 1;
pub const OPTIONS: u32 = 8;
pub const UP: u32 = 16;
pub const RIGHT: u32 = 32;
pub const DOWN: u32 = 64;
pub const LEFT: u32 = 128;
pub const L2: u32 = 0x100;
pub const R2: u32 = 0x200;
pub const L1: u32 = 0x400;
pub const R1: u32 = 0x800;
pub const TRIANGLE: u32 = 0x1000;
pub const CIRCLE: u32 = 0x2000;
pub const CROSS: u32 = 0x4000;
pub const SQUARE: u32 = 0x8000;
pub const TOUCH: u32 = 0x100000;
pub const MENU_ROWS: u8 = 7;

pub fn stick(x: u8, y: u8) -> [f32; 2] {
    let axis = |v: u8| ((v as f32 - 128.0) / 127.0).clamp(-1., 1.);
    let (a, b) = (axis(x), -axis(y));
    let r = (a * a + b * b).sqrt();
    if r <= 0.15 {
        return [0., 0.];
    }
    let scale = ((r - 0.15) / 0.85).min(1.0) / r;
    [a * scale, b * scale]
}

pub fn sensors(a: [f32; 3], w: [f32; 3]) -> ([f32; 3], [f32; 3]) {
    let clamp = |v: f32, limit: f32| {
        if v.is_finite() {
            v.clamp(-limit, limit)
        } else {
            0.
        }
    };
    let g = [a[0], -a[1], a[2]].map(|x| clamp(x, 8.0));
    let rate = [-w[0], w[1], -w[2]].map(|x| clamp(x.to_degrees(), 1800.));
    (g, rate)
}

/// 3DS HID bits, including the New 3DS shoulder buttons.
pub fn hid(pad: u32) -> u32 {
    let map = [
        CROSS, CIRCLE, CREATE, OPTIONS, RIGHT, LEFT, UP, DOWN, R1, L1, SQUARE, TRIANGLE, 0, 0, L2,
        R2,
    ];
    map.into_iter()
        .enumerate()
        .fold(0, |v, (i, key)| v | (((pad & key != 0) as u32) << i))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rect {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
}
pub type Screens = [Option<Rect>; 2];

/// ECAM order, independent of which display currently takes the large area.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Layout {
    Stacked,
    Single,
    Large,
    Pair,
}
impl Layout {
    pub fn from_setting(value: u8) -> Self {
        match value {
            1 => Self::Stacked,
            2 => Self::Pair,
            3 => Self::Single,
            _ => Self::Large,
        }
    }
    pub fn setting(self) -> u8 {
        [1, 3, 4, 2][self as usize]
    }
    pub fn cycle(self, back: bool) -> Self {
        [Self::Stacked, Self::Single, Self::Large, Self::Pair]
            [(self as usize + if back { 3 } else { 1 }) % 4]
    }
    pub fn screens(self, w: u32, h: u32, swap: bool) -> Screens {
        let (a, b) = if swap { (320, 400) } else { (400, 320) };
        let (cw, ch, bw, bh) = match self {
            Self::Stacked => (400, 480, b, 240),
            Self::Single => (a, 240, 0, 0),
            Self::Large => (a + b / 4, 240, b / 4, 60),
            Self::Pair => (a + b, 240, b, 240),
        };
        let scale = (w as f32 / cw as f32).min(h as f32 / ch as f32);
        let total_w = ((cw as f32 * scale) as u32).min(w);
        let total_h = ((ch as f32 * scale) as u32).min(h);
        let scale = total_h as f32 / ch as f32;
        let f = |v: u32| (v as f32 * scale) as u32;
        let x = (w - total_w) / 2;
        let y = (h - total_h) / 2;
        let large = Rect {
            x: x + if self == Self::Stacked {
                total_w / 2 - f(a) / 2
            } else {
                0
            },
            y,
            w: f(a),
            h: f(240),
        };
        let small = match self {
            Self::Single => None,
            Self::Stacked => Some(Rect {
                x: x + total_w / 2 - f(bw) / 2,
                y: y + f(240),
                w: f(bw),
                h: f(bh),
            }),
            _ => Some(Rect {
                x: x + f(a),
                y: y + f(240) - f(bh),
                w: f(bw),
                h: f(bh),
            }),
        };
        if swap {
            [small, Some(large)]
        } else {
            [Some(large), small]
        }
    }
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    #[default]
    None,
    Layout,
    Interpolation,
    Meter,
    Vertex,
    Quit,
}

pub struct State {
    pub layout: Layout,
    pub swap: bool,
    pub cursor: Option<(u16, u16)>,
    pub menu: bool,
    pub row: u8,
    pub confirm_quit: bool,
    pub show_meter: bool,
    previous: u32,
    suppressed: u32,
    clicked: u64,
    touch_until: u64,
    chord: bool,
    touched: bool,
    position: (u16, u16),
}

#[derive(Default)]
pub struct Output {
    pub raw: u32,
    pub touch: Option<(u16, u16)>,
    pub event: Event,
}

impl Output {
    /// This evaluates the filtered pad mask. A chord must never request turbo.
    pub fn speed(&self, user_codes_active: bool) -> u32 {
        if self.raw & R1 != 0 && !user_codes_active {
            2
        } else {
            1
        }
    }
}

impl State {
    pub fn new(layout: Layout, show_meter: bool) -> Self {
        Self {
            layout,
            swap: false,
            cursor: None,
            menu: false,
            row: 0,
            confirm_quit: false,
            show_meter,
            previous: 0,
            suppressed: 0,
            clicked: 0,
            touch_until: 0,
            chord: false,
            touched: false,
            position: (0, 0),
        }
    }
    fn cycle(&mut self, back: bool) -> Event {
        self.layout = self.layout.cycle(back);
        Event::Layout
    }
    pub fn sample(&mut self, now: u64, raw: u32, finger: Option<(u16, u16)>) -> Output {
        let mut out = Output::default();
        let pressed = raw & !self.previous;
        let was = self.previous;
        self.previous = raw;
        self.suppressed &= raw;
        let click = raw & TOUCH != 0;
        if pressed & TOUCH != 0 {
            self.clicked = now;
            self.chord = false;
            self.touched = false;
            self.touch_until = 0;
        }
        let shortcut = |key| click && raw & key != 0 && pressed & (TOUCH | key) != 0;
        if shortcut(OPTIONS) {
            self.menu = !self.menu;
            self.row = 0;
            self.confirm_quit = false;
            self.suppressed |= raw;
            self.chord = true;
            self.cursor = None;
            self.touch_until = 0;
            return out;
        }
        if self.menu {
            self.suppressed |= raw;
            self.chord = true;
            self.cursor = None;
            if pressed & CIRCLE != 0 {
                if self.confirm_quit {
                    self.confirm_quit = false;
                } else {
                    self.menu = false;
                }
            } else if pressed & (UP | DOWN) != 0 {
                self.row =
                    (self.row + if pressed & UP != 0 { MENU_ROWS - 1 } else { 1 }) % MENU_ROWS;
                self.confirm_quit = false;
            } else if pressed & (LEFT | RIGHT | CROSS) != 0 {
                let accept = pressed & CROSS != 0;
                match self.row {
                    0 if accept => self.menu = false,
                    1 => out.event = self.cycle(pressed & LEFT != 0),
                    2 => self.swap = !self.swap,
                    3 => out.event = Event::Interpolation,
                    4 => {
                        self.show_meter = !self.show_meter;
                        out.event = Event::Meter;
                    }
                    5 => out.event = Event::Vertex,
                    6 if accept => {
                        if self.confirm_quit {
                            out.event = Event::Quit;
                        } else {
                            self.confirm_quit = true;
                        }
                    }
                    _ => {}
                }
            }
            return out;
        }
        if click {
            self.suppressed |= raw & (OPTIONS | L1 | R1 | SQUARE | TRIANGLE);
            if shortcut(L1) {
                self.swap = !self.swap;
                self.chord = true;
            } else if shortcut(R1) {
                out.event = self.cycle(false);
                self.chord = true;
            }
            if raw & (SQUARE | TRIANGLE) != 0 {
                self.chord = true;
            }
        } else if was & TOUCH != 0 && !self.chord && !self.touched {
            self.touch_until = now.saturating_add(80);
        }
        out.raw = raw & !(self.suppressed | TOUCH);
        let touching = (click && !self.chord && now.saturating_sub(self.clicked) >= 150)
            || now < self.touch_until;
        self.touched |= touching;
        if let Some((x, y)) = finger {
            self.position = (
                (u32::from(x.min(1919)) * 320 / 1920) as u16,
                (u32::from(y.min(1079)) * 240 / 1080) as u16,
            );
        }
        let visible = self.layout != Layout::Single || self.swap;
        self.cursor =
            (visible && finger.is_some() && !(click && self.chord)).then_some(self.position);
        out.touch = (visible && touching).then_some(self.position);
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn state() -> State {
        State::new(Layout::Large, false)
    }
    #[test]
    fn tv() {
        assert_eq!(
            Layout::Large.screens(3840, 2160, false),
            [
                Some(Rect {
                    x: 0,
                    y: 120,
                    w: 3200,
                    h: 1920
                }),
                Some(Rect {
                    x: 3200,
                    y: 1560,
                    w: 640,
                    h: 480
                })
            ]
        );
        assert_eq!(
            Layout::Large.screens(1920, 1080, false),
            [
                Some(Rect {
                    x: 0,
                    y: 60,
                    w: 1600,
                    h: 960
                }),
                Some(Rect {
                    x: 1600,
                    y: 780,
                    w: 320,
                    h: 240
                })
            ]
        );
        assert_eq!(
            Layout::Large.screens(1920, 1080, true),
            [
                Some(Rect {
                    x: 1455,
                    y: 810,
                    w: 450,
                    h: 270
                }),
                Some(Rect {
                    x: 15,
                    y: 0,
                    w: 1440,
                    h: 1080
                })
            ]
        );
    }
    #[test]
    fn geometry() {
        let mut l = Layout::Large;
        for _ in 0..4 {
            assert_eq!(Layout::from_setting(l.setting()), l);
            assert_eq!(l.cycle(true).cycle(false), l);
            for swapped in [false, true] {
                for (w, h) in [
                    (1280, 720),
                    (1920, 1080),
                    (3840, 2160),
                    (2560, 1440),
                    (640, 480),
                ] {
                    let rects = l.screens(w, h, swapped);
                    for r in rects.iter().flatten() {
                        assert!(r.x + r.w <= w && r.y + r.h <= h && r.w > 0 && r.h > 0);
                    }
                    if let [Some(a), Some(b)] = rects {
                        assert!(
                            a.x + a.w <= b.x
                                || b.x + b.w <= a.x
                                || a.y + a.h <= b.y
                                || b.y + b.h <= a.y
                        );
                    } else {
                        assert_eq!(l, Layout::Single);
                    }
                }
            }
            l = l.cycle(false);
        }
        assert_eq!(l, Layout::Large);
    }
    #[test]
    fn buttons() {
        for (physical, guest) in [
            (CROSS, 1),
            (CIRCLE, 2),
            (SQUARE, 1024),
            (TRIANGLE, 2048),
            (L1, 0x200),
            (R1, 0x100),
            (L2, 1 << 14),
            (R2, 1 << 15),
            (CREATE, 4),
            (OPTIONS, 8),
        ] {
            assert_eq!(hid(physical), guest);
        }
        assert_eq!(hid(0xffff), 0xcfff);
        assert_eq!(hid(TOUCH), 0);
    }
    #[test]
    fn chords() {
        let mut s = state();
        assert_eq!(s.sample(1, TOUCH | R1, None).event, Event::Layout);
        assert_eq!(s.layout, Layout::Pair);
        assert_eq!(s.sample(9, TOUCH | R1, None).event, Event::None);
        assert_eq!(s.sample(150, R1, None).raw, 0);
        assert_eq!(s.sample(160, 0, None).touch, None);
        assert_eq!(s.sample(170, R1 | L1, None).raw, L1 | R1);
        s.sample(190, 0, None);
        assert_eq!(s.sample(200, TOUCH | L1, None).raw, 0);
        assert!(s.swap);
        assert_eq!(s.sample(230, 0, None).touch, None);
    }
    #[test]
    fn fast_forward_is_exclusive() {
        let mut s = state();
        assert_eq!(s.sample(0, R1, None).speed(false), 2);
        assert_eq!(s.sample(16, R1, None).speed(true), 1);
        assert_eq!(s.sample(32, 0, None).speed(false), 1);
        assert_eq!(s.sample(48, TOUCH | R1, None).speed(false), 1);
        assert_eq!(s.sample(64, R1, None).speed(false), 1);
        s.sample(80, 0, None);
        s.sample(96, TOUCH | OPTIONS, None);
        assert!(s.menu);
        assert_eq!(s.sample(112, R1, None).speed(false), 1);
    }
    #[test]
    fn touch() {
        let mut s = state();
        assert_eq!(s.sample(0, 0, Some((975, 550))).touch, None);
        assert_eq!(s.sample(10, TOUCH, Some((1919, 1079))).touch, None);
        assert_eq!(s.sample(30, 0, None).touch, Some((319, 239)));
        assert_eq!(s.sample(110, 0, None).touch, None);
        s.sample(170, TOUCH, None);
        assert_eq!(
            s.sample(325, TOUCH, Some((960, 540))).touch,
            Some((160, 120))
        );
        assert_eq!(s.sample(350, 0, None).touch, None);
        s.layout = Layout::Single;
        assert_eq!(s.sample(400, TOUCH, Some((1, 1))).touch, None);
        assert_eq!(s.sample(590, TOUCH, None).touch, None);
    }
    #[test]
    fn menu() {
        let mut s = state();
        s.sample(0, TOUCH | OPTIONS, None);
        assert!(s.menu);
        s.sample(10, 0, None);
        s.sample(30, UP, None);
        assert_eq!(s.row, 6);
        s.sample(40, 0, None);
        assert_eq!(s.sample(50, CROSS, None).event, Event::None);
        assert!(s.confirm_quit);
        assert_eq!(s.sample(60, CROSS, None).event, Event::None);
        s.sample(70, 0, None);
        assert_eq!(s.sample(80, CROSS, None).event, Event::Quit);
        assert_eq!(s.sample(90, CIRCLE, None).event, Event::None);
        s.sample(100, 0, None);
        s.sample(110, CIRCLE, None);
        assert!(!s.menu);
        assert_eq!(s.sample(120, CIRCLE, None).raw, 0);
        s.sample(130, 0, None);
        assert_eq!(s.sample(140, CIRCLE, None).raw, CIRCLE);
    }
    #[test]
    fn analog() {
        assert_eq!(stick(147, 128), [0., 0.]);
        assert!(stick(148, 128)[0] > 0.);
        assert_eq!(stick(128, 0), [0., 1.]);
        let [x, y] = stick(255, 255);
        assert!((x * x + y * y - 1.).abs() < 0.0001);
        let (a, w) = sensors([1., 2., 3.], [0., 1., -1.]);
        assert_eq!(a, [1., -2., 3.]);
        assert!(w[1] > 57.0 && w[2] > 57.0);
    }
}
