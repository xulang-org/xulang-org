#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.16.6 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-16-6'
PREV = '/blog/xu-0-16-3'

LEAD = {
    'en': ('delivers Standard Library Phases 6–7 (<code>crypto/mldsa</code>, <code>crypto/hpke</code>, '
           '<code>compress/brotli</code>, <code>encoding/cbor</code>, <code>encoding/yaml</code>, '
           '<code>embedded/hal</code>, ESP32-C3 HAL, <code>os/fsnotify</code>, <code>io/fs</code>, '
           '<code>testing</code>, and <code>runtime/pprof</code>), lands MIR and regalloc optimization '
           'waves 4–5 alongside global DFE and <code>--strip</code> / <code>XUSYMTB2</code> binary '
           'pruning, upgrades XACP to <code>XUN v0.2.0-dev</code>, hardens constant-time crypto and '
           'typed read-only constants'),
    'zh': ('交付标准库 Phase 6–7（<code>crypto/mldsa</code>、<code>crypto/hpke</code>、'
           '<code>compress/brotli</code>、<code>encoding/cbor</code>、<code>encoding/yaml</code>、'
           '<code>embedded/hal</code>、ESP32-C3 HAL、<code>os/fsnotify</code>、<code>io/fs</code>、'
           '<code>testing</code> 与 <code>runtime/pprof</code>），落地 MIR/寄存器分配优化 Wave 4–5 与全局 DFE / '
           '<code>--strip</code> / <code>XUSYMTB2</code> 体积裁剪，升级 XACP 至 <code>XUN v0.2.0-dev</code>，'
           '并加固常量时间密码与类型化只读常量'),
    'zh-tw': ('交付標準庫 Phase 6–7（<code>crypto/mldsa</code>、<code>crypto/hpke</code>、'
              '<code>compress/brotli</code>、<code>encoding/cbor</code>、<code>encoding/yaml</code>、'
              '<code>embedded/hal</code>、ESP32-C3 HAL、<code>os/fsnotify</code>、<code>io/fs</code>、'
              '<code>testing</code> 與 <code>runtime/pprof</code>），落地 MIR/暫存器分配最佳化 Wave 4–5 與全局 DFE / '
              '<code>--strip</code> / <code>XUSYMTB2</code> 體積裁剪，升級 XACP 至 <code>XUN v0.2.0-dev</code>，'
              '並加固常數時間密碼與型別化唯讀常數'),
    'ja': ('標準ライブラリ Phase 6–7（<code>crypto/mldsa</code>、<code>crypto/hpke</code>、'
           '<code>compress/brotli</code>、<code>encoding/cbor</code>、<code>encoding/yaml</code>、'
           '<code>embedded/hal</code>、ESP32-C3 HAL、<code>os/fsnotify</code>、<code>io/fs</code>、'
           '<code>testing</code>、<code>runtime/pprof</code>）の提供、MIR とレジスタ割り当て最適化 '
           'Wave 4–5 およびグローバル DFE / <code>--strip</code> / <code>XUSYMTB2</code> によるサイズ削減、'
           'XACP の <code>XUN v0.2.0-dev</code> 対応、定数時間暗号と型付き読み取り専用定数の強化を実現し'),
    'ko': ('표준 라이브러리 Phase 6–7(<code>crypto/mldsa</code>, <code>crypto/hpke</code>, '
           '<code>compress/brotli</code>, <code>encoding/cbor</code>, <code>encoding/yaml</code>, '
           '<code>embedded/hal</code>, ESP32-C3 HAL, <code>os/fsnotify</code>, <code>io/fs</code>, '
           '<code>testing</code>, <code>runtime/pprof</code>)을 제공하고, MIR 및 레지스터 할당 최적화 '
           'Wave 4–5와 전역 DFE / <code>--strip</code> / <code>XUSYMTB2</code> 바이너리 축소, XACP의 '
           '<code>XUN v0.2.0-dev</code> 업그레이드, 상수 시간 암호화 및 타입 지정 읽기 전용 상수를 강화했으며'),
    'es': ('entrega las Fases 6–7 de la biblioteca estándar (<code>crypto/mldsa</code>, '
           '<code>crypto/hpke</code>, <code>compress/brotli</code>, <code>encoding/cbor</code>, '
           '<code>encoding/yaml</code>, <code>embedded/hal</code>, ESP32-C3 HAL, '
           '<code>os/fsnotify</code>, <code>io/fs</code>, <code>testing</code> y '
           '<code>runtime/pprof</code>), implanta las oleadas 4–5 de optimización MIR/regalloc junto con '
           'DFE global y poda de binarios con <code>--strip</code> / <code>XUSYMTB2</code>, actualiza '
           'XACP a <code>XUN v0.2.0-dev</code> y refuerza el cifrado de tiempo constante y las constantes '
           'tipadas de solo lectura'),
    'fr': ('livre les phases 6–7 de la bibliothèque standard (<code>crypto/mldsa</code>, '
           '<code>crypto/hpke</code>, <code>compress/brotli</code>, <code>encoding/cbor</code>, '
           '<code>encoding/yaml</code>, <code>embedded/hal</code>, ESP32-C3 HAL, '
           '<code>os/fsnotify</code>, <code>io/fs</code>, <code>testing</code> et '
           '<code>runtime/pprof</code>), déploie les vagues 4–5 d’optimisation MIR/regalloc avec DFE '
           'global et réduction de taille via <code>--strip</code> / <code>XUSYMTB2</code>, met à jour '
           'XACP vers <code>XUN v0.2.0-dev</code> et renforce la cryptographie à temps constant ainsi que '
           'les constantes typées en lecture seule'),
    'de': ('liefert Standardbibliothek Phase 6–7 (<code>crypto/mldsa</code>, <code>crypto/hpke</code>, '
           '<code>compress/brotli</code>, <code>encoding/cbor</code>, <code>encoding/yaml</code>, '
           '<code>embedded/hal</code>, ESP32-C3 HAL, <code>os/fsnotify</code>, <code>io/fs</code>, '
           '<code>testing</code> und <code>runtime/pprof</code>), bringt MIR- und Regalloc-Optimierungen '
           'der Wellen 4–5 samt globalem DFE und <code>--strip</code> / <code>XUSYMTB2</code>-Größenreduktion, '
           'aktualisiert XACP auf <code>XUN v0.2.0-dev</code> und härtet Constant-Time-Kryptografie sowie '
           'typisierte schreibgeschützte Konstanten'),
    'ru': ('выпускает фазы 6–7 стандартной библиотеки (<code>crypto/mldsa</code>, <code>crypto/hpke</code>, '
           '<code>compress/brotli</code>, <code>encoding/cbor</code>, <code>encoding/yaml</code>, '
           '<code>embedded/hal</code>, ESP32-C3 HAL, <code>os/fsnotify</code>, <code>io/fs</code>, '
           '<code>testing</code> и <code>runtime/pprof</code>), внедряет волны 4–5 оптимизаций MIR и '
           'распределения регистров наряду с глобальным DFE и уменьшением размера через <code>--strip</code> '
           '/ <code>XUSYMTB2</code>, обновляет XACP до <code>XUN v0.2.0-dev</code> и усиливает '
           'константно-временную криптографию и типизированные константы только для чтения'),
    'pt-br': ('entrega as Fases 6–7 da biblioteca padrão (<code>crypto/mldsa</code>, <code>crypto/hpke</code>, '
              '<code>compress/brotli</code>, <code>encoding/cbor</code>, <code>encoding/yaml</code>, '
              '<code>embedded/hal</code>, ESP32-C3 HAL, <code>os/fsnotify</code>, <code>io/fs</code>, '
              '<code>testing</code> e <code>runtime/pprof</code>), entrega as ondas 4–5 de otimização '
              'MIR/regalloc com DFE global e redução de binários via <code>--strip</code> / '
              '<code>XUSYMTB2</code>, atualiza o XACP para <code>XUN v0.2.0-dev</code> e reforça a '
              'criptografia em tempo constante e constantes tipadas somente leitura'),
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
        marker = '<a href="' + PREV + '">Xu 0.16.3</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.16.6</a> {lead}{tail}</p>\n'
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
