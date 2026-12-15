#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.18.7 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-18-7'
PREV = '/blog/xu-0-18-5'

LEAD = {
    'en': ('consolidates <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> and <code>0.18.7</code>—introducing <code>.xuast</code> v3 + <code>.xub</code> lazy stdlib function-body loading, prebuilt read-only AST/fn caches, compile-tag platform isolation with dead target-branch folding, and pure-Xu native <code>gpu</code>/<code>window</code>/<code>audio</code> backends replacing SDL3 alongside NLL borrow precision and ARM64 32-bit <code>ldp</code>/<code>stp</code> codegen upgrades'),
    'zh': ('汇聚 <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> 与 <code>0.18.7</code> 全部升级——落地 <code>.xuast</code> v3 + <code>.xub</code> 标准库惰性函数体加载、只读预建 AST/fn 缓存、编译期平台标签隔离与死分支折叠、全面取代 SDL3 的纯 Xu 原生 <code>gpu</code>/<code>window</code>/<code>audio</code> 后端，以及 NLL 借用精度与 ARM64 32 位 <code>ldp</code>/<code>stp</code> 代码生成升级'),
    'zh-tw': ('匯聚 <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> 與 <code>0.18.7</code> 全部升級——落地 <code>.xuast</code> v3 + <code>.xub</code> 標準函式庫惰性載入、唯讀預建 AST/fn 快取、平台標籤隔離與死分支折疊、全面取代 SDL3 的純 Xu 原生 <code>gpu</code>/<code>window</code>/<code>audio</code> 後端，以及 NLL 借用精度與 ARM64 32 位元 <code>ldp</code>/<code>stp</code> 程式碼產生升級'),
    'ja': ('<a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a>・<code>0.18.7</code> の更新を統合し、<code>.xuast</code> v3 + <code>.xub</code> 遅延 stdlib ロード・読取専用プリビルドキャッシュ・プラットフォームタグ分離と分岐畳み込み・SDL3 を置き換える純 Xu ネイティブ <code>gpu</code>/<code>window</code>/<code>audio</code> バックエンド・NLL 借用精度と ARM64 <code>ldp</code>/<code>stp</code> 最適化を搭載し'),
    'ko': ('<a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a>·<code>0.18.7</code> 업그레이드를 통합해 <code>.xuast</code> v3 + <code>.xub</code> 지연 stdlib 로딩·읽기 전용 사전 빌드 캐시·플랫폼 태그 격리·SDL3를 대체하는 순수 Xu 네이티브 <code>gpu</code>/<code>window</code>/<code>audio</code> 백엔드·NLL 대여 정확도 및 ARM64 <code>ldp</code>/<code>stp</code> 코드 생성을 제공하며'),
    'es': ('reúne <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> y <code>0.18.7</code>: carga perezosa <code>.xuast</code> v3 + <code>.xub</code> de la stdlib, cachés preconstruidas, aislamiento de plataformas, backends nativos <code>gpu</code>/<code>window</code>/<code>audio</code> en Xu puro sin SDL3, precisión NLL y mejoras ARM64 <code>ldp</code>/<code>stp</code>'),
    'fr': ('réunit <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> et <code>0.18.7</code> : chargement paresseux <code>.xuast</code> v3 + <code>.xub</code>, caches préconstruits, isolation de plateformes, backends natifs <code>gpu</code>/<code>window</code>/<code>audio</code> en pur Xu sans SDL3, précision NLL et optimisation ARM64 <code>ldp</code>/<code>stp</code>'),
    'de': ('vereint <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> und <code>0.18.7</code> — mit <code>.xuast</code> v3 + <code>.xub</code> Lazy-Stdlib-Loading, Prebuilt-Caches, Plattform-Isolation, reinen Xu-Native-Backends für <code>gpu</code>/<code>window</code>/<code>audio</code> ohne SDL3 sowie NLL-Borrow-Präzision und ARM64-<code>ldp</code>/<code>stp</code>-Fusion'),
    'ru': ('объединяет обновления <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> и <code>0.18.7</code>: ленивую загрузку stdlib <code>.xuast</code> v3 + <code>.xub</code>, готовые кэши, изоляцию платформ, нативные бэкенды <code>gpu</code>/<code>window</code>/<code>audio</code> на чистом Xu вместо SDL3, точность NLL и оптимизацию ARM64 <code>ldp</code>/<code>stp</code>'),
    'pt-br': ('consolida <a href="https://github.com/xulang-org/xu/releases/tag/v0.18.6">0.18.6</a> e <code>0.18.7</code> — carregamento preguiçoso <code>.xuast</code> v3 + <code>.xub</code>, caches pré-construídos, isolamento por plataforma, backends nativos <code>gpu</code>/<code>window</code>/<code>audio</code> em Xu puro sem SDL3, precisão NLL e otimizações ARM64 <code>ldp</code>/<code>stp</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.18.5</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.18.7</a> {lead}{tail}</p>\n'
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
