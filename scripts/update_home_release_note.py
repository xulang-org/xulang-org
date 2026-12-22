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

BLOG = '/blog/xu-0-20-6'
PREV = '/blog/xu-0-20-5'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> with 14-stage LPT parallel MIR optimization (self-host <code>50s → 25s</code>), 56-package lazy <code>.xub</code> deferral, shared single-parse <code>@xu/frontend</code>, <code>regexp</code> ASCII/UTF-8 specialization (<code>-30.7%</code>), 16B static ELF alignment, ARM64 <code>adds</code>/<code>subs</code> fusion &amp; multi-use <code>shl → add</code> cloning (<code>plb2_nqueen</code> <code>-22.2%</code>), dynamic/clamp-diamond slice narrowing (<code>-34%</code> to <code>-47.6%</code> RSS), medium-block OS page reclamation, and OS parking/WASI/<code>opt_loop_vrp</code> hardening'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> 中落地 14 阶段 LPT 并行 MIR 管线（冷自举 <code>50s → 25s</code>）、56 包 <code>.xub</code> 延迟加载、共享单遍 <code>@xu/frontend</code>、<code>regexp</code> ASCII/UTF-8 DFA 特化（<code>-30.7%</code>）、16B 静态 ELF 对齐、ARM64 <code>adds</code>/<code>subs</code> 融合与多用途 <code>shl → add</code> 克隆（<code>plb2_nqueen</code> <code>-22.2%</code>）、动态/夹紧菱形切片收窄（RSS <code>-34%</code> 至 <code>-47.6%</code>）、中型块 OS 页回收及 futex/<code>ulock</code>/WASI/<code>opt_loop_vrp</code> 加固'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> 落地 14 階段 LPT 並行 MIR 管線（自舉 <code>50s → 25s</code>）、56 包 <code>.xub</code> 延遲載入、共享 <code>@xu/frontend</code>、<code>regexp</code> 特化（<code>-30.7%</code>）、ARM64 <code>adds</code>/<code>subs</code> 融合（<code>plb2_nqueen</code> <code>-22.2%</code>）、切片收窄（RSS <code>-34%</code> 至 <code>-47.6%</code>）、中型塊頁回收與執行期加固'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> にて 14 段 LPT 並列 MIR パイプライン（自己ビルド <code>50s → 25s</code>）・56 パッケージ遅延 <code>.xub</code>・共有 <code>@xu/frontend</code>・<code>regexp</code> 特化（<code>-30.7%</code>）・16B 静的 ELF 整列・ARM64 <code>adds</code>/<code>subs</code> 融合（<code>plb2_nqueen</code> <code>-22.2%</code>）・スライス縮約（RSS <code>-34%</code>〜<code>-47.6%</code>）・中型ブロック回収・ランタイム強化を提供し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a>에서 14단계 LPT 병렬 MIR 파이프라인(셀프빌드 <code>50s → 25s</code>)·56패키지 지연 <code>.xub</code>·공유 <code>@xu/frontend</code>·<code>regexp</code> 특수화(<code>-30.7%</code>)·16B 정적 ELF 정렬·ARM64 <code>adds</code>/<code>subs</code> 융합(<code>plb2_nqueen</code> <code>-22.2%</code>)·슬라이스 축소(RSS <code>-34%</code>~<code>-47.6%</code>)·중형 블록 회수·런타임 강화를 적용하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> pipeline MIR paralelo LPT de 14 etapas (<code>50s → 25s</code>), carga <code>.xub</code> diferida en 56 paquetes, <code>@xu/frontend</code> compartido, especialización <code>regexp</code> (<code>-30.7%</code>), alineación ELF 16B, fusión ARM64 <code>adds</code>/<code>subs</code> (<code>plb2_nqueen</code> <code>-22.2%</code>), reducción de slices (<code>-34%</code> a <code>-47.6%</code> RSS) y endurecimiento del runtime'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> un pipeline MIR parallèle LPT en 14 étapes (<code>50s → 25s</code>), le chargement <code>.xub</code> paresseux sur 56 paquets, <code>@xu/frontend</code> partagé, la spécialisation <code>regexp</code> (<code>-30.7%</code>), l’alignement ELF 16B, la fusion ARM64 <code>adds</code>/<code>subs</code> (<code>plb2_nqueen</code> <code>-22.2%</code>), le rétrécissement de slices (<code>-34%</code> à <code>-47.6%</code> RSS) et le durcissement runtime'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> eine 14-stufige LPT-MIR-Pipeline (<code>50s → 25s</code>), verzögertes <code>.xub</code> für 56 Pakete, gemeinsames <code>@xu/frontend</code>, <code>regexp</code>-Spezialisierung (<code>-30.7%</code>), 16B-ELF-Ausrichtung, ARM64-<code>adds</code>/<code>subs</code>-Fusion (<code>plb2_nqueen</code> <code>-22.2%</code>), Slice-Narrowing (<code>-34%</code> bis <code>-47.6%</code> RSS) und Runtime-Härtung'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> 14-этапный LPT-конвейер MIR (<code>50s → 25s</code>), ленивую загрузку <code>.xub</code> для 56 пакетов, общий <code>@xu/frontend</code>, специализацию <code>regexp</code> (<code>-30.7%</code>), выравнивание ELF 16B, слияние ARM64 <code>adds</code>/<code>subs</code> (<code>plb2_nqueen</code> <code>-22.2%</code>), сужение срезов (<code>-34%</code>–<code>-47.6%</code> RSS) и усиление рантайма'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.6">0.20.6</a> pipeline MIR paralelo LPT de 14 etapas (<code>50s → 25s</code>), carregamento <code>.xub</code> preguiçoso em 56 pacotes, <code>@xu/frontend</code> compartilhado, especialização <code>regexp</code> (<code>-30.7%</code>), alinhamento ELF 16B, fusão ARM64 <code>adds</code>/<code>subs</code> (<code>plb2_nqueen</code> <code>-22.2%</code>), redução de slices (<code>-34%</code> a <code>-47.6%</code> RSS) e reforço do runtime'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.5</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.6</a> {lead}{tail}</p>\n'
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
