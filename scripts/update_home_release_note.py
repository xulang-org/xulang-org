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

BLOG = '/blog/xu-0-20-5'
PREV = '/blog/xu-0-20-4'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> with 45 commits covering optimizer scalability (sparse CSR <code>opt_locals</code>, allocation-free <code>opt_fold_with</code>, <code>O(1)</code> dom-tree fast path, <code>O(N)</code> post-mid early exits), binary size (Mach-O <code>__DATA_CONST</code> omission, <code>netpoll</code> specialization, ARM64 compaction), runtime (25-class small allocator, <code>str_push</code> register promotion), memory (macOS big-buffer <code>munmap</code>), and <code>--fast</code> correctness fixes'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 中合入 45 个提交：优化器扩展性（<code>opt_locals</code> 稀疏 CSR、<code>opt_fold_with</code> 去重分配、<code>O(1)</code> 支配树快路径与 post-mid <code>O(N)</code> 早退）、文件体积（省略 Mach-O <code>__DATA_CONST</code>、<code>netpoll</code> 特化、ARM64 块级窥孔压缩）、运行效率（25 级细粒度小分配器与 <code>str_push</code> 寄存器提升）、内存占用（macOS 大缓冲区 <code>munmap</code>）与 <code>--fast</code> 正确性修复'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 合入 45 個提交：最佳化器擴展性（稀疏 CSR、<code>opt_fold_with</code> 去重配置、<code>O(1)</code> 支配樹快路徑）、檔案體積（省略 Mach-O <code>__DATA_CONST</code>、<code>netpoll</code> 特化、ARM64 壓縮）、執行效率（25 級小配置器與 <code>str_push</code> 提升）、記憶體（macOS <code>munmap</code>）與 <code>--fast</code> 修正'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> にて 45 コミット（疎 CSR <code>opt_locals</code>・<code>opt_fold_with</code> 再割当除去・<code>O(1)</code> 支配木経路・Mach-O <code>__DATA_CONST</code> 省略・<code>netpoll</code> 特化・ARM64 圧縮・25 段階小アロケータ・macOS <code>munmap</code>・<code>--fast</code> 修正）を提供し'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a>에서 45개 커밋(희소 CSR <code>opt_locals</code>·무할당 <code>opt_fold_with</code>·<code>O(1)</code> 지배 트리 경로·Mach-O <code>__DATA_CONST</code> 생략·<code>netpoll</code> 특수화·ARM64 압축·25등급 소형 할당기·macOS <code>munmap</code>·<code>--fast</code> 수정)을 적용하며'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 45 commits de escalabilidad del optimizador (CSR disperso, <code>opt_fold_with</code>), tamaño (Mach-O <code>__DATA_CONST</code>, <code>netpoll</code>, ARM64), rendimiento (asignador de 25 clases, <code>str_push</code>), memoria (<code>munmap</code> macOS) y correcciones <code>--fast</code>'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 45 commits : passage à l’échelle de l’optimiseur (CSR épars, <code>opt_fold_with</code>), taille (<code>__DATA_CONST</code> Mach-O, <code>netpoll</code>, ARM64), exécution (allocateur 25 classes, <code>str_push</code>), mémoire (<code>munmap</code> macOS) et correctifs <code>--fast</code>'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 45 Commits für Optimierer-Skalierbarkeit (dünne CSR-Matrix, <code>opt_fold_with</code>), Größe (Mach-O <code>__DATA_CONST</code>, <code>netpoll</code>, ARM64), Laufzeit (25-Klassen-Allokator, <code>str_push</code>), Speicher (macOS-<code>munmap</code>) und <code>--fast</code>-Fixes'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 45 коммитов: масштабируемость оптимизатора (разреженная CSR, <code>opt_fold_with</code>), размер (Mach-O <code>__DATA_CONST</code>, <code>netpoll</code>, ARM64), производительность (аллокатор 25 классов, <code>str_push</code>), память (<code>munmap</code> macOS) и исправления <code>--fast</code>'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.5">0.20.5</a> 45 commits de escalabilidade do otimizador (CSR esparsa, <code>opt_fold_with</code>), tamanho (Mach-O <code>__DATA_CONST</code>, <code>netpoll</code>, ARM64), execução (alocador 25 classes, <code>str_push</code>), memória (<code>munmap</code> macOS) e correções <code>--fast</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.4</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.5</a> {lead}{tail}</p>\n'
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
