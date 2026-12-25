#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.27 release.

Run after importing the Actions benchmark run so the bench count matches
www/benchmarks.json.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREV = '/blog/xu-0-20-25'
BLOG = '/blog/xu-0-20-27'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> with full-pipeline <code>RT_ALLOC_ZEROED_TAGGED</code> recognition (Unix Peak RSS <code>-3.0%</code> to <code>-9.1%</code> vs 0.20.26), x86_64 leaf-register restoration (<code>hmac_pbkdf2</code> up to <code>0.67×–0.72×</code>), macOS ARM64 16 KiB slab compaction, and smaller Linux/macOS x64 binaries (<code>-6.5%</code> to <code>-7.1%</code> vs 0.20.25)'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> 中完成 <code>RT_ALLOC_ZEROED_TAGGED</code> 全链路识别（Unix 峰值 RSS 较 0.20.26 <code>-3.0% ~ -9.1%</code>）、保留 x86_64 叶函数寄存器恢复（<code>hmac_pbkdf2</code> 最高 <code>0.67×–0.72×</code>）与 macOS ARM64 16 KiB Slab 紧致化，并进一步缩减 Linux/macOS x64 产物体积（较 0.20.25 <code>-6.5% ~ -7.1%</code>）'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> 完成 <code>RT_ALLOC_ZEROED_TAGGED</code> 全鏈路識別（Unix 峰值 RSS 較 0.20.26 <code>-3.0% ~ -9.1%</code>）、保留 x86_64 葉函式暫存器恢復與 macOS ARM64 16 KiB Slab 緊緻化，並縮減 Linux/macOS x64 產物體積（<code>-6.5% ~ -7.1%</code>）'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> で <code>RT_ALLOC_ZEROED_TAGGED</code> の全パイプライン認識（Unix RSS <code>-3.0% ~ -9.1%</code> vs 0.20.26）、x86_64 リーフレジスタ復旧、macOS ARM64 Slab 最適化および Linux/macOS x64 バイナリ縮小（<code>-6.5% ~ -7.1%</code> vs 0.20.25）を提供します'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a>에서 <code>RT_ALLOC_ZEROED_TAGGED</code> 전체 파이프라인 인식(Unix RSS <code>-3.0% ~ -9.1%</code> vs 0.20.26), x86_64 리프 레지스터 복구, macOS ARM64 Slab 경량화 및 Linux/macOS x64 바이너리 축소(<code>-6.5% ~ -7.1%</code> vs 0.20.25)를 제공합니다'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> reconocimiento completo de <code>RT_ALLOC_ZEROED_TAGGED</code> (RSS en Unix <code>-3.0%</code> a <code>-9.1%</code> vs 0.20.26), restauración de registros hoja x86_64, compactación slab en macOS ARM64 y binarios más pequeños en Linux/macOS x64 (<code>-6.5%</code> a <code>-7.1%</code> vs 0.20.25)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> la reconnaissance complète de <code>RT_ALLOC_ZEROED_TAGGED</code> (RSS Unix <code>-3.0%</code> à <code>-9.1%</code> vs 0.20.26), la restauration des registres feuilles x86_64, la compaction slab macOS ARM64 et des binaires Linux/macOS x64 plus compacts (<code>-6.5%</code> à <code>-7.1%</code> vs 0.20.25)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> die durchgängige Erkennung von <code>RT_ALLOC_ZEROED_TAGGED</code> (Unix-RSS <code>-3.0%</code> bis <code>-9.1%</code> vs 0.20.26), wiederhergestellte x86_64-Leaf-Register, macOS-ARM64-Slab-Kompaktierung und kleinere Linux/macOS-x64-Binaries (<code>-6.5%</code> bis <code>-7.1%</code> vs 0.20.25)'),
    'ru': ('внедряет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> сквозное распознавание <code>RT_ALLOC_ZEROED_TAGGED</code> (RSS в Unix <code>-3.0%</code>–<code>-9.1%</code> vs 0.20.26), восстановление листовых регистров x86_64, компактификацию slab на macOS ARM64 и уменьшенные бинарники Linux/macOS x64 (<code>-6.5%</code>–<code>-7.1%</code> vs 0.20.25)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.27">0.20.27</a> reconhecimento completo de <code>RT_ALLOC_ZEROED_TAGGED</code> (RSS no Unix <code>-3.0%</code> a <code>-9.1%</code> vs 0.20.26), restauração de registradores folha x86_64, compactação slab no macOS ARM64 e binários menores no Linux/macOS x64 (<code>-6.5%</code> a <code>-7.1%</code> vs 0.20.25)'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.25</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.27</a> {lead}{tail}</p>\n'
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
