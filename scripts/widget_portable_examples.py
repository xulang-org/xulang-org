"""Focused experiences for the extended, unchanged desktop widget families."""

CASES = {
    'stepper': ('stepper(&identity,1,&bounds,0.0,100.0,5.0,40.0)', '"Value: " + str(int(control.value()))', 'Value: 40', 'styled-label'),
    'select': ('select_box(&identity,1,&bounds,3,0)', '"Selected: " + str(control.selected())', 'Selected: 0', 'styled-options'),
    'radio-group': ('radio_group(&context,&identity,1,&bounds,&options,0)', '"Selected: " + str(control.selected())', 'Selected: 0', 'styled'),
    'pagination': ('pagination(&context,&identity,1,&bounds,4,0)', '"Page: " + str(control.selected() + 1)', 'Page: 1', 'styled'),
    'breadcrumbs': ('breadcrumbs(&context,&identity,1,&bounds,&options)', '"Activated: " + str(last)', 'Activated: 0', 'styled'),
    'range-slider': ('range_slider(&context,&identity,1,&bounds,0.0,100.0,20.0,80.0)', '"Range: " + str(int(control.values().lower)) + " - " + str(int(control.values().upper))', 'Range: 20 - 80', 'styled'),
    'split-view': ('split_view(&identity,1,&bounds,0.4)', '"Ratio: " + str(int(control.value() * 100.0))', 'Ratio: 40', 'styled'),
    'button-group': ('button_group(&context,&identity,1,&bounds,&items,widgets.BUTTON_GROUP_SINGLE)', '"Selected: " + str(last)', 'Selected: 1', 'styled'),
    'table': ('table(&context,&identity,1,&bounds,&headers,3,0)', '"Selected: " + str(control.selected())', 'Selected: 0', 'styled'),
    'menu': ('menu(&context,&identity,1,&bounds,"Actions",&items,widgets.MENU_DROPDOWN,0)', '"Command: " + str(last)', 'Command: 0', 'styled'),
    'context-menu': ('menu(&context,&identity,1,&bounds,"Right-click here / 在此右键",&items,widgets.MENU_CONTEXT,0)', '"Command: " + str(last)', 'Command: 0', 'styled'),
    'split-button': ('menu(&context,&identity,1,&bounds,"Save",&items,widgets.MENU_SPLIT,1)', '"Command: " + str(last)', 'Command: 0', 'styled'),
    'multi-select': ('multi_select(&context,&identity,1,&bounds,&options)', '"Selected count: " + str(control.values().len)', 'Selected count: 0', 'styled'),
    'color-picker': ('color_picker(&context,&identity,1,&bounds,draw.rgb(180,69,50))', '"Color: " + control.hex()', 'Color: #B44532FF', 'styled'),
    'chart': ('chart(&context,&identity,1,&bounds)', '"Selected point: " + str(control.selection().point_id)', 'Selected point: 0', 'styled'),
}


def source(name, slug, description=''):
    constructor, summary, initial, paint = CASES[slug]
    tall = slug in ('radio-group', 'split-view', 'table', 'chart', 'color-picker', 'context-menu')
    height = 180 if tall else 44
    if slug in ('stepper', 'breadcrumbs', 'table', 'chart'):
        bounds = f'box(32.0,86.0,550.0,{height}.0)'
    elif slug in ('select', 'multi-select'):
        bounds = 'box(48.0,86.0,340.0,44.0)'
    elif slug in ('menu', 'split-button'):
        bounds = 'box(48.0,86.0,240.0,44.0)'
    elif slug == 'button-group':
        bounds = 'box(48.0,86.0,400.0,44.0)'
    elif slug == 'range-slider':
        bounds = 'box(48.0,96.0,544.0,44.0)'
    else:
        bounds = f'box(48.0,86.0,544.0,{height}.0)'

    code = '''@main
#ui
#ui/draw
#ui/layout
#ui/widgets
#playground
#time

fn box(x f64,y f64,w f64,h f64) layout.Rect {
    << layout.Rect{x: x,y: y,width: w,height: h}
}
fn demo() int {
    identity := playground.canvas_identity()
    context := draw.default_context()
    theme := playground.light_theme()
    styles := playground.light_styles()
    options := ["Design","Develop","Review"]
    headers := ["Workspace","Members"]
'''
    code += f'    bounds := {bounds}\n'
    if slug == 'button-group':
        code += '    items := [widgets.button_group_item(1,"Design"),widgets.button_group_item(2,"Develop"),widgets.button_group_item(3,"Review")]\n'
    elif slug in ('menu', 'context-menu', 'split-button'):
        code += '    items := [widgets.menu_item(1,"Save"),widgets.menu_item(2,"Export"),widgets.menu_item(3,"Duplicate")]\n'
    code += '    $control := widgets.' + constructor + ' >>>\n    $last := 0\n'
    if slug == 'stepper':
        code = code.replace('    styles := playground.light_styles()', '    $styles := playground.light_styles()')
        code += '    styles.input.indicator_size = 44.0\n'
    if slug == 'button-group':
        code += '    last = 1\n'
    if slug in ('menu', 'context-menu', 'split-button'):
        code += '    control.set_viewport(&box(0.0,0.0,640.0,360.0)) >>>\n'
    if slug == 'table':
        code += '''    for i in 0:3 { value := options[i]
        control.set_cell(i,0,&value) >>>
        number := str(12 - i * 3)
        control.set_cell(i,1,&number) >>> }
    control.set_sort_kind(1,widgets.TABLE_SORT_NUMBER) >>>
    control.set_local_sort(true) >>>
'''
    if slug == 'chart':
        code += '''    $series := widgets.chart_series(1,"Workspace",widgets.CHART_BAR)
    series.points = [widgets.chart_point(1,1.0,12.0),widgets.chart_point(2,2.0,8.0),widgets.chart_point(3,3.0,5.0)]
    control.set_series(&[series]) >>>
    _ := control.tick(&styles,time.instant_from_ns(1) >>>,true) >>>
'''
    styled = paint in ('styled', 'styled-options', 'styled-label')
    # These two controls calculate geometry during construction/painting.
    apply = styled and slug not in ('radio-group',)
    if apply:
        code += '    control.apply_styles(&styles) >>>\n'
    code += '''    $focus := widgets.focus_group(&identity,[1]) >>>
    while true {
        event := playground.next_input()
        if event.kind == 0 { <- }
        if event.kind == ui.EV_POINTER_CANCEL { focus.clear() }
        navigation := focus.input(&event)
        control.set_focus(focus.current() == 1)
        if navigation.consumed { -> }
        action := control.input(&event) >>>
        if action.request_focus { focus.focus(1) >>> }
        control.set_focus(focus.current() == 1)
        if action.kind == widgets.ACTION_ACTIVATE { last = int(action.value) }
'''
    if slug == 'button-group':
        code += '        if action.kind == widgets.ACTION_CHANGE { last = int(action.value) }\n'
    if slug in ('menu', 'context-menu', 'split-button'):
        code += '        _ := control.tick(&styles,time.instant_from_ns(event.time_ns) >>>,true) >>>\n'
    code += '''    }
    $frame := context.new_frame(8192)
    frame.begin() >>>
    frame.clear(styles.background) >>>
'''
    if slug == 'split-view':
        code += '    handle := control.layout().handle\n    frame.cursor_rect(handle.x,handle.y,handle.width,handle.height,"ew-resize") >>>\n'
    elif slug == 'range-slider':
        code += '    frame.cursor_rect(bounds.x,bounds.y,bounds.width,bounds.height,"ew-resize") >>>\n'
    elif slug == 'chart':
        code += '    frame.cursor_rect(bounds.x,bounds.y,bounds.width,bounds.height,"crosshair") >>>\n'
    elif slug in ('stepper', 'select', 'radio-group', 'pagination', 'breadcrumbs', 'button-group', 'table', 'menu', 'context-menu', 'split-button', 'multi-select', 'color-picker'):
        code += '    frame.cursor_rect(bounds.x,bounds.y,bounds.width,bounds.height,"pointer") >>>\n'
    code += '''    frame.fill_rect(28.0,70.0,584.0,240.0,draw.rgb(255,253,251)) >>>
    frame.stroke_rect(28.0,70.0,584.0,240.0,draw.rgb(217,208,217),1.0) >>>
'''
    code += f'    draw.text(32,22,20,"#282329","XUUI  /  {name}")\n'
    code += f'    draw.text(32,48,12,"#6d626e","{description}")\n'
    if paint == 'styled-label':
        code += '    value := str(int(control.value()))\n    $label := widgets.styled_label(&context,&value)\n    control.paint_styled($&frame,$&label,&styles) >>>\n'
    elif paint == 'styled-options':
        code += '    selected_index := control.selected()\n    $selected_label := widgets.styled_label(&context,&options[selected_index])\n    control.paint_styled($&frame,$&selected_label,&styles) >>>\n'
        code += '    control.paint_popup_box_styled($&frame,&styles) >>>\n    for i in 0:options.len {\n        $option := widgets.styled_label(&context,&options[i])\n        control.paint_option_styled($&frame,i,$&option,&styles) >>>\n    }\n'
    else:
        code += '    control.paint_styled($&frame,&styles) >>>\n'
    if slug in ('menu', 'context-menu', 'split-button', 'multi-select'):
        code += '    control.paint_popup_styled($&frame,&styles) >>>\n'
    if slug == 'split-view':
        code += '''    panes := control.layout()
    frame.fill_rect(panes.first.x,panes.first.y,panes.first.width,panes.first.height,draw.rgb(246,243,239)) >>>
    frame.stroke_rect(panes.first.x,panes.first.y,panes.first.width,panes.first.height,draw.rgb(217,208,217),1.0) >>>
    frame.fill_rect(panes.second.x,panes.second.y,panes.second.width,panes.second.height,draw.rgb(238,234,231)) >>>
    frame.stroke_rect(panes.second.x,panes.second.y,panes.second.width,panes.second.height,draw.rgb(217,208,217),1.0) >>>
'''
    code += f'    message := {summary}\n    draw.text(32,326,13,"#6d626e",message + "")\n    println(message)\n'
    code += '''    frame.present() >>>
    << 0
}
fn main() int {
    << demo() >>> (err) { eprintln(err.msg())
        << 1 }
}
'''
    return code, initial + '\n'
