#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.18.5 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-18-5'
PREV = '/blog/xu-0-18-4'

LEAD = {
    'en': ('consolidates the 0.18.3–0.18.5 release wave—adding <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code>, and JSON arena encoding; '
           'upgrading SwissTable maps to 16-slot SIMD, <code>strings</code> to SIMD + Two-Way, <code>sort</code> to BlockQuicksort, and <code>suffixarray</code> to <code>O(n)</code> SA-IS; '
           'landing MIR R18–R31, backend phases 20–31, XuOS v0.50–v0.57, optimizer soundness gates <code>R16</code>–<code>R18</code>, and the <code>wasm32</code> <code>MI_NOP</code> lowering fix'),
    'zh': ('汇聚 0.18.3–0.18.5 全部升级——新增 <code>database/sqlite</code>、<code>encoding/protobuf</code>、<code>net/oauth2</code>、<code>net/dns</code>、<code>time/cron</code> 与 JSON arena 编码器，'
           '将 SwissTable 哈希表升级为 16 槽 SIMD、<code>strings</code> 升级为 SIMD + Two-Way、<code>sort</code> 升级为 BlockQuicksort、<code>suffixarray</code> 升级为 <code>O(n)</code> SA-IS，'
           '并落地 MIR R18–R31、后端 Phases 20–31、XuOS v0.50–v0.57、<code>R16</code>–<code>R18</code> 健全性门禁与 <code>wasm32</code> <code>MI_NOP</code> 降级修复'),
    'zh-tw': ('匯聚 0.18.3–0.18.5 全部升級——新增 <code>database/sqlite</code>、<code>encoding/protobuf</code>、<code>net/oauth2</code>、<code>net/dns</code>、<code>time/cron</code> 與 JSON arena 編碼，'
              '將 SwissTable 升級為 16 槽 SIMD、<code>strings</code> 升級為 SIMD + Two-Way、<code>sort</code> 升級為 BlockQuicksort、<code>suffixarray</code> 升級為 <code>O(n)</code> SA-IS，'
              '並落地 MIR R18–R31、後端 Phases 20–31、XuOS v0.50–v0.57、<code>R16</code>–<code>R18</code> 健全性門禁與 <code>wasm32</code> <code>MI_NOP</code> 降級修復'),
    'ja': ('0.18.3–0.18.5 の全更新を統合し、<code>database/sqlite</code>・<code>encoding/protobuf</code>・<code>net/oauth2</code>・<code>net/dns</code>・<code>time/cron</code>・JSON アリーナ符号化、'
           '16 スロット SIMD SwissTable、SIMD+Two-Way <code>strings</code>、BlockQuicksort、<code>O(n)</code> SA-IS、MIR R18–R31・バックエンド Phases 20–31・XuOS v0.50–v0.57・<code>R16</code>–<code>R18</code>・<code>wasm32</code> <code>MI_NOP</code> 修正を搭載し'),
    'ko': ('0.18.3–0.18.5의 모든 업그레이드를 통합해 <code>database/sqlite</code>·<code>encoding/protobuf</code>·<code>net/oauth2</code>·<code>net/dns</code>·<code>time/cron</code>·JSON 아레나 인코딩, '
           '16슬롯 SIMD SwissTable·SIMD+Two-Way <code>strings</code>·BlockQuicksort·<code>O(n)</code> SA-IS, MIR R18–R31·백엔드 Phases 20–31·XuOS v0.50–v0.57 및 <code>R16</code>–<code>R18</code>·<code>wasm32</code> <code>MI_NOP</code> 수정을 포함하며'),
    'es': ('consolida las mejoras de 0.18.3–0.18.5—añadiendo <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code> y codificación JSON arena; '
           'SwissTable SIMD de 16 ranuras, <code>strings</code> SIMD + Two-Way, BlockQuicksort y SA-IS <code>O(n)</code>; MIR R18–R31, fases 20–31, XuOS v0.50–v0.57, puertas <code>R16</code>–<code>R18</code> y corrección <code>wasm32</code> <code>MI_NOP</code>'),
    'fr': ('réunit les avancées de 0.18.3–0.18.5 — <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code> et encodage arena JSON, '
           'SwissTable SIMD 16 emplacements, <code>strings</code> SIMD + Two-Way, BlockQuicksort, SA-IS <code>O(n)</code>, MIR R18–R31, phases 20–31, XuOS v0.50–v0.57 et correctifs <code>R16</code>–<code>R18</code> / <code>wasm32</code> <code>MI_NOP</code>'),
    'de': ('vereint die Neuerungen aus 0.18.3–0.18.5 — ergänzt <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code> &amp; JSON-Arena-Encoder, '
           '16-Slot-SIMD SwissTable, SIMD+Two-Way <code>strings</code>, BlockQuicksort, <code>O(n)</code> SA-IS, MIR R18–R31, Backend-Phasen 20–31, XuOS v0.50–v0.57 sowie <code>R16</code>–<code>R18</code> &amp; <code>wasm32</code>-<code>MI_NOP</code>-Fix'),
    'ru': ('объединяет улучшения 0.18.3–0.18.5: добавляет <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code> и arena-кодировщик JSON; '
           '16-слотовый SIMD SwissTable, SIMD+Two-Way <code>strings</code>, BlockQuicksort, <code>O(n)</code> SA-IS, MIR R18–R31, фазы 20–31, XuOS v0.50–v0.57 и исправления <code>R16</code>–<code>R18</code> / <code>wasm32</code> <code>MI_NOP</code>'),
    'pt-br': ('consolida os avanços de 0.18.3–0.18.5 — incluindo <code>database/sqlite</code>, <code>encoding/protobuf</code>, <code>net/oauth2</code>, <code>net/dns</code>, <code>time/cron</code> e codificador arena JSON; '
              'SwissTable SIMD 16 slots, <code>strings</code> SIMD + Two-Way, BlockQuicksort, SA-IS <code>O(n)</code>, MIR R18–R31, backend 20–31, XuOS v0.50–v0.57 e correções <code>R16</code>–<code>R18</code> / <code>wasm32</code> <code>MI_NOP</code>'),
}

TAIL = {
    'en': ' and passes all {benches} canonical benchmarks across six platforms ({runs}, all passed; measured on 0.18.4 with identical native codegen).',
    'zh': '，并通过六大平台全部 {benches} 项横测（{runs} 全量通过；实测于原生代码生成一致的 0.18.4）。',
    'zh-tw': '，並通過六大平台全部 {benches} 項基準橫測（{runs} 全量通過；實測於原生程式碼產生一致的 0.18.4）。',
    'ja': '、全 6 プラットフォーム {benches} ベンチマーク（{runs}・全件合格、ネイティブコード生成同一の 0.18.4 で計測）を達成しました。',
    'ko': ', 6개 플랫폼 {benches}개 벤치마크({runs}, 전량 통과; 네이티브 코드 생성이 동일한 0.18.4 기준 측정)를 통과했습니다.',
    'es': ' y supera los {benches} benchmarks en seis plataformas ({runs}, todos aprobados; medidos en 0.18.4 con idéntica generación nativa).',
    'fr': ' et réussit les {benches} benchmarks sur six plateformes ({runs}, tous réussis ; mesurés sur 0.18.4 avec génération native identique).',
    'de': ' und besteht alle {benches} Benchmarks auf sechs Plattformen ({runs}, alle bestanden; gemessen auf 0.18.4 bei identischer nativer Codegenerierung).',
    'ru': ' и проходит все {benches} бенчмарк на шести платформах ({runs}, все пройдены; измерено на 0.18.4 при идентичной нативной кодогенерации).',
    'pt-br': ' e passa em todos os {benches} benchmarks em seis plataformas ({runs}, todos aprovados; medidos no 0.18.4 com geração nativa idêntica).',
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benches', type=int, required=True)
    parser.add_argument('--runs', required=True, help='e.g. 918/918')
    args = parser.parse_args()

    for lang, lead in LEAD.items():
        path = ROOT / f'content/{lang}/home.html'
        text = path.read_text(encoding='utf-8')
        marker = '<a href="' + PREV + '">Xu 0.18.4</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.18.5</a> {lead}{tail}</p>\n'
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
