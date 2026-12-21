// SPDX-License-Identifier: GPL-3.0-or-later
//! Ignore the button that opened the PS5 tile. Never start automatically.
#[derive(Default)]
pub struct FirstStart {
    armed: bool,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Action {
    Wait,
    Launch,
    Exit,
}

impl FirstStart {
    pub fn poll(&mut self, millis: u64, cross: bool, cancel: bool) -> Action {
        if millis >= 60_000 || cancel {
            return Action::Exit;
        }
        if millis >= 450 && !cross {
            self.armed = true;
        }
        if self.armed && cross {
            Action::Launch
        } else {
            Action::Wait
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_launch_from_held_button() {
        let mut start = FirstStart::default();
        for ms in [0, 100, 451, 8000] {
            assert_eq!(start.poll(ms, true, false), Action::Wait);
        }
        assert_eq!(start.poll(8100, false, false), Action::Wait);
        assert_eq!(start.poll(8400, true, false), Action::Launch);
    }
    #[test]
    fn exit_wins_over_launch() {
        let mut start = FirstStart::default();
        assert_eq!(start.poll(700, false, false), Action::Wait);
        assert_eq!(start.poll(701, true, true), Action::Exit);
        assert_eq!(start.poll(60_000, true, false), Action::Exit);
    }
    #[test]
    fn timeout_without_input() {
        let mut start = FirstStart::default();
        for ms in (0..60_000).step_by(16) {
            assert_eq!(start.poll(ms, false, false), Action::Wait);
        }
        assert_eq!(start.poll(60_000, false, false), Action::Exit);
    }
}
