#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.18.2 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-18-2'
PREV = '/blog/xu-0-18-1'

LEAD = {
    'en': ('isolates runtime global slot <code>G_MEDIUM_BYTES</code> (slot <code>166</code>) from <code>G_FFI_CACHE</code> (slot <code>13</code>) '
           'with cross-platform gate <code>R15_medium_freelist_ffi_slot_isolation</code>, alongside the 0.18 suite '
           '(<code>${name}</code> interpolation, path-sensitive disjoint borrows, <code>Opt#&amp;T</code>, <code>--fast</code>, slice drop reuse, '
           '<code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, comptime reflection, <code>@acquire</code>/<code>@release</code> FFI, and Z3 MIR verification)'),
    'zh': ('将运行时全局槽位 <code>G_MEDIUM_BYTES</code>（槽位 <code>166</code>）与 <code>G_FFI_CACHE</code>（槽位 <code>13</code>）彻底隔离并新增跨平台门禁 '
           '<code>R15_medium_freelist_ffi_slot_isolation</code>，完整延续 0.18 系列特性（<code>${name}</code> 插值、路径敏感借用、<code>Opt#&amp;T</code>、'
           '<code>--fast</code>、切片原地复用、<code>split_mut</code>、<code>xu.scope</code>、<code>sync.Shared#T</code>、编译期字段反射、<code>@acquire</code>/<code>@release</code> FFI 与 Z3 MIR 验证）'),
    'zh-tw': ('將執行期全域槽位 <code>G_MEDIUM_BYTES</code>（槽位 <code>166</code>）與 <code>G_FFI_CACHE</code>（槽位 <code>13</code>）徹底隔離並新增跨平台門禁 '
              '<code>R15_medium_freelist_ffi_slot_isolation</code>，完整延續 0.18 系列特性（<code>${name}</code> 插值、路徑敏感借用、<code>Opt#&amp;T</code>、'
              '<code>--fast</code>、切片原地複用、<code>split_mut</code>、<code>xu.scope</code>、<code>sync.Shared#T</code>、編譯期欄位反射、<code>@acquire</code>/<code>@release</code> FFI 與 Z3 MIR 驗證）'),
    'ja': ('ランタイムのグローバルスロット <code>G_MEDIUM_BYTES</code>（<code>166</code>）を <code>G_FFI_CACHE</code>（<code>13</code>）から分離し回帰テスト '
           '<code>R15_medium_freelist_ffi_slot_isolation</code> を追加するとともに、0.18 の全機能（<code>${name}</code> 補間・パス感応借用・<code>Opt#&amp;T</code>・'
           '<code>--fast</code>・スライス再利用・<code>split_mut</code>・<code>xu.scope</code>・<code>sync.Shared#T</code>・コンパイル時リフレクション・FFI 契約・Z3 MIR 検証）を備えており'),
    'ko': ('런타임 전역 슬롯 <code>G_MEDIUM_BYTES</code>(<code>166</code>)를 <code>G_FFI_CACHE</code>(<code>13</code>)와 격리하고 회귀 게이트 '
           '<code>R15_medium_freelist_ffi_slot_isolation</code>을 추가했으며 0.18 전체 기능(<code>${name}</code> 보간·경로 민감 대여·<code>Opt#&amp;T</code>·'
           '<code>--fast</code>·슬라이스 재사용·<code>split_mut</code>·<code>xu.scope</code>·<code>sync.Shared#T</code>·컴파일 타임 리플렉션·FFI 계약·Z3 MIR 검증)과 함께'),
    'es': ('aísla la ranura global <code>G_MEDIUM_BYTES</code> (<code>166</code>) de <code>G_FFI_CACHE</code> (<code>13</code>) con la puerta '
           '<code>R15_medium_freelist_ffi_slot_isolation</code> e incluye toda la serie 0.18 (interpolación <code>${name}</code>, préstamos disjuntos, '
           '<code>Opt#&amp;T</code>, <code>--fast</code>, reutilización de slices, <code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, reflexión comptime, FFI y Z3 MIR)'),
    'fr': ('isole le slot global <code>G_MEDIUM_BYTES</code> (<code>166</code>) de <code>G_FFI_CACHE</code> (<code>13</code>) avec la porte '
           '<code>R15_medium_freelist_ffi_slot_isolation</code> et embarque toute la série 0.18 (interpolation <code>${name}</code>, emprunts disjoints, '
           '<code>Opt#&amp;T</code>, <code>--fast</code>, réemploi de slices, <code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, réflexion comptime, FFI et Z3 MIR)'),
    'de': ('trennt den globalen Runtime-Slot <code>G_MEDIUM_BYTES</code> (<code>166</code>) von <code>G_FFI_CACHE</code> (<code>13</code>) samt Regressionstest '
           '<code>R15_medium_freelist_ffi_slot_isolation</code> und umfasst das komplette 0.18-Paket (<code>${name}</code>-Interpolation, pfadsensitive Borrows, '
           '<code>Opt#&amp;T</code>, <code>--fast</code>, Slice-Reuso, <code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, Comptime-Reflexion, FFI und Z3-MIR)'),
    'ru': ('изолирует глобальный слот среды выполнения <code>G_MEDIUM_BYTES</code> (<code>166</code>) от <code>G_FFI_CACHE</code> (<code>13</code>) с тестом '
           '<code>R15_medium_freelist_ffi_slot_isolation</code> и включает весь набор 0.18 (интерполяция <code>${name}</code>, раздельные заимствования, '
           '<code>Opt#&amp;T</code>, <code>--fast</code>, переиспользование срезов, <code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, comptime-рефлексия, FFI и Z3 MIR)'),
    'pt-br': ('isola o slot global de runtime <code>G_MEDIUM_BYTES</code> (<code>166</code>) de <code>G_FFI_CACHE</code> (<code>13</code>) com o teste '
              '<code>R15_medium_freelist_ffi_slot_isolation</code> e reúne todos os recursos 0.18 (interpolação <code>${name}</code>, empréstimos disjuntos, '
              '<code>Opt#&amp;T</code>, <code>--fast</code>, reuso de slices, <code>split_mut</code>, <code>xu.scope</code>, <code>sync.Shared#T</code>, reflexão comptime, FFI e Z3 MIR)'),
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
    parser.add_argument('--runs', required=True, help='e.g. 918/918')
    args = parser.parse_args()

    for lang, lead in LEAD.items():
        path = ROOT / f'content/{lang}/home.html'
        text = path.read_text(encoding='utf-8')
        marker = '<a href="' + PREV + '">Xu 0.18.1</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.18.2</a> {lead}{tail}</p>\n'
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
