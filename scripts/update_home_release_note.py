#!/usr/bin/env python3
"""Point the homepage release note at the Xu 0.16.3 release.

Each language homepage carries one release paragraph in the "How does Xu
perform?" answer. This rewrites that paragraph for the new release, with
the benchmark clause filled from the measured run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BLOG = '/blog/xu-0-16-3'
PREV = '/blog/xu-0-16-2'

LEAD = {
    'en': ('completes the OS substrate (OS attributes, <code>@section</code> custom sections, '
           '<code>@interrupt</code> handlers, <code>cfg</code> tags and inline <code>asm!</code>), '
           'finishes the standard library Phase 5 batch (RFC 8878 <code>zstd</code>, native '
           '<code>bzip2</code>, multi-hash PBKDF2, the RFC 4514/5280 <code>pkix</code> codec, Unicode '
           'regexp classes and a zero-cycle <code>image/codec</code> dispatcher), adds '
           '<code>ristretto255</code>, <code>ring</code> and ML-KEM, and lands the MIR and codegen '
           'optimization waves 2–3'),
    'zh': ('完成 OS 底座（OS 属性、<code>@section</code> 自定义段、<code>@interrupt</code> 中断处理、'
           '<code>cfg</code> 标签与内联 <code>asm!</code>），补齐标准库 Phase 5 批次（RFC 8878 '
           '<code>zstd</code>、原生 <code>bzip2</code>、多哈希 PBKDF2、RFC 4514/5280 <code>pkix</code> '
           '编解码、Unicode 正则字符类与零循环 <code>image/codec</code> 分发器），新增 '
           '<code>ristretto255</code>、<code>ring</code> 与 ML-KEM，并落地 MIR 与代码生成优化 Wave 2–3'),
    'zh-tw': ('完成 OS 底座（OS 屬性、<code>@section</code> 自定義段、<code>@interrupt</code> 中斷處理、'
              '<code>cfg</code> 標籤與內聯 <code>asm!</code>），補齊標準庫 Phase 5 批次（RFC 8878 '
              '<code>zstd</code>、原生 <code>bzip2</code>、多雜湊 PBKDF2、RFC 4514/5280 '
              '<code>pkix</code> 編解碼、Unicode 正則字元類與零迴圈 <code>image/codec</code> 分發器），新增 '
              '<code>ristretto255</code>、<code>ring</code> 與 ML-KEM，並落地 MIR 與程式碼產生最佳化 Wave 2–3'),
    'ja': ('OS 基盤（OS 属性、<code>@section</code> カスタムセクション、<code>@interrupt</code> '
           'ハンドラ、<code>cfg</code> タグ、インライン <code>asm!</code>）を完成させ、標準ライブラリ '
           'Phase 5 バッチ（RFC 8878 <code>zstd</code>、ネイティブ <code>bzip2</code>、マルチハッシュ '
           'PBKDF2、RFC 4514/5280 <code>pkix</code> .codec、Unicode 正規表現クラスとゼロサイクルの '
           '<code>image/codec</code> ディスパッチャ）を仕上げ、<code>ristretto255</code>、'
           '<code>ring</code>、ML-KEM を追加し、MIR とコード生成の最適化 Wave 2–3 を導入しました'),
    'ko': ('OS 서브스트레이트(OS 속성, <code>@section</code> 커스텀 섹션, <code>@interrupt</code> '
           '핸들러, <code>cfg</code> 태그, 인라인 <code>asm!</code>)를 완성하고, 표준 라이브러리 '
           'Phase 5 배치(RFC 8878 <code>zstd</code>, 네이티브 <code>bzip2</code>, 멀티 해시 PBKDF2, '
           'RFC 4514/5280 <code>pkix</code> 코덱, Unicode 정규식 클래스와 무순환 <code>image/codec</code> '
           '디스패처)를 마무리하며, <code>ristretto255</code>, <code>ring</code>, ML-KEM을 추가하고 '
           'MIR 및 코드 생성 최적화 Wave 2–3을 적용했습니다'),
    'es': ('completa el sustrato de SO (atributos de SO, secciones personalizadas '
           '<code>@section</code>, manejadores <code>@interrupt</code>, etiquetas <code>cfg</code> y '
           '<code>asm!</code> en línea), termina el lote Phase 5 de la biblioteca estándar (RFC 8878 '
           '<code>zstd</code>, <code>bzip2</code> nativo, PBKDF2 multidigest, códec <code>pkix</code> '
           'RFC 4514/5280, clases de expresiones regulares Unicode y un despachador '
           '<code>image/codec</code> sin ciclos), añade <code>ristretto255</code>, <code>ring</code> y '
           'ML-KEM, e implanta las olas 2–3 de optimización de MIR y generación de código'),
    'fr': ('achève le substrat OS (attributs OS, sections personnalisées <code>@section</code>, '
           'gestionnaires <code>@interrupt</code>, étiquettes <code>cfg</code> et <code>asm!</code> en '
           'ligne), termine le lot Phase 5 de la bibliothèque standard (RFC 8878 <code>zstd</code>, '
           '<code>bzip2</code> natif, PBKDF2 multi-hachage, codec <code>pkix</code> RFC 4514/5280, '
           'classes d’expressions régulières Unicode et un répartiteur <code>image/codec</code> sans '
           'cycle), ajoute <code>ristretto255</code>, <code>ring</code> et ML-KEM, et déploie les '
           'vagues 2–3 d’optimisation MIR et de génération de code'),
    'de': ('vollendet das OS-Substrat (OS-Attribute, <code>@section</code>-Custom-Sections, '
           '<code>@interrupt</code>-Handler, <code>cfg</code>-Tags und Inline-<code>asm!</code>), '
           'beendet den Phase-5-Batch der Standardbibliothek (RFC 8878 <code>zstd</code>, natives '
           '<code>bzip2</code>, Multi-Hash-PBKDF2, der <code>pkix</code>-Codec nach RFC 4514/5280, '
           'Unicode-Klassen für reguläre Ausdrücke und ein zyklusfreier <code>image/codec</code>'
           '-Dispatcher), ergänzt <code>ristretto255</code>, <code>ring</code> und ML-KEM und bringt die '
           'MIR- und Codegen-Optimierungswellen 2–3'),
    'ru': ('завершает подсистему ОС (атрибуты ОС, пользовательские секции <code>@section</code>, '
           'обработчики <code>@interrupt</code>, теги <code>cfg</code> и встроенная <code>asm!</code>), '
           'закрывает пакет Phase 5 стандартной библиотеки (RFC 8878 <code>zstd</code>, нативный '
           '<code>bzip2</code>, многокриптный PBKDF2, кодек <code>pkix</code> по RFC 4514/5280, классы '
           'Unicode в регулярных выражениях и диспетчер <code>image/codec</code> без циклов), '
           'добавляет <code>ristretto255</code>, <code>ring</code> и ML-KEM и внедряет волны 2–3 '
           'оптимизаций MIR и генерации кода'),
    'pt-br': ('conclui o substrato de SO (atributos de SO, seções personalizadas <code>@section</code>, '
              'handlers <code>@interrupt</code>, tags <code>cfg</code> e <code>asm!</code> embutido), '
              'finaliza o lote Phase 5 da biblioteca padrão (RFC 8878 <code>zstd</code>, '
              '<code>bzip2</code> nativo, PBKDF2 multihash, codec <code>pkix</code> das RFC 4514/5280, '
              'classes de expressões regulares Unicode e um despachante <code>image/codec</code> sem '
              'ciclos), adiciona <code>ristretto255</code>, <code>ring</code> e ML-KEM e entrega as '
              'ondas 2–3 de otimização de MIR e geração de código'),
}

TAIL = {
    'en': ' and passes all {benches} canonical benchmarks across six platforms ({runs}, 0 failures).',
    'zh': '，并通过六大平台全部 {benches} 项横测（{runs} 零失败）。',
    'zh-tw': '，並通過六大平台全部 {benches} 項基準橫測（{runs} 零失敗）。',
    'ja': 'と、全 6 プラットフォーム {benches} ベンチマーク（{runs}・失敗 0）を達成しました。',
    'ko': '그리고 6개 플랫폼 {benches}개 벤치마크({runs}, 실패 0건)를 통과했습니다.',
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
        marker = '<a href="' + PREV + '">Xu 0.16.2</a>'
        if marker not in text:
            print(f'{lang}: previous release paragraph not found; skipped')
            continue
        tail = TAIL[lang].format(benches=args.benches, runs=args.runs)
        paragraph = f'      <p><a href="{BLOG}">Xu 0.16.3</a> {lead}{tail}</p>\n'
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
