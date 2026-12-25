"""Generate 1200x630 PNG OpenGraph cards for Xu ecosystem subsites."""
from __future__ import annotations

from html import escape
from pathlib import Path
import shutil
import struct
import subprocess
import zlib


def _fallback_png(path: Path, width: int = 1200, height: int = 630) -> None:
    """Write a minimal valid solid-obsidian PNG if rsvg-convert is unavailable."""
    raw = b''.join(b'\x00' + (b'\x09\x09\x0b\xff' * width) for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xffffffff
        return struct.pack('!I', len(data)) + tag + data + struct.pack('!I', crc)

    ihdr = struct.pack('!IIBBBBB', width, height, 8, 6, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    path.write_bytes(png)


def render_og_card(
    output_png: Path,
    title: str,
    subtitle: str,
    domain: str,
    accent: str,
    badges: list[str] | None = None,
) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)
    badge_list = (badges or [])[:4]
    badge_svg = []
    x = 88
    for badge in badge_list:
        w = max(92, len(badge) * 11 + 32)
        badge_svg.append(
            f'<rect x="{x}" y="438" width="{w}" height="40" rx="10" fill="#18181b" stroke="#27272a" stroke-width="1.5"/>'
            f'<text x="{x + w / 2:.1f}" y="464" text-anchor="middle" fill="#f4f4f5" font-family="ui-monospace, Menlo, monospace" font-size="18" font-weight="600">{escape(badge)}</text>'
        )
        x += w + 14

    sub = subtitle if len(subtitle) <= 78 else subtitle[:75].rstrip() + '...'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <radialGradient id="g" cx="72%" cy="18%" r="65%">
      <stop offset="0%" stop-color="{escape(accent)}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#09090b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#e11d48"/>
      <stop offset="55%" stop-color="{escape(accent)}"/>
      <stop offset="100%" stop-color="{escape(accent)}" stop-opacity="0.2"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="#09090b"/>
  <rect width="1200" height="630" fill="url(#g)"/>
  <rect width="1200" height="8" fill="url(#bar)"/>
  <g opacity="0.06" stroke="#ffffff" stroke-width="1">
    <path d="M0 120H1200M0 240H1200M0 360H1200M0 480H1200M240 0V630M480 0V630M720 0V630M960 0V630"/>
  </g>
  <g transform="translate(88 88)">
    <rect width="68" height="68" rx="16" fill="#111114" stroke="#27272a" stroke-width="2"/>
    <path d="M16 16H52V38C52 46 46 52 38 52H30C22 52 16 46 16 38V16Z" fill="none" stroke="#f4f4f5" stroke-width="4.2"/>
    <path d="M25 26L33 34L25 42M43 26L35 34L43 42" fill="none" stroke="{escape(accent)}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <text x="88" y="34" fill="#a1a1aa" font-family="Inter, PingFang SC, sans-serif" font-size="22" font-weight="600">XU ECOSYSTEM</text>
    <text x="88" y="62" fill="{escape(accent)}" font-family="ui-monospace, Menlo, monospace" font-size="20" font-weight="700">{escape(domain)}</text>
  </g>
  <text x="88" y="295" fill="#fafafa" font-family="Inter, PingFang SC, sans-serif" font-size="74" font-weight="800" letter-spacing="-2">{escape(title)}</text>
  <text x="88" y="365" fill="#a1a1aa" font-family="Inter, PingFang SC, sans-serif" font-size="28" font-weight="400">{escape(sub)}</text>
  {"".join(badge_svg)}
  <text x="88" y="574" fill="#71717a" font-family="Inter, PingFang SC, sans-serif" font-size="20">Order at the metal. Freedom in every line. · Xu Commercial License 1.0 · xulang.org</text>
</svg>'''

    rsvg = shutil.which('rsvg-convert')
    if rsvg:
        tmp_svg = output_png.with_suffix('.svg')
        tmp_svg.write_text(svg, encoding='utf-8')
        try:
            subprocess.run([rsvg, '-w', '1200', '-h', '630', '-o', str(output_png), str(tmp_svg)], check=True)
        finally:
            tmp_svg.unlink(missing_ok=True)
    else:
        _fallback_png(output_png)
