//! Semantic color mapping for the entire workspace. No terminal probing or I/O.
//! Classic retains the original indexed colors for limited terminals.
use ratatui::style::Color;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Theme {
    #[default]
    Dark,
    Light,
    Contrast,
    Classic,
}

impl Theme {
    pub fn parse(name: &str) -> Self {
        match name {
            "light" => Self::Light,
            "contrast" => Self::Contrast,
            "classic" => Self::Classic,
            _ => Self::Dark,
        }
    }

    pub fn background(self) -> Color {
        match self {
            Self::Dark => Color::Rgb(24, 24, 37),
            Self::Light => Color::Rgb(239, 241, 245),
            Self::Contrast => Color::Rgb(0, 0, 0),
            Self::Classic => Color::Reset,
        }
    }

    pub fn foreground(self) -> Color {
        match self {
            Self::Dark => Color::Rgb(205, 214, 244),
            Self::Light => Color::Rgb(44, 49, 65),
            Self::Contrast => Color::Rgb(255, 255, 255),
            Self::Classic => Color::Reset,
        }
    }

    // Existing semantic style indices are translated here, not in widgets.
    // Foreground and background are separate because e.g. the accent button
    // needs a dark label in the dark theme and a white label in the light one.
    pub fn color(self, index: u8, foreground: bool) -> Color {
        if self == Self::Classic { return Color::Indexed(index); }
        let hex = match self {
            Self::Dark => match index {
                16 => 0x11111b, 22 => 0xa6e3a1, 24 => 0x313244,
                25 | 31 => 0x89b4fa, 40 | 114 | 150 => 0xa6e3a1,
                75 | 111 | 117 => 0x89b4fa, 102 | 245 => 0xa6adc8,
                141 | 183 => 0xcba6f7, 203 => 0xf38ba8,
                214 | 216 | 220 | 223 => 0xf9e2af,
                231 if foreground => 0x11111b,
                235 => 0x11111b, 236 => 0x45475a, 237 => 0x313244,
                238 => 0x313244, 239 => 0x45475a,
                250 | 252 | 255 => 0xcdd6f4, _ => 0xcdd6f4,
            },
            Self::Light => match index {
                16 => 0xffffff, 22 | 40 | 114 | 150 => 0x276738,
                24 | 238 => 0xdce0e8, 25 | 31 => 0x2457a7,
                75 | 111 | 117 => 0x2457a7, 102 | 245 => 0x555d70,
                141 | 183 => 0x7047a6, 203 => 0xab183b,
                214 | 216 | 223 => 0x865400, 220 => 0x865400,
                231 => 0xffffff, 235 => 0xe6e9ef, 236 => 0xc4cad6,
                237 => 0xe0e4eb, 239 => 0xc4cad6, 250 | 252 | 255 => 0x303545,
                _ => 0x303545,
            },
            Self::Contrast => match index {
                16 => 0x000000, 22 | 40 | 114 | 150 => 0x00ff88,
                24 | 238 => 0x222222, 25 | 31 => 0x79dfff,
                75 | 111 | 117 => 0x79dfff, 102 | 245 => 0xd4d4d4,
                141 | 183 => 0xe5aaff, 203 => 0xff8a91,
                214 | 216 | 220 | 223 => 0xffff66,
                231 => 0x000000, 235 => 0x111111, 236 | 239 => 0x404040,
                237 => 0x222222, _ => 0xffffff,
            },
            Self::Classic => unreachable!(),
        };
        Color::Rgb((hex >> 16) as u8, (hex >> 8) as u8, hex as u8)
    }

    pub fn hover(self) -> Color {
        match self {
            Self::Dark => Color::Rgb(88, 91, 112),
            Self::Light => Color::Rgb(192, 202, 220),
            Self::Contrast => Color::Rgb(75, 75, 75),
            Self::Classic => Color::Indexed(240),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn themes_are_explicit_and_unknown_values_have_a_safe_default() {
        assert_eq!(Theme::parse("light"), Theme::Light);
        assert_eq!(Theme::parse("contrast"), Theme::Contrast);
        assert_eq!(Theme::parse("classic"), Theme::Classic);
        assert_eq!(Theme::parse("invalid"), Theme::Dark);
        assert_ne!(Theme::Light.background(), Theme::Dark.background());
        assert_eq!(Theme::Classic.color(24, false), Color::Indexed(24));
    }
}
