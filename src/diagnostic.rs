// SPDX-License-Identifier: GPL-3.0-or-later
use super::first_start::{Action, FirstStart};
use super::testscreen::{self, HEIGHT, WIDTH};
use super::{
    button, report, sceSystemServiceHideSplashScreen, zakuro_ps5_vulkan_resolver, Pad, Sound,
    VulkanPresenter,
};
use std::time::{Duration, Instant};
use zakuro_gpu::backend::{Overlay, Presenter, ScreenImage};
use zakuro_gpu::{ScreenLayout, ScreenOrientation};

/// Submit a real frame before doing any cartridge reads. Only signal
/// launch-screen dismissal after the surface accepted a frame.
pub(super) fn loading(
    presenter: &mut VulkanPresenter,
    stage: usize,
) -> Result<(), Box<dyn std::error::Error>> {
    let mut image = include_bytes!("laden.rgba").to_vec();
    let end = [432, 797, 1190][stage];
    for y in 512..520 {
        for x in 90..end {
            let i = (x + y * WIDTH) * 4;
            image[i..i + 4].copy_from_slice(&[114, 228, 212, 255]);
        }
    }
    show(presenter, &image)?;
    if stage == 0 {
        unsafe {
            sceSystemServiceHideSplashScreen();
        }
    }
    report(&format!("loading display {} submitted", stage + 1));
    Ok(())
}

fn show(presenter: &mut VulkanPresenter, image: &[u8]) -> Result<(), Box<dyn std::error::Error>> {
    presenter.set_layout(ScreenLayout::TopOnly);
    presenter.set_orientation(ScreenOrientation::North);
    presenter.set_top_width(240.0 * WIDTH as f32 / HEIGHT as f32);
    let empty = || ScreenImage {
        width: 0,
        height: 0,
        pixels: &[],
        gpu: None,
    };
    let overlay = Overlay::default();
    presenter.present(
        ScreenImage {
            width: WIDTH as u32,
            height: HEIGHT as u32,
            pixels: image,
            gpu: None,
        },
        empty(),
        empty(),
        &overlay,
    )?;
    Ok(())
}

pub(super) fn confirm(
    presenter: &mut VulkanPresenter,
    pad: &mut Pad,
) -> Result<bool, Box<dyn std::error::Error>> {
    let mut image = include_bytes!("laden.rgba").to_vec();
    image[280 * WIDTH * 4..680 * WIDTH * 4].copy_from_slice(include_bytes!("start.rgba"));
    let mut session = FirstStart::default();
    let mut tick = None;
    let started = Instant::now();
    loop {
        let ms = started.elapsed().as_millis() as u64;
        let buttons = pad.poll().buttons;
        let cancel = buttons & button::CIRCLE != 0
            || (buttons & button::TOUCHPAD != 0 && buttons & button::OPTIONS != 0);
        match session.poll(ms, buttons & button::CROSS != 0, cancel) {
            Action::Launch => {
                report("startup confirmed");
                return Ok(true);
            }
            Action::Exit => {
                report("returning to PS5 before emulation");
                return Ok(false);
            }
            Action::Wait => {}
        }
        let now = ms / 200;
        if tick != Some(now) {
            let end = 90 + 1100 * (60_000 - ms as usize) / 60_000;
            for y in 606..609 {
                for x in 90..1190 {
                    let at = (y * WIDTH + x) * 4;
                    let color = if x < end {
                        [114, 228, 212, 255]
                    } else {
                        [49, 81, 100, 255]
                    };
                    image[at..at + 4].copy_from_slice(&color);
                }
            }
            show(presenter, &image)?;
            if tick.is_none() {
                unsafe {
                    sceSystemServiceHideSplashScreen();
                }
                report("first start screen ready");
            }
            tick = Some(now);
        }
        std::thread::sleep(Duration::from_millis(16));
    }
}

pub(super) fn run(data: &std::path::Path) -> Result<(), Box<dyn std::error::Error>> {
    report("Zakuro Alola | standalone video, pad and audio check");
    // Run before any worker thread has started.
    unsafe {
        std::env::set_var("ZAKURO_PRESENT_MODE", "fifo");
        std::env::set_var("XDG_CACHE_HOME", data.join("cache"));
    }
    let mut presenter =
        unsafe { VulkanPresenter::new_direct_display_from(zakuro_ps5_vulkan_resolver()) }?;
    presenter.set_layout(ScreenLayout::TopOnly);
    presenter.set_orientation(ScreenOrientation::North);
    presenter.set_top_width(240.0 * WIDTH as f32 / HEIGHT as f32);
    let mut pad = Pad::open()?;
    let mut sound = Sound::start();
    let mut screen = testscreen::TestScreen::new();
    let ping = testscreen::tone();
    let mut cooldown = 0u32;
    let overlay = Overlay::default();
    let mut frames = 0u64;
    let empty = || ScreenImage {
        width: 0,
        height: 0,
        pixels: &[],
        gpu: None,
    };
    let max_frame = Duration::from_millis(16);
    loop {
        let started = Instant::now();
        let s = pad.poll();
        let held = |b| s.buttons & b != 0;
        if held(button::TOUCHPAD) && held(button::OPTIONS) {
            return Ok(());
        }
        let keys = [
            held(button::R1),
            s.l2 >= 64,
            held(button::R3),
            held(button::CROSS),
        ];
        if screen.tick(keys, sound.started) && cooldown == 0 {
            sound.push(&ping);
            cooldown = 15;
        }
        cooldown = cooldown.saturating_sub(1);
        presenter.present(
            ScreenImage {
                width: WIDTH as u32,
                height: HEIGHT as u32,
                pixels: &screen.image,
                gpu: None,
            },
            empty(),
            empty(),
            &overlay,
        )?;
        if frames == 0 || frames == 60 {
            unsafe {
                sceSystemServiceHideSplashScreen();
            }
        }
        if frames == 0 {
            report("Test screen submitted");
        }
        frames += 1;
        if let Some(wait) = max_frame.checked_sub(started.elapsed()) {
            std::thread::sleep(wait);
        }
    }
}
