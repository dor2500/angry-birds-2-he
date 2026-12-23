// Right-to-left reordering for Hebrew labels.
//
// Compiled for arm64 and copied into a code cave of libil2cpp.so by
// tools/rtlpatch.py, so nothing here may allocate, use globals or call
// into the Go runtime: only nosplit functions on raw pointers.
package main

import "unsafe"

const (
	modeTMP  = 0 // TextMeshPro lays the string out right to left by itself
	modeNGUI = 1 // NGUI only draws left to right: give it visual order
)

//go:nosplit
func at(p *uint16, i int) *uint16 { return (*uint16)(unsafe.Add(unsafe.Pointer(p), i*2)) }

//go:nosplit
func isHeb(c uint16) bool { return c-0x590 < 0x70 || c-0xFB1D < 0x33 }

//go:nosplit
func isDigit(c uint16) bool { return c-'0' < 10 }

//go:nosplit
func isLtr(c uint16) bool {
	return isDigit(c) || (c|0x20)-'a' < 26 || (c-0xC0 < 0x4D0 && c != 0xD7 && c != 0xF7) ||
		c-0x1E00 < 0x200 || c-0x3040 < 0x9000
}

//go:nosplit
func isHex(c uint16) bool { return isDigit(c) || (c|0x20)-'a' < 6 }

// tagEnd returns the index after a markup tag starting at i, or 0.
//
//go:nosplit
func tagEnd(p *uint16, i, e, mode int) int {
	open, end, max := uint16('<'), uint16('>'), 64
	if mode == modeNGUI {
		open, end, max = '[', ']', 10
	}
	if *at(p, i) != open {
		return 0
	}
	hex, low := true, true
	for j := i + 1; j < e && j-i < max; j++ {
		c := *at(p, j)
		if c == end {
			n := j - i - 1
			if n == 0 {
				return 0
			}
			if mode == modeTMP {
				return j + 1
			}
			f := *at(p, i+1)
			if (hex && (n == 2 || n == 6 || n == 8)) || (n == 1 && f == '-') {
				return j + 1
			}
			if low && (n == 1 || n == 3 && f == 's' || f == '/') {
				return j + 1 // [b] [i] [u] [s] [c] [sub] [sup] and their closing tags
			}
			return 0
		}
		if !isHex(c) {
			hex = false
		}
		if c-'a' >= 26 && !(c == '/' && j == i+1) {
			low = false
		}
	}
	return 0
}

// tagKind: >0 opening, <0 the matching closing tag, 0 a tag without a pair.
//
//go:nosplit
func tagKind(p *uint16, i, end int) int {
	n := end - i - 2
	f := *at(p, i+1)
	if f == '-' {
		return -1
	}
	if n >= 6 {
		return 1
	}
	if f == '/' {
		k := 0
		for j := i + 2; j < end-1; j++ {
			k = k*32 + int(*at(p, j)&31)
		}
		return -k - 100
	}
	if n == 2 {
		return 0
	}
	k := 0
	for j := i + 1; j < end-1; j++ {
		k = k*32 + int(*at(p, j)&31)
	}
	return k + 100
}

// pair finds the start of the tag matching the tag at i (or -1) in [s,e).
//
//go:nosplit
func pair(p *uint16, s, e, i, end int) int {
	k := tagKind(p, i, end)
	if k == 0 {
		return -1
	}
	depth := 0
	if k > 0 {
		for j := end; j < e; {
			t := tagEnd(p, j, e, modeNGUI)
			if t == 0 {
				j++
				continue
			}
			q := tagKind(p, j, t)
			if q == k {
				depth++
			} else if q == -k {
				if depth == 0 {
					return j
				}
				depth--
			}
			j = t
		}
		return -1
	}
	for j := i - 1; j >= s; j-- {
		t := tagEnd(p, j, e, modeNGUI)
		if t == 0 {
			continue
		}
		q := tagKind(p, j, t)
		if q == k {
			depth++
		} else if q == -k {
			if depth == 0 {
				return j
			}
			depth--
		}
	}
	return -1
}

//go:nosplit
func reverse(p *uint16, a, b int) {
	for x, y := a, b-1; x < y; x, y = x+1, y-1 {
		cx, cy := *at(p, x), *at(p, y)
		*at(p, x), *at(p, y) = cy, cx
	}
}

// ltrRuns reverses every left-to-right run of the line in place and mirrors
// the brackets outside of them.
//
//go:nosplit
func ltrRuns(p *uint16, s, e, mode int) {
	for i := s; i < e; {
		if t := tagEnd(p, i, e, mode); t != 0 {
			i = t
			continue
		}
		c := *at(p, i)
		start := isLtr(c)
		if !start && i+1 < e && isDigit(*at(p, i+1)) {
			if c == '+' || c == '$' || c == '#' {
				start = true
			} else if c == '-' && (i == s || *at(p, i-1) == ' ') {
				start = true
			}
		}
		if start {
			last := i
			for j := i + 1; j < e; j++ {
				d := *at(p, j)
				if isHeb(d) || tagEnd(p, j, e, mode) != 0 {
					break
				}
				if isLtr(d) {
					last = j
				}
			}
			for last+1 < e {
				d := *at(p, last+1)
				if d != '%' && d != '+' && d != 0xB0 {
					break
				}
				last++
			}
			reverse(p, i, last+1)
			i = last + 1
			continue
		}
		if c == '(' || c == ')' {
			*at(p, i) = c ^ 1
		} else if c == '{' || c == '}' {
			*at(p, i) = c ^ 6
		}
		i++
	}
}

//go:nosplit
func emit(dst, src *uint16, o, a, b int) int {
	for ; a < b; a++ {
		*at(dst, o) = *at(src, a)
		o++
	}
	return o
}

// visual writes the reversed line to dst, keeping markup tags readable.
//
//go:nosplit
func visual(dst, p *uint16, s, e int) {
	o := s
	for i := s; i < e; { // tags opened here and closed on a later line
		t := tagEnd(p, i, e, modeNGUI)
		if t == 0 {
			i++
			continue
		}
		if tagKind(p, i, t) >= 0 && pair(p, s, e, i, t) < 0 {
			o = emit(dst, p, o, i, t)
		}
		i = t
	}
	for i := e; i > s; {
		if *at(p, i-1) == ']' {
			j := i - 2
			for j >= s && i-j < 11 && tagEnd(p, j, e, modeNGUI) != i {
				j--
			}
			if j >= s && tagEnd(p, j, e, modeNGUI) == i {
				if m := pair(p, s, e, j, i); m >= 0 {
					o = emit(dst, p, o, m, tagEnd(p, m, e, modeNGUI))
				}
				i = j
				continue
			}
		}
		i--
		*at(dst, o) = *at(p, i)
		o++
	}
	for i := s; i < e; { // tags closed here but opened on an earlier line
		t := tagEnd(p, i, e, modeNGUI)
		if t == 0 {
			i++
			continue
		}
		if tagKind(p, i, t) < 0 && pair(p, s, e, i, t) < 0 {
			o = emit(dst, p, o, i, t)
		}
		i = t
	}
}

// Bidi reorders n UTF-16 units of src into dst; tmp is scratch of the same size.
//
//go:nosplit
//go:noinline
func Bidi(dst, src, tmp *uint16, n, mode int) {
	w := dst
	if mode == modeNGUI {
		w = tmp
	}
	emit(w, src, 0, 0, n)
	for s := 0; s <= n; {
		e := s
		heb := false
		for e < n && *at(w, e) != '\n' {
			if isHeb(*at(w, e)) {
				heb = true
			}
			e++
		}
		if heb || mode == modeTMP {
			ltrRuns(w, s, e, mode)
			if mode == modeNGUI {
				visual(dst, w, s, e)
			}
		} else {
			emit(dst, w, s, s, e)
		}
		if e < n && mode == modeNGUI {
			*at(dst, e) = '\n'
		}
		s = e + 1
	}
}
