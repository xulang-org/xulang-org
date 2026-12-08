#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.18.1 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-18-1'
PREV = '/blog/xu-0-17-1'

LEAD = {
    'en': ('introduces <code>${name}</code> string interpolation with literal <code>$</code>, path-sensitive disjoint struct field borrows, '
           '<code>Opt#&amp;T</code> ref enums, <code>--fast</code> dev builds, slice drop reuse, <code>split_mut</code> (<code>[$]T</code>), '
           '<code>xu.scope</code>, <code>sync.Shared#T</code>, comptime reflection, <code>@acquire</code>/<code>@release</code> FFI contracts, '
           'Z3 MIR verification, 0.17.2 SIMD/audio highlights, and <code>block_dom</code>/<code>licm_dom</code> soundness fixes'),
    'zh': ('将字符串插值升级为 <code>${name}</code>（裸 <code>$</code> 保留字面量），新增路径敏感不相交字段借用、<code>Opt#&amp;T</code> 引用枚举、'
           '<code>--fast</code> 快编译档、切片原地复用、<code>split_mut</code>（<code>[$]T</code>）、<code>xu.scope</code>、<code>sync.Shared#T</code>、'
           '编译期字段反射、<code>@acquire</code>/<code>@release</code> FFI 契约、Z3 MIR 验证、0.17.2 SIMD/音频特性及 <code>block_dom</code>/<code>licm_dom</code> 健全性修复'),
    'zh-tw': ('將字串插值升級為 <code>${name}</code>（裸 <code>$</code> 保留字面量），新增路徑敏感不相交欄位借用、<code>Opt#&amp;T</code> 引用列舉、'
              '<code>--fast</code> 快編譯檔、切片原地複用、<code>split_mut</code>（<code>[$]T</code>）、<code>xu.scope</code>、<code>sync.Shared#T</code>、'
              '編譯期欄位反射、<code>@acquire</code>/<code>@release</code> FFI 契約、Z3 MIR 驗證、0.17.2 SIMD/音訊特性及 <code>block_dom</code>/<code>licm_dom</code> 修復'),
    'ja': ('<code>${name}</code> 文字列補間（裸 <code>$</code> リテラル維持）、パス感応フィールド借用、<code>Opt#&amp;T</code>、<code>--fast</code> 高速ビルド、'
           'スライス再利用、<code>split_mut</code>（<code>[$]T</code>）、<code>xu.scope</code>、<code>sync.Shared#T</code>、コンパイル時リフレクション・<code>@acquire</code>/<code>@release</code> FFI 契約、'
           'Z3 MIR 検証・0.17.2 SIMD/オーディオ拡張・<code>block_dom</code>/<code>licm_dom</code> 修正を導入して'),
    'ko': ('<code>${name}</code> 문자열 보간(단독 <code>$</code> 리터럴 유지), 경로 민감 필드 대여·<code>Opt#&amp;T</code>, <code>--fast</code> 빠른 빌드, '
           '슬라이스 재사용·<code>split_mut</code>(<code>[$]T</code>)·<code>xu.scope</code>·<code>sync.Shared#T</code>·컴파일 타임 리플렉션·<code>@acquire</code>/<code>@release</code> FFI 계약·Z3 MIR 검증 및 <code>block_dom</code>/<code>licm_dom</code> 수정을 추가해'),
    'es': ('introduce interpolación <code>${name}</code> con <code>$</code> literal, préstamos disjuntos por ruta y <code>Opt#&amp;T</code>, '
           'perfil <code>--fast</code>, reutilización de slices, <code>split_mut</code> (<code>[$]T</code>), <code>xu.scope</code>, <code>sync.Shared#T</code>, reflexión comptime, '
           'contratos FFI <code>@acquire</code>/<code>@release</code>, verificación Z3 MIR, mejoras 0.17.2 y correcciones en <code>block_dom</code>/<code>licm_dom</code>'),
    'fr': ('introduit l’interpolation <code>${name}</code> (<code>$</code> littéral), les emprunts disjoints par chemin et <code>Opt#&amp;T</code>, '
           'le profil <code>--fast</code>, le réemploi de slices, <code>split_mut</code> (<code>[$]T</code>), <code>xu.scope</code>, <code>sync.Shared#T</code>, la réflexion comptime, '
           'les contrats FFI <code>@acquire</code>/<code>@release</code>, la vérification Z3 MIR, les apports 0.17.2 et les correctifs <code>block_dom</code>/<code>licm_dom</code>'),
    'de': ('führt <code>${name}</code>-Interpolation mit literalem <code>$</code>, pfadsensitive Feldborgungen, <code>Opt#&amp;T</code>, '
           '<code>--fast</code>-Builds, Slice-Reuso, <code>split_mut</code> (<code>[$]T</code>), <code>xu.scope</code>, <code>sync.Shared#T</code>, Comptime-Reflexion, '
           '<code>@acquire</code>/<code>@release</code>-FFI-Verträge, Z3-MIR-Verifikation, 0.17.2-SIMD/Audio und <code>block_dom</code>/<code>licm_dom</code>-Korrekturen ein'),
    'ru': ('переводит интерполяцию на <code>${name}</code> с литеральным <code>$</code>, добавляет раздельные заимствования полей и <code>Opt#&amp;T</code>, '
           'профиль <code>--fast</code>, переиспользование срезов, <code>split_mut</code> (<code>[$]T</code>), <code>xu.scope</code>, <code>sync.Shared#T</code>, comptime-рефлексию, '
           'контракты FFI <code>@acquire</code>/<code>@release</code>, Z3 MIR-верификацию, улучшения 0.17.2 и исправления <code>block_dom</code>/<code>licm_dom</code>'),
    'pt-br': ('introduz interpolação <code>${name}</code> com <code>$</code> literal, empréstimos disjuntos por caminho e <code>Opt#&amp;T</code>, '
              'perfil <code>--fast</code>, reuso de slices, <code>split_mut</code> (<code>[$]T</code>), <code>xu.scope</code>, <code>sync.Shared#T</code>, reflexão comptime, '
              'contratos FFI <code>@acquire</code>/<code>@release</code>, verificador Z3 MIR, recursos 0.17.2 e correções em <code>block_dom</code>/<code>licm_dom</code>'),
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
        marker = '<a href="' + PREV + '">Xu 0.17.1</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.18.1</a> {lead}{tail}</p>\n'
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
