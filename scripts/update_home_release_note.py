#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.0 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-20-0'
PREV = '/blog/xu-0-19-2'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> removing <code>let</code> and <code>?:</code> in favor of <code>:=</code> and exhaustive <code>bool</code> <code>match</code>, landing <code>R65</code>–<code>R70</code> cross-arch optimizations &amp; compile-time cuts, P0–P2 quality hardening, and the <code>Xu Commercial License 1.0</code>'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> 中移除 <code>let</code> 与 <code>?:</code> 并新增穷尽 <code>bool</code> <code>match</code>，合入 <code>R65</code>–<code>R70</code> 跨架构优化与编译耗时削减、P0–P2 质量加固并切换为<code>Xu Commercial License 1.0</code> 商业授权协议'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> 移除 <code>let</code> 與 <code>?:</code> 並新增窮盡 <code>bool</code> <code>match</code>，合入 <code>R65</code>–<code>R70</code> 跨架構優化與編譯耗時削減、P0–P2 品質加固並切換為<code>Xu Commercial License 1.0</code> 商業授權協議'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> にて <code>let</code> と <code>?:</code> を廃止して網羅的 <code>bool</code> <code>match</code> を追加し、<code>R65</code>–<code>R70</code> クロスアーキテクチャ最適化・コンパイル時間短縮・P0–P2 品質強化・<code>Xu Commercial License 1.0</code>を採用し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a>에서 <code>let</code>과 <code>?:</code>를 제거하고 <code>bool</code> <code>match</code>를 추가하며, <code>R65</code>–<code>R70</code> 최적화·컴파일 시간 단축·P0–P2 품질 강화 및 <code>Xu Commercial License 1.0</code>를 적용하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> la eliminación de <code>let</code> y <code>?:</code> con <code>match</code> exhaustivo sobre <code>bool</code>, optimizaciones <code>R65</code>–<code>R70</code>, mejoras de calidad P0–P2 y la <code>Xu Commercial License 1.0</code>'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> la suppression de <code>let</code> et <code>?:</code> avec <code>match</code> exhaustif sur <code>bool</code>, les optimisations <code>R65</code>–<code>R70</code>, le durcissement P0–P2 et la <code>Xu Commercial License 1.0</code>'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> die Entfernung von <code>let</code> und <code>?:</code> samt erschöpfendem <code>bool</code>-<code>match</code>, <code>R65</code>–<code>R70</code>-Optimierungen, P0–P2-Qualitätshärtung und die <code>Xu Commercial License 1.0</code>'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> удаление <code>let</code> и <code>?:</code> с исчерпывающим <code>match</code> по <code>bool</code>, оптимизации <code>R65</code>–<code>R70</code>, укрепление качества P0–P2 и лицензию <code>Xu Commercial License 1.0</code>'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.0">0.20.0</a> a remoção de <code>let</code> e <code>?:</code> com <code>match</code> exaustivo em <code>bool</code>, otimizações <code>R65</code>–<code>R70</code>, endurecimento P0–P2 e a <code>Xu Commercial License 1.0</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.19.2</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.0</a> {lead}{tail}</p>\n'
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
