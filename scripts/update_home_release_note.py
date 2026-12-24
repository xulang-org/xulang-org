#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.20 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-20-20'
PREV = '/blog/xu-0-20-7'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a>, pruning 29 zero-hit or single-benchmark overfit passes (<code>src/xu/opt/</code> <code>-18.5k</code> lines) and replacing them with iterative Tarjan SCC, lazy <code>DomTree</code>, canonical loop preheaders, unified affine SCEV+VRA with ownership masks, O(B+I) CSR linearization, zero-alloc pre-scans, general ownership-based overwrite drop hoisting, and x86_64 RIP-relative FP constant pooling (Dogfood 13-target compile wall <code>-39.98%</code>, compiler binaries <code>-6.14%</code> to <code>-6.74%</code>, 152 non-pruned benches <code>0.9983×</code> CPU gm)'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> 中裁减 29 个零命中或单横测特化 Pass（<code>src/xu/opt/</code> 精简 <code>18.5k</code> 行），收敛为迭代式 Tarjan SCC、懒加载 <code>DomTree</code>、循环前导块规范化、融合所有权掩码的统一仿射 SCEV+VRA、O(B+I) CSR 线性化、零分配预扫描、零硬编码通用覆写提前释放与 x86_64 RIP 相对浮点常量池（13 项 Dogfood 总墙钟 <code>-39.98%</code>，四平台编译器体积 <code>-6.14% ~ -6.74%</code>，152 项非裁减基准 CPU gm <code>0.9983×</code>）'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> 裁減 29 個零命中或單橫測特化 Pass（<code>src/xu/opt/</code> 精簡 <code>18.5k</code> 行），收斂為 Tarjan SCC、懶載入 <code>DomTree</code>、統一仿射 SCEV+VRA、O(B+I) 線性化、通用覆寫提前釋放與 x86_64 浮點常量池（Dogfood 編譯 <code>-39.98%</code>，編譯器體積 <code>-6.14% ~ -6.74%</code>，非裁減基準 CPU gm <code>0.9983×</code>）'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> にて 29 個のゼロヒット/単一ベンチ特化 Pass（<code>src/xu/opt/</code> 約 <code>18.5k</code> 行）を削除し、Tarjan SCC・遅延 <code>DomTree</code>・正規化ループ・統合 SCEV+VRA・O(B+I) 線形化・汎用上書きドロップ巻上げ・x86_64 RIP 相対 FP 定数プールへ収束（Dogfood コンパイル <code>-39.98%</code>、コンパイラ <code>-6.14%〜-6.74%</code>、非削減ベンチ CPU gm <code>0.9983×</code>）'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a>에서 29개의 제로 히트/단일 벤치 특화 Pass(<code>src/xu/opt/</code> 약 <code>18.5k</code>줄)를 정리하고 Tarjan SCC·지연 <code>DomTree</code>·통합 SCEV+VRA·O(B+I) 선형화·범용 덮어쓰기 드롭 호이스팅·x86_64 RIP 상대 FP 상수 풀로 수렴했습니다(Dogfood 컴파일 <code>-39.98%</code>, 컴파일러 크기 <code>-6.14%~-6.74%</code>, 비제거 벤치 CPU gm <code>0.9983×</code>)'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> la poda de 29 pases sobreajustados o sin aciertos (<code>src/xu/opt/</code> <code>-18.5k</code> líneas), sustituyéndolos por Tarjan SCC, <code>DomTree</code> perezoso, SCEV+VRA unificado, linealización O(B+I), liberación anticipada genérica y pool FP RIP-relativo en x86_64 (compilación Dogfood <code>-39.98%</code>, binarios del compilador <code>-6.14%</code> a <code>-6.74%</code>, CPU gm <code>0.9983×</code>)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> la suppression de 29 passes surajustées (<code>src/xu/opt/</code> <code>-18.5k</code> lignes) au profit de Tarjan SCC, <code>DomTree</code> paresseux, SCEV+VRA unifié, linéarisation O(B+I), libération anticipée générique et pool FP RIP-relatif x86_64 (compilation Dogfood <code>-39.98%</code>, compilateur <code>-6.14%</code> à <code>-6.74%</code>, CPU gm <code>0.9983×</code>)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> die Bereinigung von 29 überangepassten Passes (<code>src/xu/opt/</code> <code>-18.5k</code> Zeilen) zugunsten von Tarjan-SCC, verzögertem <code>DomTree</code>, einheitlichem SCEV+VRA, O(B+I)-Linearisierung, allgemeinem Overwrite-Drop-Hoisting und x86_64-FP-Konstantenpool (Dogfood-Kompilierzeit <code>-39.98%</code>, Compiler-Binärdateien <code>-6.14%</code> bis <code>-6.74%</code>, CPU-gm <code>0.9983×</code>)'),
    'ru': ('удаляет в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> 29 переобученных проходов (<code>src/xu/opt/</code> <code>-18.5k</code> строк), заменяя их на Tarjan SCC, ленивое <code>DomTree</code>, единый SCEV+VRA, линеаризацию O(B+I), общее раннее освобождение и пул FP-констант x86_64 (сборка Dogfood <code>-39.98%</code>, компилятор <code>-6.14%</code>–<code>-6.74%</code>, CPU gm <code>0.9983×</code>)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.20">0.20.20</a> a remoção de 29 passes sobreajustados (<code>src/xu/opt/</code> <code>-18.5k</code> linhas), substituídos por Tarjan SCC, <code>DomTree</code> preguiçoso, SCEV+VRA unificado, linearização O(B+I), liberação antecipada genérica e pool FP RIP-relativo em x86_64 (compilação Dogfood <code>-39.98%</code>, compilador <code>-6.14%</code> a <code>-6.74%</code>, CPU gm <code>0.9983×</code>)'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.7</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.20</a> {lead}{tail}</p>\n'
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
