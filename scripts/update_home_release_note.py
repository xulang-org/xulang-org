#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.28 release.

Run after importing the Actions benchmark run so the bench count matches
www/benchmarks.json.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREV = '/blog/xu-0-20-27'
BLOG = '/blog/xu-0-20-28'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> with three rounds of general compile-speed, memory, size, and codegen optimizations (<code>-17.15%</code> compile wall, <code>-15.52%</code> peak footprint, <code>-1.01%</code> to <code>-3.13%</code> binary size geomean across six platforms), native PE32+ DWARF v4 (<code>-g</code>), unreachable-<code>MI_ADDR</code> tail-call safety, and 15 compiler monolith splits'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> 中落地三轮通用编译速度/内存/体积/代码生成优化（编译墙钟 <code>-17.15%</code>、峰值内存 <code>-15.52%</code>、六平台产物体积几何均值 <code>-1.01% ~ -3.13%</code>）、原生 PE32+ DWARF v4（<code>-g</code>）、不可达 <code>MI_ADDR</code> 尾调用修复及 15 个编译器单体拆分'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> 落地三輪通用編譯速度/記憶體/體積/程式碼產生優化（編譯牆鐘 <code>-17.15%</code>、峰值記憶體 <code>-15.52%</code>、六平台產物體積幾何均值 <code>-1.01% ~ -3.13%</code>）、原生 PE32+ DWARF v4（<code>-g</code>）、不可達 <code>MI_ADDR</code> 尾呼叫修復與 15 個編譯器單體拆分'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> で 3 ラウンドの汎用最適化（コンパイル時間 <code>-17.15%</code>、ピークメモリ <code>-15.52%</code>、全 6 プラットフォームのバイナリサイズ <code>-1.01% ~ -3.13%</code>）、ネイティブ PE32+ DWARF v4（<code>-g</code>）、到達不能 <code>MI_ADDR</code> 末尾呼び出し修正、15 ファイル分割を提供します'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a>에서 3라운드 범용 최적화(컴파일 시간 <code>-17.15%</code>, 피크 메모리 <code>-15.52%</code>, 6개 플랫폼 바이너리 크기 <code>-1.01% ~ -3.13%</code>), 네이티브 PE32+ DWARF v4(<code>-g</code>), 도달 불가 <code>MI_ADDR</code> 꼬리 호출 수정 및 15개 파일 분리를 제공합니다'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> tres rondas de optimizaciones generales (<code>-17.15%</code> compilación, <code>-15.52%</code> memoria pico, <code>-1.01%</code> a <code>-3.13%</code> tamaño en seis plataformas), PE32+ DWARF v4 nativo (<code>-g</code>), corrección de tail calls con <code>MI_ADDR</code> inalcanzable y 15 divisiones de monolitos'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> trois cycles d’optimisations générales (<code>-17.15%</code> compilation, <code>-15.52%</code> mémoire pic, <code>-1.01%</code> à <code>-3.13%</code> taille sur six plateformes), PE32+ DWARF v4 natif (<code>-g</code>), correctif tail call sur <code>MI_ADDR</code> inaccessible et 15 découpages de monolithes'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> drei Runden allgemeiner Optimierungen (<code>-17.15%</code> Kompilierzeit, <code>-15.52%</code> Spitzen-Speicher, <code>-1.01%</code> bis <code>-3.13%</code> Binärgröße auf sechs Plattformen), natives PE32+ DWARF v4 (<code>-g</code>), Tail-Call-Fix für unerreichbares <code>MI_ADDR</code> und 15 Monolith-Splits'),
    'ru': ('внедряет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> три раунда общих оптимизаций (<code>-17.15%</code> время компиляции, <code>-15.52%</code> пиковая память, <code>-1.01%</code>–<code>-3.13%</code> размер бинарников на шести платформах), нативный PE32+ DWARF v4 (<code>-g</code>), фикс tail call для недостижимого <code>MI_ADDR</code> и 15 разделений монолитов'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.28">0.20.28</a> três rodadas de otimizações gerais (<code>-17.15%</code> compilação, <code>-15.52%</code> memória pico, <code>-1.01%</code> a <code>-3.13%</code> tamanho em seis plataformas), PE32+ DWARF v4 nativo (<code>-g</code>), correção de tail calls com <code>MI_ADDR</code> inalcançável e 15 divisões de monólitos'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.27</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.28</a> {lead}{tail}</p>\n'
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
