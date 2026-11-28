#!/usr/bin/env python3
"""Publish focused, editable Xu experiences using the browser's shared widgets."""
import argparse
import json
from pathlib import Path
from widget_portable_examples import CASES, source as portable_source
from widget_extended_examples import EXTENDED_CASES
from widget_browser_text import measured_text

ROOT = Path(__file__).resolve().parents[1]

WIDGET_ZH_NAMES = {
    'styled-label': '样式文本',
    'button': '按钮',
    'icon-button': '图标按钮',
    'input': '单行输入',
    'text-area': '多行文本',
    'field': '字段输入',
    'field-area': '多行字段',
    'tree-view': '树形视图',
    'task-button': '任务按钮',
    'checkbox': '复选框',
    'switch': '开关',
    'radio': '单选框',
    'radio-group': '单选组',
    'slider': '滑块',
    'stepper': '步进器',
    'select': '下拉选择',
    'combo-box': '组合框',
    'multi-select': '多项选择',
    'date-picker': '日期选择',
    'time-picker': '时间选择',
    'color-picker': '取色器',
    'tabs': '标签页',
    'segmented': '分段控制',
    'list-box': '列表框',
    'table': '数据表格',
    'pagination': '分页器',
    'breadcrumbs': '面包屑导航',
    'progress': '进度条',
    'spinner': '加载指示器',
    'divider': '分割线',
    'badge': '徽标',
    'card': '卡片',
    'scroll': '滚动容器',
    'popover': '气泡框',
    'tooltip': '文字提示',
    'toast-host': '消息通知',
    'modal': '对话框',
    'web-view': '网页视图',
    'button-group': '按钮组',
    'chart': '图表',
    'range-slider': '双向范围滑块',
    'split-view': '分栏视图',
    'menu': '下拉菜单',
    'context-menu': '右键菜单',
    'split-button': '拆分按钮',
    'password-input': '密码输入',
}

CONTROLS = {
    'button': ('button(&identity,1,&bounds)', 'Count: 0', 'button'),
    'checkbox': ('checkbox(&identity,1,&bounds,false)', 'Value: false', 'label'),
    'switch': ('switch_control(&identity,1,&bounds,false)', 'Value: false', 'label'),
    'radio': ('radio(&identity,1,&bounds,0,false)', 'Value: false', 'label'),
    'slider': ('slider(&identity,1,&bounds,0.0,100.0,40.0)', 'Value: 40', 'slider'),
    'tabs': ('tabs(&identity,1,&bounds,3,0)', 'Selected: 0', 'tabs'),
    'segmented': ('segmented(&identity,1,&bounds,3,0)', 'Selected: 0', 'tabs'),
    'list-box': ('list_box(&identity,1,&bounds,3,0)', 'Selected: 0', 'list'),
    'scroll': ('scroll(&identity,1,&bounds,widgets.AXIS_VERTICAL,400.0)', 'Offset: 0', 'scroll'),
    'progress': ('progress(&bounds,0.4)', 'Progress: 40', 'progress'),
    'badge': ('badge(&bounds)', 'Count: 0', 'badge'),
    'card': ('card(&bounds)', 'Count: 0', 'card'),
    'divider': ('divider(&bounds,widgets.AXIS_HORIZONTAL)', 'Count: 0', 'divider'),
    'styled-label': ('styled_label(&context,&"Make room for ideas.")', 'Count: 0', 'styled-label'),
}
PREFIX = '''@main
#ui
#ui/draw
#ui/layout
#ui/widgets
#playground

fn box(x f64,y f64,w f64,h f64) layout.Rect {
    << layout.Rect{x: x,y: y,width: w,height: h}
}
fn demo() int {
    identity := playground.canvas_identity()
    context := draw.default_context()
    theme := playground.light_theme()
    styles := playground.light_styles()
'''
SUFFIX = '''    frame.present() >>>
    << 0
}
fn main() int {
    << demo() >>> (err) { eprintln(err.msg())
        << 1 }
}
'''


def source(name, slug, description=''):
    constructor, initial, kind = CONTROLS[slug]
    static = kind in ('styled-label', 'card', 'divider')
    interactive = kind in ('button', 'label', 'slider', 'tabs', 'list', 'scroll')
    bounds = 'box(48.0,104.0,240.0,44.0)'
    if slug in ('checkbox', 'switch', 'radio'):
        bounds = 'box(48.0,104.0,260.0,44.0)'
    elif slug == 'slider':
        bounds = 'box(48.0,104.0,360.0,44.0)'
    elif slug in ('tabs', 'segmented'):
        bounds = 'box(48.0,104.0,480.0,44.0)'
    elif kind in ('list', 'scroll', 'card'):
        bounds = 'box(48.0,96.0,544.0,180.0)'
    elif kind == 'progress':
        bounds = 'box(48.0,116.0,400.0,22.0)'
    elif kind == 'badge':
        bounds = 'box(48.0,116.0,100.0,36.0)'
    elif kind == 'styled-label':
        bounds = 'box(48.0,104.0,544.0,44.0)'
    elif kind == 'divider':
        bounds = 'box(48.0,120.0,544.0,20.0)'

    code = PREFIX + f'    bounds := {bounds}\n    $control := widgets.{constructor}' + ('' if kind == 'styled-label' else ' >>>') + '\n'
    if not static:
        labels = {'button': 'Count +1 / 计数 +1', 'checkbox': 'Receive updates / 接收更新',
                  'switch': 'Live preview / 实时预览', 'radio': 'Stable / 稳定版',
                  'progress': 'Advance / 增加进度', 'badge': 'Add count / 增加计数'}
        code += '    $count := ' + ('4' if kind == 'progress' else '0') + '\n'
    if kind in ('button', 'label'):
        code += '    $styled := widgets.styled_label(&context,&"' + labels[slug] + '")\n'
    if kind in ('tabs', 'list', 'scroll'):
        code += '    $labels := []draw.TextLayout{}\n    for value in ["Overview","Activity","Settings"] { shaped := context.layout_text(&value,&draw.text_options(16.0)) >>>\n        labels.push(shaped) }\n'
    if not interactive and not static:
        code += '    $trigger := widgets.button(&identity,2,&box(48.0,260.0,240.0,40.0)) >>>\n'
        code += '    $trigger_label := widgets.styled_label(&context,&"' + labels[slug] + '")\n'
    focus_id = 1 if interactive else 2
    event_code = f'    $focus := widgets.focus_group(&identity,[{focus_id}]) >>>\n'
    event_code += '''    while true {
        event := playground.next_input()
        if event.kind == 0 { <- }
        if event.kind == ui.EV_POINTER_CANCEL { focus.clear() }
        navigation := focus.input(&event)
'''
    focus_control = 'control' if interactive else 'trigger'
    event_code += f'        {focus_control}.set_focus(focus.current() == {focus_id})\n        if navigation.consumed {{ -> }}\n'
    event_code += f'        action := {focus_control}.input(&event)' + (' >>>' if kind in ('list', 'scroll') else '') + '\n'
    event_code += f'        if action.request_focus {{ focus.focus({focus_id}) >>> }}\n'
    event_code += f'        {focus_control}.set_focus(focus.current() == {focus_id})\n'
    event_code += '        if action.kind == widgets.ACTION_ACTIVATE { count += 1 }\n'
    if kind == 'progress':
        event_code += '        if action.kind == widgets.ACTION_ACTIVATE { control.set_value(f64(count % 11) / 10.0) >>> }\n'
    if not static:
        code += event_code + '    }\n'
    if static:
        message = '"' + name + ' rendered."'
        initial = name + ' rendered.'
    elif kind in ('slider', 'progress'):
        message = '"' + ('Progress: ' if kind == 'progress' else 'Value: ') + '" + str(int(control.value()' + (' * 100.0' if kind == 'progress' else '') + '))'
    elif kind == 'label':
        message = '"Value: " + str(control.value())'
    elif kind in ('tabs', 'list'):
        message = '"Selected: " + str(control.selected())'
    elif kind == 'scroll':
        message = '"Offset: " + str(int(control.offset()))'
    else:
        message = '"Count: " + str(count)'
    code += '    $frame := context.new_frame(8192)\n    frame.begin() >>>\n    frame.clear(styles.background) >>>\n'
    if slug == 'slider':
        code += '    frame.cursor_rect(bounds.x,bounds.y,bounds.width,bounds.height,"ew-resize") >>>\n'
    elif slug in ('button', 'checkbox', 'switch', 'radio', 'tabs', 'segmented', 'list-box'):
        code += '    frame.cursor_rect(bounds.x,bounds.y,bounds.width,bounds.height,"pointer") >>>\n'
    elif slug in ('progress', 'badge'):
        code += '    frame.cursor_rect(48.0,260.0,240.0,40.0,"pointer") >>>\n'
    code += '    frame.fill_rect(28.0,70.0,584.0,240.0,draw.rgb(255,253,251)) >>>\n'
    code += '    frame.stroke_rect(28.0,70.0,584.0,240.0,draw.rgb(217,208,217),1.0) >>>\n'
    code += f'    draw.text(32,22,20,"#282329","XUUI  /  {name}")\n'
    code += f'    draw.text(32,48,12,"#6d626e","{description}")\n'
    if kind == 'badge':
        code += '    badge_label := context.layout_text(&str(count),&draw.text_options(16.0)) >>>\n    control.paint($&frame,&badge_label,&theme) >>>\n'
    elif kind in ('button', 'label'):
        code += '    control.paint_styled($&frame,$&styled,&styles) >>>\n'
    elif kind in ('slider', 'progress'):
        code += '    control.paint_styled($&frame,&styles) >>>\n'
    elif kind in ('tabs', 'list'):
        code += '    control.paint($&frame,&labels,&theme) >>>\n'
    elif kind == 'scroll':
        code += '''    control.begin($&frame) >>>
    for i in 0:9 { text := labels[i % 3]
        frame.text_layout(&text,12.0,12.0 + f64(i) * 42.0,theme.foreground) >>> }
    control.end($&frame) >>>
    if focus.current() == 1 { frame.stroke_rect(bounds.x,bounds.y,bounds.width,bounds.height,theme.focus,2.0) >>> }
'''
    elif kind == 'styled-label':
        code += '    control.paint_text_styled($&frame,&bounds,&styles,&styles.button,0) >>>\n'
    else:
        code += '    control.paint($&frame,&theme) >>>\n'
    if kind == 'card':
        code += '    draw.text(64,124,18,"#282329","Workspace configuration")\n    draw.text(64,158,13,"#6d626e","Header, body and footer keep distinct spacing.")\n'
    if not interactive and not static:
        code += '    trigger.paint_styled($&frame,$&trigger_label,&styles) >>>\n'
    code += '    draw.text(32,326,13,"#6d626e",' + message + ')\n    println(' + message + ')\n'
    return code + SUFFIX, initial + '\n'


def generate(root=ROOT, check=False):
    path = root / 'www/xu-play-examples.json'
    catalog = json.loads(path.read_text(encoding='utf-8'))
    for extra_id in ('ui-widgets', 'ui-gallery', 'ui-chart', 'ui-text-selection', 'ui-webgl-3d'):
        catalog['projects'][extra_id]['files']['main.xu'] = (
            root / f'playground/examples/{extra_id}.xu').read_text(encoding='utf-8')
    widgets = json.loads((root / 'templates/widgets.json').read_text(encoding='utf-8'))
    outputs = {}
    has_widgets = any(g['id'] == 'widgets' for g in catalog['groups'])
    widgets_group = {
        'id': 'widgets',
        'title': {'zh': 'XUUI 组件库 · 46 个组件示例', 'en': 'XUUI Component Catalog (46 examples)'},
        'description': {
            'zh': '46 个组件示例，遵循 xu-ui-design 的视觉规范。浏览器示例采用有限输入适配；原生 IME、WebView 等能力请在桌面 SDK 中体验。',
            'en': '46 component examples following xu-ui-design. Browser samples use bounded input adapters; native IME and WebView require the desktop SDK.'
        }
    }
    if not has_widgets:
        catalog['groups'].append(widgets_group)
    else:
        for idx, g in enumerate(catalog['groups']):
            if g['id'] == 'widgets':
                widgets_group['title'] = g['title'] | widgets_group['title']
                catalog['groups'][idx] = widgets_group
    for c in widgets['components']:
        slug = c['slug']
        desc = c['description'].get('zh', '')
        if slug in EXTENDED_CASES:
            expected, code = EXTENDED_CASES[slug]
            expected_val = expected + '\n'
        elif slug in CONTROLS:
            code, expected_val = source(c['name'], slug, desc)
        elif slug in CASES:
            code, expected_val = portable_source(c['name'], slug, desc)
        else:
            continue
        code = measured_text(code, slug)
        key = 'widget-' + slug
        zh_title = f"{WIDGET_ZH_NAMES.get(slug, c['name'])} · {c['name']}"
        # Keep the title translations authored in the multilingual catalog.
        title = catalog['projects'].get(key, {}).get('title', {}) | {'zh': zh_title, 'en': c['name']}
        catalog['projects'][key] = dict(group='widgets', component=slug, title=title,
            description=c['description'], exercise=c['exercise'], entry='main.xu', files={'main.xu': code}, expected={'kind': 'stdout', 'value': expected_val})
        outputs[root / f'playground/examples/{key}.xu'] = code
    outputs[path] = json.dumps(catalog, ensure_ascii=False, indent=2) + '\n'
    changed = [p for p, text in outputs.items() if not p.exists() or p.read_text(encoding='utf-8') != text]
    if check and changed:
        raise ValueError('Regenerate widget experiences: ' + ', '.join(str(p) for p in changed))
    if not check:
        for p in changed:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(outputs[p], encoding='utf-8', newline='\n')
    return changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    print(f'Widget examples: {len(generate(check=parser.parse_args().check))} files updated')
