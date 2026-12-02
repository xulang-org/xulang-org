#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.16.7 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-16-7'
PREV = '/blog/xu-0-16-6'

LEAD = {
    'en': ('extends typed read-only <code>const</code> lookup-table lowering and hoists tables across '
           'the compiler, standard library, and CLI tools, introduces the native Regexp DFA engine with '
           'Unicode parity alongside SIMD and MIR optimizations, and adds persistent stdlib AST and '
           'function codegen caches'),
    'zh': ('完善类型化只读 <code>const</code> 查找表降级并完成编译器、标准库与 CLI 工具的常量表提升，'
           '引入支持完整 Unicode 的原生 Regexp DFA 引擎与多项 SIMD/MIR 优化，并新增标准库 AST 与函数代码生成缓存'),
    'zh-tw': ('完善型別化唯讀 <code>const</code> 查找表降級並完成編譯器、標準函式庫與 CLI 工具的常數表提升，'
              '引入支援完整 Unicode 的原生 Regexp DFA 引擎與多項 SIMD/MIR 最佳化，並新增標準函式庫 AST 與函式程式碼生成快取'),
    'ja': ('型付き読み取り専用 <code>const</code> ルックアップテーブルのローワリングとコンパイラ・標準ライブラリ・'
           'CLI ツール全体でのテーブル引き上げを実装し、Unicode 対応のネイティブ Regexp DFA エンジンと '
           'SIMD/MIR 最適化、さらに標準ライブラリ AST と関数コード生成キャッシュを導入して'),
    'ko': ('타입 지정 읽기 전용 <code>const</code> 룩업 테이블 로어링과 컴파일러·표준 라이브러리·CLI 도구 전반의 '
           '테이블 호이스팅을 확장하고, Unicode 호환 네이티브 Regexp DFA 엔진과 SIMD/MIR 최적화, '
           '표준 라이브러리 AST 및 함수 코드 생성 캐시를 도입해'),
    'es': ('amplía el descenso de tablas de búsqueda <code>const</code> tipadas de solo lectura y '
           'promueve tablas en compilador, biblioteca estándar y herramientas CLI, introduce el motor '
           'nativo Regexp DFA con paridad Unicode junto con optimizaciones SIMD/MIR y añade cachés '
           'persistentes de AST estándar y generación de código por función'),
    'fr': ('étend l’abaissement des tables de correspondance <code>const</code> typées en lecture seule '
           'et hisse les tables à travers le compilateur, la bibliothèque standard et les outils CLI, '
           'introduit le moteur natif Regexp DFA avec parité Unicode ainsi que des optimisations SIMD/MIR, '
           'et ajoute des caches persistants d’AST standard et de génération de code par fonction'),
    'de': ('erweitert das Lowering typisierter schreibgeschützter <code>const</code>-Lookup-Tabellen '
           'samt Tabellen-Hoisting in Compiler, Standardbibliothek und CLI-Werkzeugen, führt die native '
           'Regexp-DFA-Engine mit Unicode-Parität sowie SIMD-/MIR-Optimierungen ein und ergänzt persistente '
           'Standardbibliothek-AST- und Funktions-Codegen-Caches'),
    'ru': ('расширяет понижение типизированных таблиц поиска <code>const</code> только для чтения и '
           'выносит таблицы по всему компилятору, стандартной библиотеке и CLI-инструментам, добавляет '
           'нативный движок Regexp DFA с полной поддержкой Unicode и оптимизациями SIMD/MIR, а также '
           'кэши AST стандартной библиотеки и кодогенерации функций'),
    'pt-br': ('estende o rebaixamento de tabelas de consulta <code>const</code> tipadas somente leitura e '
              'eleva tabelas no compilador, biblioteca padrão e ferramentas CLI, introduz o motor nativo '
              'Regexp DFA com paridade Unicode além de otimizações SIMD/MIR e adiciona caches persistentes '
              'de AST da biblioteca padrão e geração de código por função'),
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
        marker = '<a href="' + PREV + '">Xu 0.16.6</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.16.7</a> {lead}{tail}</p>\n'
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
