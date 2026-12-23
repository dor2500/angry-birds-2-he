package main

import "unicode/utf16"

func run(s string, mode int) string {
	a := utf16.Encode([]rune(s))
	if len(a) == 0 {
		return ""
	}
	d, t := make([]uint16, len(a)), make([]uint16, len(a))
	Bidi(&d[0], &a[0], &t[0], len(a), mode)
	return string(utf16.Decode(d))
}

func main() { println(run("שלום 12", 1)) }
