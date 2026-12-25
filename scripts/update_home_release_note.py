#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.25 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-20-25'
PREV = '/blog/xu-0-20-24'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> with a 4 KiB headerless slab allocator (<code>expr_tree</code> Peak RSS <code>-7.8%</code> to <code>-23.1%</code>), linearized SLP/BCE/GVN scans (<code>loop_sum</code> cold <code>-24.2%</code>), Windows Winsock decoupling (<code>windows-arm64 -7.77%</code>, <code>windows-x64 -7.14%</code>), loop-weighted regalloc coalescing + <code>fstat</code> <code>read_file</code> + x64 <code>test-select</code> fusion, and hardened <code>database/sqlite</code> defaults'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> 中引入 4 KiB 零字节头 Slab 分配器（<code>expr_tree</code> 峰值 RSS <code>-7.8% ~ -23.1%</code>）、SLP/BCE/GVN 去二次化扫描（<code>loop_sum</code> 冷编译 <code>-24.2%</code>）、Windows 解耦 Winsock（<code>windows-arm64 -7.77%</code>、<code>windows-x64 -7.14%</code>）、循环加权拷贝合并 + <code>fstat</code> <code>read_file</code> + x64 <code>test-select</code> 融合以及 <code>database/sqlite</code> 默认安全加固'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> 引入 4 KiB 零位元組標頭 Slab 分配器（<code>expr_tree</code> 峰值 RSS <code>-7.8% ~ -23.1%</code>）、SLP/BCE/GVN 去二次化掃描、Windows 解耦 Winsock（<code>-7.77% / -7.14%</code>）、迴圈加權拷貝合併與 <code>database/sqlite</code> 預設安全加固'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> で 4 KiB ヘッダレス Slab アロケータ（<code>expr_tree</code> RSS <code>-7.8% ~ -23.1%</code>）、SLP/BCE/GVN 線形化、Windows Winsock 分離（<code>-7.77% / -7.14%</code>）、<code>fstat</code> <code>read_file</code>・x64 <code>test-select</code> 融合、<code>database/sqlite</code> 安全既定値を導入しました'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a>에서 4 KiB 헤더리스 Slab 할당자(<code>expr_tree</code> RSS <code>-7.8% ~ -23.1%</code>), SLP/BCE/GVN 선형화, Windows Winsock 분리(<code>-7.77% / -7.14%</code>), <code>fstat</code> <code>read_file</code>·x64 <code>test-select</code> 융합 및 <code>database/sqlite</code> 기본 보안 강화를 제공합니다'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> un asignador slab sin cabecera de 4 KiB (<code>expr_tree</code> RSS <code>-7.8%</code> a <code>-23.1%</code>), escaneos SLP/BCE/GVN linealizados, desacoplamiento de Winsock en Windows (<code>-7.77% / -7.14%</code>), fusión <code>test-select</code> en x64 y seguridad predeterminada en <code>database/sqlite</code>'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> un allocateur slab 4 KiB sans en-tête (<code>expr_tree</code> RSS <code>-7.8%</code> à <code>-23.1%</code>), la linéarisation SLP/BCE/GVN, le découplage Winsock sous Windows (<code>-7.77% / -7.14%</code>), la fusion x64 <code>test-select</code> et le durcissement par défaut de <code>database/sqlite</code>'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> einen headerlosen 4-KiB-Slab-Allokator (<code>expr_tree</code> RSS <code>-7.8%</code> bis <code>-23.1%</code>), linearisierte SLP/BCE/GVN-Scans, Windows-Winsock-Entkopplung (<code>-7.77% / -7.14%</code>), x64-<code>test-select</code>-Fusion und sichere <code>database/sqlite</code>-Standards'),
    'ru': ('внедряет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> беззаголовочный slab-аллокатор 4 КиБ (<code>expr_tree</code> RSS <code>-7.8%</code>–<code>-23.1%</code>), линеаризованные сканы SLP/BCE/GVN, отвязку Winsock в Windows (<code>-7.77% / -7.14%</code>), слияние x64 <code>test-select</code> и безопасные настройки <code>database/sqlite</code>'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.25">0.20.25</a> um alocador slab de 4 KiB sem cabeçalho (<code>expr_tree</code> RSS <code>-7.8%</code> a <code>-23.1%</code>), varreduras SLP/BCE/GVN linearizadas, desacoplamento do Winsock no Windows (<code>-7.77% / -7.14%</code>), fusão x64 <code>test-select</code> e padrões seguros em <code>database/sqlite</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.24</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.25</a> {lead}{tail}</p>\n'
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
