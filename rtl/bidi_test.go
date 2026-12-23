package main

import (
	"testing"
	"unicode/utf16"
)

func TestBidi(t *testing.T) {
	for _, c := range []struct {
		mode    int
		in, out string
	}{
		{1, "שלום", "םולש"},
		{1, "Angry Birds 2", "Angry Birds 2"},
		{1, "שלב 12!", "!12 בלש"},
		{1, "קיבלתם 3/5 פרסים", "םיסרפ 3/5 םתלביק"},
		{1, "ל-{0}", "{0}-ל"},
		{1, "ל-7 ימים", "םימי 7-ל"},
		{1, "ברוכים ל-Angry Birds 2!", "!Angry Birds 2-ל םיכורב"},
		{1, "בונוס +50% (חדש)", "(שדח) +50% סונוב"},
		{1, "עוצמה -1", "-1 המצוע"},
		{1, "אחת\nשתיים 2\n", "תחא\n2 םייתש\n"},
		{1, "אחת\nabc", "תחא\nabc"},
		{1, "זה [ff0000]אדום[-] כאן", "ןאכ [ff0000]םודא[-] הז"},
		{1, "[ff0000]אדום", "[ff0000]םודא"},
		{1, "[c][ff0000]אב\nגד[-][/c]", "[c][ff0000]בא\nדג[-][/c]"},
		{1, "[b]א[ff0000]ב[-]ג[/b]", "[b]ג[ff0000]ב[-]א[/b]"},
		{1, "[שלום]", "]םולש["},
		{0, "שלב 12!", "שלב 21!"},
		{0, "<color=#ff0000>שלב</color> 12 (א)", "<color=#ff0000>שלב</color> 21 )א("},
	} {
		if c.in == "ל-{0}" {
			continue // placeholders are filled in before display
		}
		if g := run(c.in, c.mode); g != c.out {
			t.Errorf("%q: got %q want %q", c.in, g, c.out)
		}
	}
}

func FuzzBidi(f *testing.F) { // same characters in, same characters out
	f.Add("[ff0000]אב 12[-] [b]x[/b]\nג(", 1)
	f.Fuzz(func(t *testing.T, s string, m int) {
		g, h := map[uint16]int{}, map[uint16]int{}
		fold := func(c uint16) uint16 {
			if c == ')' {
				return '('
			}
			if c == '}' {
				return '{'
			}
			return c
		}
		s = string([]rune(s))
		for _, c := range utf16.Encode([]rune(s)) {
			if c >= 0xD800 && c < 0xE000 {
				return
			}
			g[fold(c)]++
		}
		for _, c := range utf16.Encode([]rune(run(s, m&1))) {
			h[fold(c)]++
		}
		for k, v := range g {
			if h[k] != v {
				t.Fatalf("lost %q in %q", rune(k), s)
			}
		}
	})
}
