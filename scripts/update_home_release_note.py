#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.18.8 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-18-8'
PREV = '/blog/xu-0-18-7'

LEAD = {
    'en': ('unifies <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> developer tooling across <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code>, and resident <code>xu-lsp</code> (<code>xu introspect --jsonl</code>), adds <code>??</code> coalescing, <code>@no_send</code>/<code>@no_sync</code>, and declarative <code>#ui/layout</code>, lands MIR/VRP/SIMD rounds <code>R32</code>–<code>R42</code> alongside native/WASM <code>--size</code>/<code>--opt-size</code> modes and the redesigned <code>xu-setup</code> GUI installer, and adds C++20 (<code>clang++</code>) comparisons'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> 中统一 <code>xu check</code>、<code>xu lint</code>（<code>XL001</code>–<code>XL008</code>）、<code>xu debug --test</code> 与基于常驻 <code>xu introspect --jsonl</code> 的 <code>xu-lsp</code> 工具链，新增 <code>??</code> 空合并、<code>@no_send</code>/<code>@no_sync</code> 与声明式 <code>#ui/layout</code>，落地 <code>R32</code>–<code>R42</code> 编译优化、原生与 P2 WASM <code>--size</code>/<code>--opt-size</code> 体积模式及全新 <code>xu-setup</code> GUI 安装向导，并首次纳入 C++20（<code>clang++</code>）对比'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> 統一 <code>xu check</code>、<code>xu lint</code>（<code>XL001</code>–<code>XL008</code>）、<code>xu debug --test</code> 與常駐 <code>xu introspect --jsonl</code> 驅動的 <code>xu-lsp</code> 工具鏈，新增 <code>??</code> 空合併、<code>@no_send</code>/<code>@no_sync</code> 與宣告式 <code>#ui/layout</code>，落地 <code>R32</code>–<code>R42</code> 優化、原生與 P2 WASM <code>--size</code>/<code>--opt-size</code> 體積模式及新版 <code>xu-setup</code> GUI，並首度納入 C++20（<code>clang++</code>）對照'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> にて <code>xu check</code>・<code>xu lint</code>（<code>XL001</code>–<code>XL008</code>）・<code>xu debug --test</code>・常駐 <code>xu introspect --jsonl</code> 駆動の <code>xu-lsp</code> を統合し、<code>??</code> 演算子・<code>@no_send</code>/<code>@no_sync</code>・宣言的 <code>#ui/layout</code>・<code>R32</code>–<code>R42</code> 最適化・<code>--size</code>/<code>--opt-size</code>・刷新された <code>xu-setup</code> GUI と C++20（<code>clang++</code>）比較を搭載し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a>에서 <code>xu check</code>·<code>xu lint</code>(<code>XL001</code>–<code>XL008</code>)·<code>xu debug --test</code>·상주형 <code>xu introspect --jsonl</code> 기반 <code>xu-lsp</code>를 통합하고 <code>??</code>·<code>@no_send</code>/<code>@no_sync</code>·선언형 <code>#ui/layout</code>·<code>R32</code>–<code>R42</code> 최적화·<code>--size</code>/<code>--opt-size</code>·새 <code>xu-setup</code> GUI 및 C++20(<code>clang++</code>) 비교를 제공하며'),
    'es': ('unifica en <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> el flujo entre <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code> y <code>xu-lsp</code> residente (<code>xu introspect --jsonl</code>), añade <code>??</code>, <code>@no_send</code>/<code>@no_sync</code>, <code>#ui/layout</code>, rondas <code>R32</code>–<code>R42</code>, modos <code>--size</code>/<code>--opt-size</code>, el renovado <code>xu-setup</code> GUI e incorpora C++20 (<code>clang++</code>)'),
    'fr': ('unifie dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> l’outillage <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code> et <code>xu-lsp</code> résident (<code>xu introspect --jsonl</code>), ajoute <code>??</code>, <code>@no_send</code>/<code>@no_sync</code> et <code>#ui/layout</code>, livre les passes <code>R32</code>–<code>R42</code>, les modes <code>--size</code>/<code>--opt-size</code>, le nouvel installeur GUI <code>xu-setup</code> et les comparaisons C++20 (<code>clang++</code>)'),
    'de': ('vereinheitlicht in <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code> und residentes <code>xu-lsp</code> (<code>xu introspect --jsonl</code>), ergänzt <code>??</code>, <code>@no_send</code>/<code>@no_sync</code> sowie <code>#ui/layout</code>, liefert die Runden <code>R32</code>–<code>R42</code> samt <code>--size</code>/<code>--opt-size</code>, den neuen <code>xu-setup</code>-GUI-Installer und C++20 (<code>clang++</code>)-Vergleiche'),
    'ru': ('объединяет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code> и резидентный <code>xu-lsp</code> (<code>xu introspect --jsonl</code>), добавляет <code>??</code>, <code>@no_send</code>/<code>@no_sync</code> и <code>#ui/layout</code>, проходы <code>R32</code>–<code>R42</code>, режимы <code>--size</code>/<code>--opt-size</code>, новый GUI-установщик <code>xu-setup</code> и сравнение с C++20 (<code>clang++</code>)'),
    'pt-br': ('unifica em <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.8">0.18.8</a> o fluxo entre <code>xu check</code>, <code>xu lint</code> (<code>XL001</code>–<code>XL008</code>), <code>xu debug --test</code> e <code>xu-lsp</code> residente (<code>xu introspect --jsonl</code>), adiciona <code>??</code>, <code>@no_send</code>/<code>@no_sync</code> e <code>#ui/layout</code>, entrega rodadas <code>R32</code>–<code>R42</code>, modos <code>--size</code>/<code>--opt-size</code>, o novo instalador GUI <code>xu-setup</code> e comparações C++20 (<code>clang++</code>)'),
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
        marker = '<a href="' + PREV + '">Xu 0.18.7</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.18.8</a> {lead}{tail}</p>\n'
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
