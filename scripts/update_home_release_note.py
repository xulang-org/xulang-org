#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.24 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-20-24'
PREV = '/blog/xu-0-20-20'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a>, enforcing anti-overfitting optimizer gates (<code>XU-OPT-31</code>–<code>34</code>), pruning passes from 113 down to 100 (<code>-7,917</code> net lines, 24 dead helpers swept), absorbing nonneg comparisons, even-step IV modulo folding, and single-block OR range guards into unified <code>SCEV+VRA</code> and <code>CFG</code>/<code>GVN</code>, and shrinking the <code>macos-arm64</code> compiler binary by <code>-3.14%</code> (<code>-297 KB</code>, 0 perturbation cliffs)'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> 中正式落地抗窄化优化治理门禁（<code>XU-OPT-31</code>–<code>34</code>），将优化 Pass 从 113 个裁减至 100 个（净删 <code>7,917</code> 行、清扫 24 个死辅助函数），将非负比较、偶数步归纳变量取模及单块 OR 边界守卫吸收至统一 <code>SCEV+VRA</code> 与 <code>CFG</code>/<code>GVN</code>，<code>macos-arm64</code> 编译器体积缩减 <code>-3.14%</code>（<code>-297 KB</code>，0 项扰动悬崖）'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> 正式落地抗窄化最佳化治理門禁（<code>XU-OPT-31</code>–<code>34</code>），將 Pass 從 113 個精簡至 100 個（淨刪 <code>7,917</code> 行），並將非負比較、取模與 OR 邊界守衛吸收至統一 <code>SCEV+VRA</code> 與 <code>CFG</code>/<code>GVN</code>（<code>macos-arm64</code> 編譯器 <code>-3.14%</code>，0 項擾動懸崖）'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> で過学習防止ゲート（<code>XU-OPT-31</code>–<code>34</code>）を導入し、Pass を 113 から 100 個へ削減（純減 <code>7,917</code> 行）、非負比較・剰余・OR 境界ガードを統合 <code>SCEV+VRA</code> と <code>CFG</code>/<code>GVN</code> へ吸収しました（<code>macos-arm64</code> コンパイラ <code>-3.14%</code>、摂動クリフ 0 件）'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a>에서 과적합 방지 게이트(<code>XU-OPT-31</code>–<code>34</code>)를 적용하고 Pass를 113개에서 100개로 줄이며(순감 <code>7,917</code>줄), 비음수 비교·모듈로·OR 범위 가드를 통합 <code>SCEV+VRA</code> 및 <code>CFG</code>/<code>GVN</code>로 흡수했습니다(<code>macos-arm64</code> 컴파일러 <code>-3.14%</code>, 섭동 클리프 0건)'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> puertas anti-sobreajuste (<code>XU-OPT-31</code>–<code>34</code>), reduce los pases de 113 a 100 (<code>-7.917</code> líneas netas) y absorbe comparaciones no negativas, módulo IV y guardas OR en <code>SCEV+VRA</code> y <code>CFG</code>/<code>GVN</code> (compilador <code>macos-arm64</code> <code>-3.14%</code>, 0 caídas por perturbación)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> les garde-fous anti-surajustement (<code>XU-OPT-31</code>–<code>34</code>), réduit les passes de 113 à 100 (<code>-7 917</code> lignes nettes) et absorbe comparaisons non négatives, modulo IV et gardes OR dans <code>SCEV+VRA</code> et <code>CFG</code>/<code>GVN</code> (compilateur <code>macos-arm64</code> <code>-3.14%</code>, 0 falaise)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> Anti-Overfitting-Gates (<code>XU-OPT-31</code>–<code>34</code>), reduziert die Passes von 113 auf 100 (<code>-7.917</code> Nettozeilen) und bündelt nicht-negative Vergleiche, IV-Modulo und OR-Guards in <code>SCEV+VRA</code> und <code>CFG</code>/<code>GVN</code> (<code>macos-arm64</code>-Compiler <code>-3.14%</code>, 0 Perturbations-Cliffs)'),
    'ru': ('внедряет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> проверки против переобучения (<code>XU-OPT-31</code>–<code>34</code>), сокращает число проходов со 113 до 100 (<code>-7 917</code> строк) и переносит проверки знака, остатки и OR-границы в <code>SCEV+VRA</code> и <code>CFG</code>/<code>GVN</code> (компилятор <code>macos-arm64</code> <code>-3.14%</code>, 0 провалов)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.24">0.20.24</a> barreiras anti-sobreajuste (<code>XU-OPT-31</code>–<code>34</code>), reduz os passes de 113 para 100 (<code>-7.917</code> linhas líquidas) e absorve comparações não negativas, módulo IV e guardas OR em <code>SCEV+VRA</code> e <code>CFG</code>/<code>GVN</code> (compilador <code>macos-arm64</code> <code>-3.14%</code>, 0 quedas)'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.20</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.24</a> {lead}{tail}</p>\n'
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
