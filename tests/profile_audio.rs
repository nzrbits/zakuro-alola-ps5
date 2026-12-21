// SPDX-License-Identifier: GPL-3.0-or-later
// Compiled after the real PS5 settings and sound implementation by profile_audio.py.

fn simulate(refresh_num: u64, refresh_den: u64, seconds: u64) {
    let mut sound = Sound::start();
    let quantum = u64::from(unsafe { quantum() });
    let capacity = unsafe { capacity() };
    let mut emitted = 0u64;
    let mut samples = 0;
    let mut low = capacity;
    let mut high = 0u32;
    let mut lost = 0u32;
    let mut primed = false;
    let rate = refresh_num as f64 / refresh_den as f64;
    let mut avg = [0u64; 2];
    let mut count = [0u64; 2];
    let packet = [[1200, -1200]; 640];
    for frame in 1..=seconds * refresh_num / refresh_den {
        // Consume whole hardware buffers, independently of the 3DS DSP clock.
        let target = frame * 48_000 * refresh_den / refresh_num;
        while emitted + quantum <= target {
            let n = unsafe { consume() };
            if n == 0 && primed {
                lost += 1;
            }
            primed |= n > 0;
            emitted += quantum;
        }
        let next = frame * CYCLES_PER_FRAME / CYCLES_PER_AUDIO_FRAME * 160;
        let add = next - samples;
        samples = next;
        assert!(add == 480 || add == 640);
        let before = unsafe { zakuro_ps5_audio_queued() };
        sound.push(&packet[..add as usize]);
        let after = unsafe { zakuro_ps5_audio_queued() };
        assert_eq!(
            before as usize + sound.out.len(),
            after as usize,
            "queue overflow"
        );
        if target > 48_000 * 90 {
            low = low.min(before);
            high = high.max(after);
            let half = usize::from(target > 48_000 * (seconds + 90) / 2);
            avg[half] += u64::from(before + after);
            count[half] += 2;
        }
    }
    assert!(primed && lost == 0 && high < capacity && low > 0);
    let means = [0, 1].map(|i| avg[i] as f64 / count[i] as f64 / 48.);
    assert!((means[0] - means[1]).abs() < 1.);
    println!("{rate:.4} Hz, {seconds} s simulated. FIFO {:.1} to {:.1} ms after warmup. Means {:.1} / {:.1} ms. No drops or gaps after startup.",
             low as f64 / 48., high as f64 / 48., means[0], means[1]);
}

fn main() {
    let here = std::env::current_dir().unwrap();
    // A public build must also work on first use, without a settings file.
    let clean = here.join("clean-profile");
    std::fs::create_dir(&clean).unwrap();
    load_app(&clean);
    check_profile();
    load_app(&here);
    assert_eq!(APP_ROWS.len(), 15);
    check_profile();
    for layout in [1, 2, 3, 4] {
        set_app("layout", layout);
        set_app("vertex_cpu", layout % 2);
        load_app(&here);
        assert_eq!(app("layout"), layout);
        assert_eq!(app("vertex_cpu"), layout % 2);
        assert_eq!(app("resolution") + 1, 3);
    }
    set_app("vertex_cpu", 1);
    load_app(&here);
    check_profile();
    println!("All 15 options loaded. Layout and vertex preferences retained on reload.");
    println!("Synthetic DSP clock and 48 kHz sink. No gameplay or end-to-end latency measurement.");
    for (num, den) in [(CPU_CLOCK_HZ, CYCLES_PER_FRAME), (60_000, 1_001), (60, 1)] {
        simulate(num, den, 600);
    }
}
