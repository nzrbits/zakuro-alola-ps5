// SPDX-License-Identifier: GPL-3.0-or-later
//! Console adapter for the DualSense layout.
use super::{
    app, ecam_pad as keys, ecam_ui::Ui, report, set_app, InputState, PadState, Sample, System,
    VulkanPresenter,
};
use crate::services::hid::CONSOLE_MOTION;
use std::time::Instant;
use zakuro_gpu::backend::{Overlay, Viewport};
use zakuro_gpu::ScreenRef;

#[derive(Default)]
struct Counter {
    previous: Option<ScreenRef>,
    images: u32,
    extra: u32,
    since: Option<u64>,
    base: [u64; 3],
    values: [Option<u32>; 3],
}
impl Counter {
    fn update(&mut self, system: &System, ms: u64, now: Option<ScreenRef>, inserted: bool) {
        let instructions = [
            system.interpreted_instructions,
            system.recompiled_instructions,
            system.recompiled.as_ref().map_or(0, |lib| lib.fallbacks()),
        ];
        if now.is_some() && self.previous != now {
            self.images += 1;
        }
        self.previous = now;
        self.extra += inserted as u32;
        let Some(start) = self.since else {
            self.since = Some(ms);
            self.base = instructions;
            self.images = 0;
            self.extra = 0;
            return;
        };
        let elapsed = ms.saturating_sub(start);
        if elapsed < 1000 {
            return;
        }
        let rate = |n: u32| ((n as u64 * 1000 + elapsed / 2) / elapsed) as u32;
        let [interpreted, recomp, fallback] =
            std::array::from_fn(|i| instructions[i].saturating_sub(self.base[i]));
        let total = interpreted.saturating_add(recomp);
        // Guest instruction share, never CPU utilization. Do not write to the log.
        let native = (total > 0).then(|| {
            ((100. * recomp.saturating_sub(fallback) as f64 / total as f64).round() as u32).min(100)
        });
        self.values = [
            (now.is_some() || self.images != 0).then(|| rate(self.images)),
            Some(rate(self.extra)),
            native,
        ];
        self.since = Some(ms);
        self.base = instructions;
        self.images = 0;
        self.extra = 0;
    }
}

pub(super) struct Profile {
    state: keys::State,
    clock: Instant,
    ui: Ui,
    meters: Counter,
    vertex_cpu: bool,
    next_cpu: bool,
    speed: u32,
    user_codes_active: bool,
    interpolation: Option<bool>,
}
impl Profile {
    pub fn new(system: &System, cpu: bool) -> Self {
        let state = keys::State::new(
            keys::Layout::from_setting(app("layout")),
            app("show_fps") == 1,
        );
        let n = system.cheats.iter().filter(|x| x.enabled).count();
        report(&format!(
            "ECAM profile active, {n} enabled cheats, layout {}, vertex {}",
            state.layout as u8,
            if cpu { "CPU" } else { "GPU" }
        ));
        Self {
            state,
            clock: Instant::now(),
            ui: Ui::default(),
            meters: Counter::default(),
            vertex_cpu: cpu,
            next_cpu: cpu,
            speed: 1,
            user_codes_active: n > 0,
            interpolation: system
                .gpu
                .shows_directly()
                .then(|| system.gpu.interpolates()),
        }
    }
    pub fn speed(&self) -> u32 {
        self.speed
    }
    pub fn paused(&self) -> bool {
        self.state.menu
    }
    pub fn input(
        &mut self,
        sample: &Sample,
        system: &mut System,
        display: &mut VulkanPresenter,
    ) -> Option<InputState> {
        let ms = self.clock.elapsed().as_millis() as u64;
        let finger = (sample.touches != 0).then_some((sample.touch_x, sample.touch_y));
        let was_paused = self.state.menu;
        let out = self.state.sample(ms, sample.buttons, finger);
        if was_paused != self.state.menu {
            self.meters = Counter::default();
        }
        match out.event {
            keys::Event::Quit => return None,
            keys::Event::Layout => set_app("layout", self.state.layout.setting()),
            keys::Event::Meter => self.meters = Counter::default(),
            keys::Event::Vertex => {
                self.next_cpu = !self.next_cpu;
                set_app("vertex_cpu", self.next_cpu as u8);
            }
            keys::Event::Interpolation => {
                if let Some(old) = self.interpolation {
                    let active = system.set_interpolation(!old);
                    self.interpolation = if !old && !active { None } else { Some(active) };
                    self.meters = Counter::default();
                }
            }
            keys::Event::None => {}
        }
        let (w, h) = display.size();
        let boxes = self.state.layout.screens(w, h, self.state.swap);
        let viewports = boxes.map(|rect| {
            rect.map(|r| Viewport {
                x: r.x as f32,
                y: r.y as f32,
                width: r.w as f32,
                height: r.h as f32,
            })
        });
        display.set_screen_rects(Some(viewports));
        self.speed = 1;
        if was_paused || self.state.menu {
            return Some(InputState::default());
        }
        self.speed = out.speed(self.user_codes_active);
        let [circle_x, circle_y] = keys::stick(sample.lx, sample.ly);
        let [c_stick_x, c_stick_y] = keys::stick(sample.rx, sample.ry);
        let gyro = keys::sensors(sample.accel, sample.gyro);
        *CONSOLE_MOTION
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner) = Some(gyro);
        Some(InputState {
            buttons: PadState::from_bits_truncate(keys::hid(out.raw)),
            circle_x,
            circle_y,
            c_stick_x,
            c_stick_y,
            touch: out.touch,
            ..InputState::default()
        })
    }
    pub fn measuring(&self) -> bool {
        self.state.show_meter && !self.state.menu
    }
    /// Fetch the same GPU image as System::gpu_picture exactly once. Count
    /// actual in-between surfaces only, without an extra framebuffer scan.
    pub fn top(&mut self, system: &mut System) -> (crate::Screen, Option<zakuro_gpu::GpuScreen>) {
        let screen = zakuro_common::Screen::Top;
        let now = system.screen_ref(screen, false);
        let mut extra = false;
        let surface = if system.gpu.shows_directly() {
            now.and_then(|ref_| {
                if system.shows_between() {
                    if let Some(twin) = system.gpu.between_image(ref_) {
                        extra = true;
                        return Some(twin);
                    }
                }
                system.gpu.screen_image(ref_)
            })
        } else {
            None
        };
        self.meters
            .update(system, self.clock.elapsed().as_millis() as u64, now, extra);
        if let Some(gpu) = surface {
            let scale = system.gpu.scale();
            return (
                (
                    std::sync::Arc::new(Vec::new()),
                    screen.width() * scale,
                    screen.height() * scale,
                ),
                Some(gpu),
            );
        }
        (system.read_screen_scaled(screen), None)
    }
    pub fn draw(&mut self, size: (u32, u32)) -> Option<Overlay> {
        self.ui.render(
            &self.state,
            size,
            self.meters.values,
            self.interpolation,
            self.vertex_cpu,
            self.next_cpu,
        )
    }
}
