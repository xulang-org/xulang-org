#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.16.8 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-16-8'
PREV = '/blog/xu-0-16-7'

LEAD = {
    'en': ('persists interprocedural GVN call summaries in <code>fn_cache</code>, expands MIR '
           'byte-slice narrowing, <code>divc</code>, if-conversion, and small-loop unrolling optimizations, '
           'and hardens MIR reallocation and M:N multi-core scheduler entry retention'),
    'zh': ('在 <code>fn_cache</code> 中持久化过程间 GVN 调用摘要，扩展 MIR 字节切片窄化、<code>divc</code>、'
           'If-Conversion 与小循环展开优化，并修复窄化插指重分配与 M:N 多核调度入口保留问题'),
    'zh-tw': ('在 <code>fn_cache</code> 中持久化過程間 GVN 呼叫摘要，擴展 MIR 位元組切片窄化、<code>divc</code>、'
              'If-Conversion 與小迴圈展開最佳化，並修復窄化插指重配置與 M:N 多核排程入口保留問題'),
    'ja': ('<code>fn_cache</code> に手続き間 GVN 呼び出しサマリーを永続化し、MIR バイトスライス縮小・<code>divc</code>・'
           'If-Conversion・小ループ展開を拡張するとともに、命令再割り当てと M:N スケジューラエントリ保持を修正して'),
    'ko': ('<code>fn_cache</code>에 프로시저 간 GVN 호출 요약을 영속화하고 MIR 바이트 슬라이스 축소·<code>divc</code>·'
           'If-Conversion·소형 루프 언롤링을 확장하며 명령어 재할당 및 M:N 스케줄러 엔트리 유지를 강화해'),
    'es': ('persiste resúmenes GVN interprocedimentales en <code>fn_cache</code>, amplía las optimizaciones '
           'MIR de estrechamiento, <code>divc</code>, conversión if y desenrollado de bucles pequeños, '
           'y corrige la reasignación MIR y la retención del planificador M:N'),
    'fr': ('persiste les résumés GVN interprocéduraux dans <code>fn_cache</code>, étend les optimisations '
           'MIR de rétrécissement, <code>divc</code>, conversion conditionnelle et déroulage de petites boucles, '
           'et fiabilise la réallocation MIR ainsi que l’ordonnanceur M:N'),
    'de': ('persistiert interprozedurale GVN-Zusammenfassungen in <code>fn_cache</code>, erweitert MIR-Narrowing, '
           '<code>divc</code>, If-Conversion und Schleifenentrollung und härtet die MIR-Reallokation sowie den '
           'M:N-Scheduler'),
    'ru': ('сохраняет межпроцедурные сводки GVN в <code>fn_cache</code>, расширяет оптимизации MIR (сужение '
           'срезов, <code>divc</code>, if-конверсия и развёртка малых циклов) и исправляет перераспределение '
           'инструкций и удержание планировщика M:N'),
    'pt-br': ('persiste resumos GVN interprocedurais em <code>fn_cache</code>, expande otimizações MIR de '
              'estreitamento, <code>divc</code>, conversão if e desenrolamento de laços pequenos e corrige a '
              'realocação MIR e a retenção do escalonador M:N'),
}

TAIL = {
    'en': ' and passes all {benches} canonical benchmarks across six platforms ({runs}, 0 failures).',
    'zh': '，并通过六大平台全部 {benches} 项横测（{runs} 零失败）。',
    'zh-tw': '，並通過六大平台全部 {benches} 項基準橫測（{runs} 零失敗）。',
    'ja': '、全 6 プラットフォーム {benches} ベンチマーク（{runs}・失敗 0）を達成しました。',
    'ko': ', 6개 플랫폼 {benches}개 벤치마크({runs}, 실패 0건)를 통과했습니다.',
    'es': ' y supera los {benches} benchmarks en seis plataformas ({runs}, 0 fallos).',
    'fr': ' et réussit les {benches} benchmarks sur six plateformes ({runs}, 0 échec).',
    'de': ' und besteht alle {benches} Benchmarks auf sechs Plattformen ({runs}, 0 Fehler).',
    'ru': ' и проходит все {benches} бенчмарк на шести платформах ({runs}, 0 сбоев).',
    'pt-br': ' e passa em todos os {benches} benchmarks em seis plataformas ({runs}, 0 falhas).',
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benches', type=int, required=True)
    parser.add_argument('--runs', required=True, help='e.g. 726/726')
    args = parser.parse_args()

    for lang, lead in LEAD.items():
        path = ROOT / f'content/{lang}/home.html'
        text = path.read_text(encoding='utf-8')
        marker = '<a href="' + PREV + '">Xu 0.16.7</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.16.8</a> {lead}{tail}</p>\n'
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
