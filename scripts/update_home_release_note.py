#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.17.1 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-17-1'
PREV = '/blog/xu-0-17-0'

LEAD = {
    'en': ('migrates compiler IR and buffers to dense <code>[]u8</code>/<code>72B</code> <code>MInstr</code> layouts '
           'with adaptive parallel codegen, adds priority-driven greedy regalloc, ARM64 NEON <code>fmla.2d</code>/'
           '<code>VF=4</code>/<code>VF=8</code> auto-vectorization, and MIR Phases 1–8 loop/BCE/divc passes, and ships '
           '<code>#container/arena</code>, <code>#container/soa</code>, zero-alloc <code>#strings</code> views, and ESP32-P4 support'),
    'zh': ('将编译器 IR 与代码缓冲迁移至 <code>[]u8</code>/<code>72B</code> <code>MInstr</code> 紧凑布局与自适应并行代码生成，'
           '引入优先级贪心寄存器分配、ARM64 NEON 自动向量化与 MIR Phases 1–8 循环/BCE/除法优化，并新增 '
           '<code>#container/arena</code>、<code>#container/soa</code>、零分配 <code>#strings</code> 视图与 ESP32-P4 目标支持'),
    'zh-tw': ('將編譯器 IR 與程式碼緩衝遷移至 <code>[]u8</code>/<code>72B</code> <code>MInstr</code> 緊湊佈局與自適應並行程式碼產生，'
              '引入優先級貪心暫存器配置、ARM64 NEON 自動向量化與 MIR Phases 1–8 迴圈/BCE/除法最佳化，並新增 '
              '<code>#container/arena</code>、<code>#container/soa</code>、零分配 <code>#strings</code> 視圖與 ESP32-P4 支援'),
    'ja': ('コンパイラ IR を <code>[]u8</code>/<code>72B</code> <code>MInstr</code> へ高密度化・適応的並列化し、'
           '優先度付き貪欲レジスタ割当・ARM64 NEON 自動ベクトル化・MIR Phases 1–8 最適化・'
           '<code>#container/arena</code>・<code>#container/soa</code>・ESP32-P4 対応を導入して'),
    'ko': ('컴파일러 IR을 <code>[]u8</code>/<code>72B</code> <code>MInstr</code>로 고밀도화하고 우선순위 탐욕 레지스터 할당·'
           'ARM64 NEON 자동 벡터화·MIR Phases 1–8 최적화·<code>#container/arena</code>·<code>#container/soa</code>·'
           'ESP32-P4 지원을 추가해'),
    'es': ('compacta el IR a <code>[]u8</code>/<code>72B</code> <code>MInstr</code> con generación paralela adaptativa, '
           'incorpora regalloc por prioridad, autovectorización ARM64 NEON y MIR Fases 1–8, y añade '
           '<code>#container/arena</code>, <code>#container/soa</code>, vistas <code>#strings</code> y soporte ESP32-P4'),
    'fr': ('compacte l’IR en <code>[]u8</code>/<code>72B</code> <code>MInstr</code> avec génération parallèle adaptative, '
           'ajoute regalloc par priorité, auto-vectorisation ARM64 NEON et passes MIR Phases 1–8, ainsi que '
           '<code>#container/arena</code>, <code>#container/soa</code>, vues <code>#strings</code> et support ESP32-P4'),
    'de': ('verdichtet die Compiler-IR auf <code>[]u8</code>/<code>72B</code>-<code>MInstr</code> mit adaptivem parallelem Codegen, '
           'ergänzt Prioritäts-Regalloc, ARM64 NEON-Vektorisierung und MIR-Phasen 1–8 sowie '
           '<code>#container/arena</code>, <code>#container/soa</code> und ESP32-P4-Support'),
    'ru': ('уплотняет IR до <code>[]u8</code>/<code>72B</code> <code>MInstr</code> с адаптивной параллельной кодогенерацией, '
           'добавляет приоритетный regalloc, автовекторизацию ARM64 NEON, проходы MIR фаз 1–8, '
           '<code>#container/arena</code>, <code>#container/soa</code> и поддержку ESP32-P4'),
    'pt-br': ('compacta a IR para <code>[]u8</code>/<code>72B</code> <code>MInstr</code> com geração paralela adaptativa, '
              'adiciona regalloc por prioridade, autovetorização ARM64 NEON e passes MIR Fases 1–8, além de '
              '<code>#container/arena</code>, <code>#container/soa</code> e suporte a ESP32-P4'),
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
        marker = '<a href="' + PREV + '">Xu 0.17.0</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.17.1</a> {lead}{tail}</p>\n'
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
