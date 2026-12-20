#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.19.2 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-19-2'
PREV = '/blog/xu-0-19-0'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> with Nim-inspired 3-stage compiler evolution (binary AST cache, parallel parsing, <code>.xui</code> early cutoff, <code>strictNotNil</code> <code>XL009</code>/<code>XL010</code>, <code>@tag</code>/<code>@variants</code> reflection, Typed IR plugins, <code>=sink</code> reuse), Three-Pillar formal verification &amp; MC byte diffing, <code>@pcc</code> supersonic LZ4/Zlib/AES-GCM/ChaCha20-Poly1305, optimizer rounds <code>R55</code>–<code>R64</code> &amp; 3-axis slimming, and the <code>opt_const_stack_arr</code> soundness hotfix'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> 中交付受 Nim 启发的编译器三阶段演进（二进制 AST 缓存、并行解析、<code>.xui</code> 早截止、<code>strictNotNil</code> <code>XL009</code>/<code>XL010</code>、<code>@tag</code>/<code>@variants</code> 反射、Typed IR 插件与 <code>=sink</code> 复用）、三支柱形式化验证与机器码字节审计、经 <code>@pcc</code> 证明的极速 LZ4/Zlib/AES-GCM/ChaCha20-Poly1305、<code>R55</code>–<code>R64</code> 优化与三轴瘦身以及 <code>opt_const_stack_arr</code> 健全性热修复'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> 交付受 Nim 啟發的三階段編譯器演進、<code>strictNotNil</code> <code>XL009</code>/<code>XL010</code>、<code>@tag</code>/<code>@variants</code> 反射、Typed IR 外掛與 <code>=sink</code> 複用、三支柱形式化驗證與機器碼位元組稽核、<code>@pcc</code> 極速 LZ4/Zlib/AES-GCM/ChaCha20-Poly1305、<code>R55</code>–<code>R64</code> 優化與三軸瘦身以及 <code>opt_const_stack_arr</code> 健全性熱修復'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> にて Nim 風 3 段階コンパイラ進化・<code>.xui</code> 早期打ち切り・<code>strictNotNil</code> <code>XL009</code>/<code>XL010</code>・<code>@tag</code>/<code>@variants</code>・Typed IR プラグイン・<code>=sink</code> 再利用・3 本柱形式検証・<code>@pcc</code> 高速 LZ4/Zlib/AES-GCM/ChaCha20-Poly1305・<code>R55</code>–<code>R64</code> と 3 軸スリム化および <code>opt_const_stack_arr</code> 修正を搭載し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a>에서 Nim 기반 3단계 컴파일러 진화·<code>.xui</code> 조기 컷오프·<code>strictNotNil</code> <code>XL009</code>/<code>XL010</code>·<code>@tag</code>/<code>@variants</code>·Typed IR 플러그인·<code>=sink</code> 재사용·3대 형식 검증·<code>@pcc</code> 초고속 LZ4/Zlib/AES-GCM/ChaCha20-Poly1305·<code>R55</code>–<code>R64</code> 및 3축 슬리밍과 <code>opt_const_stack_arr</code> 핫픽스를 제공하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> la evolución en 3 etapas inspirada en Nim, verificación formal en 3 pilares con diff de código máquina, stdlib <code>@pcc</code> ultrarrápida (LZ4/Zlib/AES-GCM/ChaCha20-Poly1305), rondas <code>R55</code>–<code>R64</code> con reducción en 3 ejes y el hotfix <code>opt_const_stack_arr</code>'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> l\'évolution en 3 étapes inspirée de Nim, la vérification formelle en 3 piliers avec diff binaire machine, la stdlib <code>@pcc</code> ultra-rapide (LZ4/Zlib/AES-GCM/ChaCha20-Poly1305), les rondes <code>R55</code>–<code>R64</code> avec allègement sur 3 axes et le correctif <code>opt_const_stack_arr</code>'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> die 3-Stufen-Evolution nach Nim, formale 3-Säulen-Verifikation samt Maschinencode-Diff, <code>@pcc</code>-zertifizierte Highspeed-Stdlib (LZ4/Zlib/AES-GCM/ChaCha20-Poly1305), Runden <code>R55</code>–<code>R64</code> mit 3-Achsen-Verschlankung sowie den <code>opt_const_stack_arr</code>-Hotfix'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> 3-этапную эволюцию в духе Nim, трёхопорную формальную верификацию с diff машинного кода, сверхбыструю <code>@pcc</code>-stdlib (LZ4/Zlib/AES-GCM/ChaCha20-Poly1305), раунды <code>R55</code>–<code>R64</code> с трёхосевым облегчением и исправление <code>opt_const_stack_arr</code>'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.19.2">0.19.2</a> evolução em 3 etapas inspirada no Nim, verificação formal em 3 pilares com diff de código de máquina, stdlib <code>@pcc</code> ultrarrápida (LZ4/Zlib/AES-GCM/ChaCha20-Poly1305), rodadas <code>R55</code>–<code>R64</code> com enxugamento em 3 eixos e o hotfix <code>opt_const_stack_arr</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.19.0</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.19.2</a> {lead}{tail}</p>\n'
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
