#!/usr/bin/env python3
"""Detokenize a Commodore BASIC V2 PRG to text. Usage: python detok.py file.prg"""
import sys

TOKENS = {
 0x80:"end",0x81:"for",0x82:"next",0x83:"data",0x84:"input#",0x85:"input",0x86:"dim",
 0x87:"read",0x88:"let",0x89:"goto",0x8A:"run",0x8B:"if",0x8C:"restore",0x8D:"gosub",
 0x8E:"return",0x8F:"rem",0x90:"stop",0x91:"on",0x92:"wait",0x93:"load",0x94:"save",
 0x95:"verify",0x96:"def",0x97:"poke",0x98:"print#",0x99:"print",0x9A:"cont",0x9B:"list",
 0x9C:"clr",0x9D:"cmd",0x9E:"sys",0x9F:"open",0xA0:"close",0xA1:"get",0xA2:"new",
 0xA3:"tab(",0xA4:"to",0xA5:"fn",0xA6:"spc(",0xA7:"then",0xA8:"not",0xA9:"step",
 0xAA:"+",0xAB:"-",0xAC:"*",0xAD:"/",0xAE:"^",0xAF:"and",0xB0:"or",0xB1:">",0xB2:"=",
 0xB3:"<",0xB4:"sgn",0xB5:"int",0xB6:"abs",0xB7:"usr",0xB8:"fre",0xB9:"pos",0xBA:"sqr",
 0xBB:"rnd",0xBC:"log",0xBD:"exp",0xBE:"cos",0xBF:"sin",0xC0:"tan",0xC1:"atn",0xC2:"peek",
 0xC3:"len",0xC4:"str$",0xC5:"val",0xC6:"asc",0xC7:"chr$",0xC8:"left$",0xC9:"right$",
 0xCA:"mid$",0xCB:"go",
}

def petchar(b, quoted):
    if b == 0x22: return '"'
    if 0x20 <= b <= 0x5F: return chr(b).lower()
    if 0xC1 <= b <= 0xDA: return chr(b - 0x80)  # shifted letters -> upper
    if 0x41 <= b <= 0x5A: return chr(b)
    return '{%02x}' % b

def main():
    data = open(sys.argv[1], 'rb').read()
    load = data[0] | data[1] << 8
    mem = {load + i: data[2 + i] for i in range(len(data) - 2)}
    addr = load
    while True:
        link = mem.get(addr, 0) | mem.get(addr + 1, 0) << 8
        if link == 0: break
        lineno = mem.get(addr + 2, 0) | mem.get(addr + 3, 0) << 8
        out, i, quoted = [], addr + 4, False
        while True:
            b = mem.get(i, 0)
            if b == 0: break
            if b == 0x22: quoted = not quoted
            if b >= 0x80 and not quoted:
                out.append(TOKENS.get(b, '{tok%02x}' % b))
            else:
                out.append(petchar(b, quoted))
            i += 1
        print(f"{lineno} {''.join(out)}")
        addr = link

if __name__ == '__main__':
    main()
