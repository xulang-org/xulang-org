#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.17.0 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-17-0'
PREV = '/blog/xu-0-16-8'

LEAD = {
    'en': ('adopts an enforced DAG compiler architecture with parallel codegen (<code>-j N</code>), delivers '
           '<code>@obligation</code> linear resource contracts, guarded recurrence folding, <code>@tap</code> static hooks, '
           '<code>xu introspect</code>, <code>--diag-format=json</code>, and <code>xu-lsp 0.2.0</code>, adds '
           '<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code> targets, and optimizes <code>f32</code> FP '
           'regalloc and precompiled <code>ServeMux</code> routing'),
    'zh': ('将编译器重构为显式 DAG 分层架构并支持并行代码生成（<code>-j N</code>），落地 <code>@obligation</code> '
           '线性契约、有界递推折叠、静态 <code>@tap</code> 钩子与 JSON 特化序列化，新增 <code>xu introspect</code>、'
           '<code>--diag-format=json</code> 与 <code>xu-lsp 0.2.0</code>，支持 <code>xuos-x64</code>/<code>xuos-arm64</code> '
           '<code>.xex</code> 目标并优化 <code>f32</code> FP 寄存器分配与 <code>ServeMux</code> 路由'),
    'zh-tw': ('將編譯器重構為顯式 DAG 分層架構並支援並行程式碼產生（<code>-j N</code>），落地 <code>@obligation</code> '
              '線性契約、有界遞迴折疊、靜態 <code>@tap</code> 鉤子與 JSON 特化序列化，新增 <code>xu introspect</code>、'
              '<code>--diag-format=json</code> 與 <code>xu-lsp 0.2.0</code>，支援 <code>xuos-x64</code>/<code>xuos-arm64</code> '
              '<code>.xex</code> 目標並最佳化 <code>f32</code> FP 暫存器配置與 <code>ServeMux</code> 路由'),
    'ja': ('コンパイラを厳密な DAG レイヤ構造と並列コード生成（<code>-j N</code>）へ刷新し、<code>@obligation</code> '
           '線形契約・漸化式畳み込み・静的 <code>@tap</code> フック・<code>xu introspect</code>・<code>--diag-format=json</code>・'
           '<code>xu-lsp 0.2.0</code>・<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code>・<code>f32</code> FP レジスタ割り当て・'
           '事前コンパイル済み <code>ServeMux</code> を導入して'),
    'ko': ('컴파일러를 엄격한 DAG 계층과 병렬 코드 생성(<code>-j N</code>)으로 재구성하고 <code>@obligation</code> '
           '선형 계약·점화식 폴딩·정적 <code>@tap</code> 훅·<code>xu introspect</code>·<code>--diag-format=json</code>·'
           '<code>xu-lsp 0.2.0</code>·<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code> 및 <code>f32</code> FP 레지스터 할당·'
           '<code>ServeMux</code> 사전 컴파일을 제공하며'),
    'es': ('adopta una arquitectura de compilador DAG en capas con generación paralela (<code>-j N</code>), añade '
           'contratos lineales <code>@obligation</code>, plegado de recurrencias, ganchos <code>@tap</code>, '
           '<code>xu introspect</code>, <code>--diag-format=json</code> y <code>xu-lsp 0.2.0</code>, objetivos '
           '<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code> y optimizaciones de registros FP <code>f32</code> y <code>ServeMux</code>'),
    'fr': ('adopte une architecture DAG en couches avec génération parallèle (<code>-j N</code>), introduit '
           'les contrats linéaires <code>@obligation</code>, le repli de récurrences, les hooks <code>@tap</code>, '
           '<code>xu introspect</code>, <code>--diag-format=json</code> et <code>xu-lsp 0.2.0</code>, les cibles '
           '<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code>, l’allocation FP <code>f32</code> et <code>ServeMux</code> précompilé'),
    'de': ('führt eine geschichtete DAG-Compiler-Architektur mit parallelem Codegen (<code>-j N</code>), '
           'lineare <code>@obligation</code>-Kontrakte, Recurrence-Folding, statische <code>@tap</code>-Hooks, '
           '<code>xu introspect</code>, <code>--diag-format=json</code> und <code>xu-lsp 0.2.0</code>, native '
           '<code>xuos-x64</code>/<code>xuos-arm64</code>-<code>.xex</code>-Targets sowie <code>f32</code>-FP-Regalloc und vorkompiliertes <code>ServeMux</code> ein'),
    'ru': ('внедряет слоистую DAG-архитектуру компилятора с параллельной кодогенерацией (<code>-j N</code>), '
           'линейные контракты <code>@obligation</code>, свёртку рекуррентных циклов, статические хуки <code>@tap</code>, '
           '<code>xu introspect</code>, <code>--diag-format=json</code> и <code>xu-lsp 0.2.0</code>, цели '
           '<code>xuos-x64</code>/<code>xuos-arm64</code> (<code>.xex</code>), распределение FP <code>f32</code> и предкомпиляцию <code>ServeMux</code>'),
    'pt-br': ('adota arquitetura de compilador DAG em camadas com geração paralela (<code>-j N</code>), entrega '
              'contratos lineares <code>@obligation</code>, dobramento de recorrências, hooks <code>@tap</code>, '
              '<code>xu introspect</code>, <code>--diag-format=json</code> e <code>xu-lsp 0.2.0</code>, alvos '
              '<code>xuos-x64</code>/<code>xuos-arm64</code> <code>.xex</code>, alocação FP <code>f32</code> e <code>ServeMux</code> pré-compilado'),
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
        marker = '<a href="' + PREV + '">Xu 0.16.8</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.17.0</a> {lead}{tail}</p>\n'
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
