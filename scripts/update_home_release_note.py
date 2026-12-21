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

BLOG = '/blog/xu-0-20-4'
PREV = '/blog/xu-0-20-0'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> with four-dimension optimizations across compile speed (warm self-build <code>5.70s → 4.34s</code>), binary size (deduplicated Unicode/<code>regexp</code> tables, <code>@pcc</code> DFE &amp; signal hook specialization), runtime (x64 SSSE3 probe cache, small stdlib inlining), and memory (macOS <code>munmap</code> release &amp; Windows PE 64 KiB stack commit)'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> 中合入编译速度（热自举 <code>5.70s → 4.34s</code>）、文件体积（Unicode/<code>regexp</code> 表压缩、<code>@pcc</code> DFE 与信号钩子特化）、运行效率（x64 SSSE3 探测缓存、小型标准库内联恢复）与内存占用（macOS 大缓冲区释放与 Windows PE 64 KiB 栈提交）四维优化'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> 合入編譯速度（熱自舉 <code>5.70s → 4.34s</code>）、檔案體積（Unicode/<code>regexp</code> 表壓縮與訊號鉤子特化）、執行效率（x64 SSSE3 探測快取與內聯恢復）與記憶體佔用（macOS 大緩衝區釋放與 Windows PE 64 KiB 堆疊提交）四維優化'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> にてコンパイル速度（ウォーム自己ビルド <code>5.70s → 4.34s</code>）、サイズ（Unicode/<code>regexp</code> 表圧縮・<code>@pcc</code>/シグナル特化）、実行効率（x64 SSSE3 キャッシュ・インライン復旧）、メモリ（macOS <code>munmap</code>・Windows PE 64 KiB スタックコミット）の 4 次元最適化を提供し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a>에서 컴파일 속도(웜 셀프빌드 <code>5.70s → 4.34s</code>), 바이너리 크기(Unicode/<code>regexp</code> 압축·<code>@pcc</code>/시그널 특수화), 실행 효율(x64 SSSE3 캐시·인라인 복원), 메모리(macOS <code>munmap</code>·Windows PE 64 KiB 스택 커밋) 4차원 최적화를 적용하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> optimizaciones en compilación (<code>5.70s → 4.34s</code> en caliente), tamaño binario (tablas Unicode/<code>regexp</code> compactas y hooks de señal), rendimiento (caché SSSE3 x64) y memoria (<code>munmap</code> macOS y pila PE 64 KiB en Windows)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> des optimisations en compilation (<code>5.70s → 4.34s</code> à chaud), taille binaire (tables Unicode/<code>regexp</code> compactes, hooks signal), exécution (cache SSSE3 x64) et mémoire (<code>munmap</code> macOS, pile PE 64 KiB Windows)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> Optimierungen bei Kompilierzeit (<code>5.70s → 4.34s</code> warm), Größe (kompakte Unicode/<code>regexp</code>-Tabellen, Signal-Hooks), Laufzeit (x64-SSSE3-Cache) und Speicher (macOS-<code>munmap</code>, 64 KiB Windows-PE-Stack-Commit)'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> оптимизации скорости компиляции (<code>5.70s → 4.34s</code>), размера (компактные таблицы Unicode/<code>regexp</code>, хуки сигналов), производительности (кэш SSSE3 x64) и памяти (<code>munmap</code> macOS, стек PE 64 KiB Windows)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.4">0.20.4</a> otimizações de compilação (<code>5.70s → 4.34s</code> quente), tamanho binário (tabelas Unicode/<code>regexp</code> compactas e hooks de sinal), execução (cache SSSE3 x64) e memória (<code>munmap</code> macOS e pilha PE 64 KiB no Windows)'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.0</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.4</a> {lead}{tail}</p>\n'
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
