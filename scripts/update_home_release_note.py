#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.20.7 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-20-7'
PREV = '/blog/xu-0-20-6'

LEAD = {
    'en': ('ships <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> with O(1) zero-clone parallel MIR &amp; codegen handoff (self-host <code>26.48s → 20.1–23.0s</code>, best <code>20.05s</code>), x86_64 dead-spill elision &amp; <code>cmpq</code> folding, versioned push-loop BCE (<code>cdcl_sat_solver</code> <code>142 → 97</code>, <code>__text -9.78%</code> arm64 / <code>-9.11%</code> x64), coalesced HTTP/1.1 responses, Wegener bottom-up heap sift-down, ARM64 <code>tst</code> hoist, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), 4 KiB micro-stack slabs (<code>thread_ring</code> arm64 RSS <code>-56.2%</code>), drop hoisting before <code>host_read_file</code>, eager checker/PM release (<code>-106.2 MiB</code>), and UI token sync'),
    'zh': ('在 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> 中合入第 1–10 波优化：O(1) 零深拷贝并行 MIR 与代码生成交接（冷自举 <code>26.48s → 20.1–23.0s</code>，最佳 <code>20.05s</code>）、x86_64 死溢出消除与 <code>cmpq</code> 折叠、push 循环 BCE（<code>cdcl_sat_solver</code> <code>142 → 97</code>，<code>__text</code> arm64 <code>-9.78%</code> / x64 <code>-9.11%</code>）、HTTP/1.1 单包响应合并、Wegener 堆下滤、ARM64 <code>tst</code> 提升、<code>opt_fold_dom_mod</code>（<code>aes256_encrypt</code> x64 <code>-28.2%</code>）、4 KiB 微栈 slab（<code>thread_ring</code> RSS <code>-56.2%</code>）、<code>host_read_file</code> 前置释放与检查器/PM 提前回收（<code>-106.2 MiB</code>）及 UI 令牌同步'),
    'zh-tw': ('於 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> 合入第 1–10 波最佳化：零深拷貝並行 MIR（冷自舉 <code>26.48s → 20.1–23.0s</code>）、x86_64 死溢出消除與 <code>cmpq</code> 摺疊、push 迴圈 BCE（<code>cdcl_sat_solver</code> <code>142 → 97</code>）、HTTP/1.1 單包合併、Wegener 堆下濾、ARM64 <code>tst</code> 提升、<code>opt_fold_dom_mod</code>（<code>aes256_encrypt</code> x64 <code>-28.2%</code>）、4 KiB 微棧 slab（<code>thread_ring</code> RSS <code>-56.2%</code>）與提前回收（<code>-106.2 MiB</code>）'),
    'ja': ('は <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> にて第 1〜10 波の最適化を提供：ゼロクローン並列 MIR（自己ビルド <code>26.48s → 20.1–23.0s</code>）・x86_64 デッドスピル除去と <code>cmpq</code> 畳み込み・push ループ BCE（<code>cdcl_sat_solver</code> <code>142 → 97</code>）・HTTP/1.1 パケット結合・Wegener ボトムアップ sift-down・ARM64 <code>tst</code> 巻上げ・<code>opt_fold_dom_mod</code>（<code>aes256_encrypt</code> x64 <code>-28.2%</code>）・4 KiB マイクロスタック（<code>thread_ring</code> RSS <code>-56.2%</code>）・早期解放（<code>-106.2 MiB</code>）'),
    'ko': ('은 <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a>에서 1–10차 최적화를 적용합니다: 제로 클론 병렬 MIR(셀프빌드 <code>26.48s → 20.1–23.0s</code>)·x86_64 데드 스필 제거·<code>cmpq</code> 폴딩·push 루프 BCE(<code>cdcl_sat_solver</code> <code>142 → 97</code>)·HTTP/1.1 패킷 병합·Wegener 힙 sift-down·ARM64 <code>tst</code> 호이스팅·<code>opt_fold_dom_mod</code>(<code>aes256_encrypt</code> x64 <code>-28.2%</code>)·4 KiB 마이크로 스택(<code>thread_ring</code> RSS <code>-56.2%</code>)·조기 해제(<code>-106.2 MiB</code>)'),
    'es': ('incorpora en <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> las olas 1–10: MIR paralelo sin copias (self-host <code>26.48s → 20.1–23.0s</code>), eliminación de spills muertos x86_64 y <code>cmpq</code>, BCE en bucles push (<code>cdcl_sat_solver</code> <code>142 → 97</code>), HTTP/1.1 en un paquete, heap de Wegener, <code>tst</code> ARM64, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), micropilas de 4 KiB (<code>thread_ring</code> RSS <code>-56.2%</code>) y liberación anticipada (<code>-106.2 MiB</code>)'),
    'fr': ('apporte dans <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> les vagues 1–10 : MIR parallèle sans copie (self-host <code>26.48s → 20.1–23.0s</code>), suppression des spills morts x86_64 et <code>cmpq</code>, BCE push-loop (<code>cdcl_sat_solver</code> <code>142 → 97</code>), paquet HTTP/1.1 fusionné, tas de Wegener, <code>tst</code> ARM64, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), micropiles 4 KiB (<code>thread_ring</code> RSS <code>-56.2%</code>) et libération anticipée (<code>-106.2 MiB</code>)'),
    'de': ('bringt in <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> die Wellen 1–10: klonfreies paralleles MIR (Self-Host <code>26.48s → 20.1–23.0s</code>), x86_64-Dead-Spill-Eliminierung &amp; <code>cmpq</code>, Push-Loop-BCE (<code>cdcl_sat_solver</code> <code>142 → 97</code>), gebündelte HTTP/1.1-Pakete, Wegener-Heap, ARM64-<code>tst</code>-Hoist, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), 4-KiB-Mikrostacks (<code>thread_ring</code> RSS <code>-56.2%</code>) und frühe Freigabe (<code>-106.2 MiB</code>)'),
    'ru': ('предлагает в <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> волны 1–10: параллельный MIR без копий (self-host <code>26.48s → 20.1–23.0s</code>), удаление мёртвых spill x86_64 и <code>cmpq</code>, BCE циклов push (<code>cdcl_sat_solver</code> <code>142 → 97</code>), объединённый пакет HTTP/1.1, куча Вегенера, <code>tst</code> ARM64, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), микростеки 4 KiB (<code>thread_ring</code> RSS <code>-56.2%</code>) и раннее освобождение (<code>-106.2 MiB</code>)'),
    'pt-br': ('traz no <a href="https://github.com/xulang-org/xu/releases/tag/v0.20.7">0.20.7</a> as ondas 1–10: MIR paralelo sem cópias (self-host <code>26.48s → 20.1–23.0s</code>), eliminação de spills mortos x86_64 e <code>cmpq</code>, BCE em loops push (<code>cdcl_sat_solver</code> <code>142 → 97</code>), pacote HTTP/1.1 unificado, heap de Wegener, <code>tst</code> ARM64, <code>opt_fold_dom_mod</code> (<code>aes256_encrypt</code> x64 <code>-28.2%</code>), micropilhas de 4 KiB (<code>thread_ring</code> RSS <code>-56.2%</code>) e liberação antecipada (<code>-106.2 MiB</code>)'),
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
        marker = '<a href="' + PREV + '">Xu 0.20.6</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.20.7</a> {lead}{tail}</p>\n'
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
