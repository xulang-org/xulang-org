#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.19.0 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-19-0'
PREV = '/blog/xu-0-18-8'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> with portable 128-bit SIMD and WebAssembly SIMD128, <code>const</code> generics, <code>@layout</code> views, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, the <code>XUSCRIPT-2</code> sandbox, 3-tier elastic coroutine stacks, zero-copy GPU buffers, <code>ByteSet</code>/<code>FrozenMap</code>/comptime JSON+HTTP codecs, optimizer rounds <code>R43</code>–<code>R53</code>, and a 6-wave code deduplication audit (<code>-5,611</code> net lines)'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> 中推出可移植 128 位 SIMD 与 WebAssembly SIMD128、<code>const</code> 泛型、<code>@layout</code> 布局视图、GDV、<code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>、<code>XUSCRIPT-2</code> 沙箱、三级弹性协程栈、零拷贝 GPU 缓冲、<code>ByteSet</code>/<code>FrozenMap</code>/编译期 JSON+HTTP 编解码、<code>R43</code>–<code>R53</code> 优化专项以及净减 <code>5,611</code> 行的六波段全仓去重审计'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> 推出可移植 128 位元 SIMD 與 WebAssembly SIMD128、<code>const</code> 泛型、<code>@layout</code> 檢視、GDV、<code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>、<code>XUSCRIPT-2</code> 沙盒、三級彈性協程堆疊、零拷貝 GPU 緩衝、<code>ByteSet</code>/<code>FrozenMap</code>/編譯期 JSON+HTTP 編解碼、<code>R43</code>–<code>R53</code> 優化及淨減 <code>5,611</code> 行的六波段去重審計'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> にて可搬 128-bit SIMD と Wasm SIMD128、<code>const</code> ジェネリクス、<code>@layout</code>、GDV、<code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>、<code>XUSCRIPT-2</code> サンドボックス、3層弾性コルーチンスタック、ゼロコピー GPU バッファ、<code>R43</code>–<code>R53</code> 最適化および <code>-5,611</code> 行の重複削減監査を搭載し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a>에서 이식 가능한 128비트 SIMD 및 WebAssembly SIMD128, <code>const</code> 제네릭, <code>@layout</code>, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, <code>XUSCRIPT-2</code> 샌드박스, 3계층 탄성 코루틴 스택, 제로 카피 GPU 버퍼, <code>R43</code>–<code>R53</code> 최적화 및 <code>-5,611</code>줄 중복 제거 감사를 제공하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> SIMD portátil de 128 bits y WebAssembly SIMD128, genéricos <code>const</code>, vistas <code>@layout</code>, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, el sandbox <code>XUSCRIPT-2</code>, pilas elásticas de corrutinas en 3 niveles, buffers GPU sin copias, rondas <code>R43</code>–<code>R53</code> y una auditoría de deduplicación de 6 oleadas (<code>-5.611</code> líneas netas)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> le SIMD 128 bits portable et WebAssembly SIMD128, les génériques <code>const</code>, <code>@layout</code>, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, le bac à sable <code>XUSCRIPT-2</code>, des piles de coroutines élastiques à 3 niveaux, les tampons GPU zéro copie, les passes <code>R43</code>–<code>R53</code> et un audit de déduplication en 6 vagues (<code>-5 611</code> lignes nettes)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> portables 128-Bit-SIMD samt Wasm SIMD128, <code>const</code>-Generics, <code>@layout</code>-Views, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, die <code>XUSCRIPT-2</code>-Sandbox, 3-stufige elastische Coroutinen-Stacks, Zero-Copy-GPU-Buffer, Optimierungsrunden <code>R43</code>–<code>R53</code> sowie ein 6-Wellen-Deduplizierungs-Audit (<code>-5.611</code> Netto-Zeilen)'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> переносимый 128-битный SIMD и Wasm SIMD128, <code>const</code>-дженерики, <code>@layout</code>, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, песочницу <code>XUSCRIPT-2</code>, 3-уровневые эластичные стеки корутин, zero-copy GPU-буферы, проходы <code>R43</code>–<code>R53</code> и аудит дедупликации из 6 волн (<code>-5 611</code> строк)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.0">0.19.0</a> SIMD portátil de 128 bits e WebAssembly SIMD128, genéricos <code>const</code>, <code>@layout</code>, GDV, <code>@grad</code>/<code>@pcc</code>/<code>@kernel</code>, o sandbox <code>XUSCRIPT-2</code>, pilhas elásticas de corrotinas em 3 níveis, buffers GPU zero-copy, rodadas <code>R43</code>–<code>R53</code> e auditoria de deduplicação em 6 ondas (<code>-5.611</code> linhas líquidas)'),
}

TAIL = {
    'en': ' and passes all {benches} canonical benchmarks across six platforms ({runs}, all passed).',
    'zh': '，并通过六大平台全部 {benches} 项横测（{runs} 全量通过）。',
    'zh-tw': '，並通過六大平台全部 {benches} 項基準橫測（{runs} 全量通過）。',
    'ja': '、全 6 プラットフォーム {benches} ベンチマーク（{runs}・全件合格）を達成しました。',
    'ko': ', 6개 플랫폼 {benches}개 벤치마크({runs}, 전량 통과)를 통과했습니다.',
    'es': ' y supera los {benches} benchmarks en seis plataformas ({runs}, todos aprobados).',
    'fr': ' et réussit les {benches} benchmarks sur six plateformes ({runs}, tous réussis).',
    'de': ' und besteht alle {benches} Benchmarks auf sechs Plattformen ({runs}, alle bestanden).',
    'ru': ' и проходит все {benches} бенчмарк на шести платформах ({runs}, все пройдены).',
    'pt-br': ' e passa em todos os {benches} benchmarks em seis plataformas ({runs}, todos aprovados).',
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benches', type=int, required=True)
    parser.add_argument('--runs', required=True, help='e.g. 966/966')
    args = parser.parse_args()

    for lang, lead in LEAD.items():
        path = ROOT / f'content/{lang}/home.html'
        text = path.read_text(encoding='utf-8')
        marker = '<a href="' + PREV + '">Xu 0.18.8</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.19.0</a> {lead}{tail}</p>\n'
        lines = text.splitlines(keepends=True)
        for index, line in enumerate(lines):
            if marker in line:
                lines[index] = paragraph
                break
        path.write_text(''.join(lines), encoding='utf-8')
        print(f'{lang}: updated')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
