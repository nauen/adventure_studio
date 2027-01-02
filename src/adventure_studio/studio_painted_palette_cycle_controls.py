"""Select painted pixels and adopt a reviewed native background animation."""
from hashlib import sha256

from PIL import ImageDraw

from .studio_painted_palette_cycle import apply_painted_cycle, painted_background, prepare_painted_cycle
from .studio_room_palette_cycles import _room
from .studio_scene_asset import approve_scene_image_edit


def _context(raw, room, story, linked):
    return (sha256(raw.encode('utf-8')).hexdigest(), room,
            sha256(story.encode('utf-8')).hexdigest() if linked and story else None) if raw else None


def _draw(raw, room, points, sample):
    image = painted_background(_room(raw, room)[1])
    pen = ImageDraw.Draw(image)
    if len(points) > 1:
        pen.line([*points, points[0]], fill='#facc15', width=1)
    for x, y in points:
        pen.ellipse((x - 2, y - 2, x + 2, y + 2), fill='#facc15')
    if sample is not None:
        x, y = sample
        pen.ellipse((x - 3, y - 3, x + 3, y + 3), outline='white')
    return image


def build_painted_palette_cycle_controls(gr):
    with gr.Accordion('Gemalte Bildbereiche animieren', open=False, elem_id='native-painted-cycle'):
        gr.Markdown('Vorhandene Pinselstriche statt neuer Effektflächen animieren. '
                    'Umriss im Bild markieren, einen Farbton darin aufnehmen und die betroffenen Pixel prüfen. '
                    'Ein vorhandener Zyklus kann auf weitere gemalte Pixel erweitert werden, ohne seine Farben, Richtung oder sein Tempo zu verändern. '
                    'Die Vorschau zeigt einen Farbwechsel, keine laufende Animation. '
                    'Beim Übernehmen werden die ausgewählten Bildfarben angepasst. Das Entfernen des Farbzyklus stoppt '
                    'die Bewegung, stellt die ursprünglichen Farben aber nicht wieder her. Zum Experimentieren zuerst eine Projektkopie speichern.')
        load = gr.Button('Raumgrafik laden / Auswahl zurücksetzen', elem_id='native-painted-cycle-load')
        mode = gr.Radio(['Umriss markieren', 'Farbton aufnehmen'], value='Umriss markieren', label='Bildwerkzeug',
                        elem_id='native-painted-cycle-mode')
        view = gr.Image(label='Raumgrafik: Umriss und Farbpunkt anklicken', interactive=False, format='png',
                        elem_id='native-painted-cycle-view')
        with gr.Row():
            x_pos = gr.Number(label='Raum-X', precision=0, elem_id='native-painted-cycle-x')
            y_pos = gr.Number(label='Raum-Y', precision=0, elem_id='native-painted-cycle-y')
            exact = gr.Button('Bildpunkt exakt übernehmen', elem_id='native-painted-cycle-exact')
        undo = gr.Button('Letzten Umrisspunkt entfernen', elem_id='native-painted-cycle-undo')
        with gr.Row():
            tolerance = gr.Slider(0, 255, value=45, step=1, label='Farbtoleranz', elem_id='native-painted-cycle-tolerance')
            contrast = gr.Slider(0, 255, value=0, step=1, label='Helle Details gegenüber Umgebung',
                                 elem_id='native-painted-cycle-contrast')
        existing = gr.Dropdown(label='Vorhandenen Farbzyklus erweitern (optional)',
                               choices=[('Neuen Farbzyklus anlegen', '')], value='',
                               elem_id='native-painted-cycle-existing')
        with gr.Row():
            name = gr.Textbox(label='Name des neuen Farbzyklus', value='Farbzyklus', elem_id='native-painted-cycle-name')
            period = gr.Number(label='Ticks zwischen Farbwechseln', value=8, precision=0, elem_id='native-painted-cycle-period')
            phases = gr.Number(label='Anzahl Animationsfarben (maximal)', value=8, precision=0,
                               elem_id='native-painted-cycle-phases')
        review = gr.Button('Ausgewählte Pixel und Farbwechsel prüfen', elem_id='native-painted-cycle-review')
        report = gr.Textbox(label='Auswahl-Status', interactive=False, elem_id='native-painted-cycle-status')
        mask = gr.Image(label='Gelb: tatsächlich ausgewählte Pixel', interactive=False, format='png', elem_id='native-painted-cycle-mask')
        with gr.Row():
            before = gr.Image(label='Unveränderte Grafik', interactive=False, format='png')
            after = gr.Image(label='Grafik nach dem Farbwechsel', interactive=False, format='png')
        adopt = gr.Button('Geprüfte Auswahl und Farbzyklus übernehmen', interactive=False, elem_id='native-painted-cycle-adopt')
        context, points, sample, ticket = gr.State(), gr.State([]), gr.State(), gr.State()

    def cleared(message='Auswahl prüfen, bevor sie übernommen wird.'):
        return message, None, None, None, None, gr.update(interactive=False)

    def check(raw, room, story, linked, loaded):
        if loaded is None or loaded != _context(raw, room, story, linked):
            raise ValueError('Raum oder Projekt hat sich geändert. Bitte Raumgrafik neu laden.')

    def cycle_choices(raw, room):
        cycles = _room(raw, room)[1].palette_cycles
        return gr.update(choices=[('Neuen Farbzyklus anlegen', ''),
                                  *((cycle.name, cycle.name) for cycle in cycles)], value='')

    def reset_form():
        return (gr.update(value='Farbzyklus', interactive=True),
                gr.update(value=8, interactive=True), gr.update(value=8, interactive=True))

    def load_room(raw, room, story, linked):
        try:
            return (_draw(raw, room, [], None), _context(raw, room, story, linked), [], None,
                    cycle_choices(raw, room), *reset_form(), *cleared('Umriss anklicken und Farbton aufnehmen.'))
        except ValueError as exc:
            return (None, None, [], None, gr.update(choices=[('Neuen Farbzyklus anlegen', '')], value=''),
                    *reset_form(), *cleared(str(exc)))

    def select_existing(raw, room, story, linked, loaded, selected):
        try:
            check(raw, room, story, linked, loaded)
            if not selected:
                return *reset_form(), *cleared()
            cycle = next((c for c in _room(raw, room)[1].palette_cycles if c.name == selected), None)
            if cycle is None:
                raise ValueError('Der gewählte Farbzyklus ist nicht mehr in diesem Raum.')
            return (gr.update(value=cycle.name, interactive=False),
                    gr.update(value=cycle.period_ticks, interactive=False),
                    gr.update(value=cycle.last-cycle.first+1, interactive=False), *cleared())
        except ValueError as exc:
            return *reset_form(), *cleared(str(exc))

    def pick_point(raw, room, story, linked, loaded, vertices, color_point, choice, point):
        try:
            check(raw, room, story, linked, loaded)
            point = tuple(point)
            geometry = _room(raw, room)[1].geometry
            if (len(point) != 2 or any(type(value) is not int for value in point)
                    or not (0 <= point[0] < geometry.room_width and 0 <= point[1] < geometry.room_height)):
                raise ValueError('Bitte einen Punkt auf der Raumgrafik wählen.')
            if choice == 'Umriss markieren':
                vertices = [*vertices, point]
            else:
                color_point = point
            return _draw(raw, room, vertices, color_point), vertices, color_point, *cleared()
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc

    def pick(raw, room, story, linked, loaded, vertices, color_point, choice, evt: gr.SelectData):
        return pick_point(raw, room, story, linked, loaded, vertices, color_point, choice, evt.index)

    def point_exact(raw, room, story, linked, loaded, vertices, color_point, choice, x, y):
        return pick_point(raw, room, story, linked, loaded, vertices, color_point, choice, (x, y))

    def undo_point(raw, room, story, linked, loaded, vertices, color_point):
        try:
            check(raw, room, story, linked, loaded)
            vertices = vertices[:-1]
            return _draw(raw, room, vertices, color_point), vertices, color_point, *cleared()
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc

    def arguments(raw, room, story, linked, loaded, vertices, color_point, tol, con, title, ticks, count, extend):
        check(raw, room, story, linked, loaded)
        if color_point is None:
            raise ValueError('Bitte zuerst einen Farbton aufnehmen.')
        if any(not isinstance(value, (int, float)) or not float(value).is_integer() for value in (tol, con, ticks, count)):
            raise ValueError('Bitte ganze Zahlen für Farbe und Tempo wählen.')
        return (raw, room, vertices, color_point, int(tol), int(con), title, int(ticks), int(count)), (extend or "")

    def preview(*values):
        try:
            args, extend = arguments(*values)
            result = prepare_painted_cycle(*args, extend_name=extend)
            if values[3]:
                approve_scene_image_edit(values[2], args[0], result.project, args[1])
            return (f'{result.selected_count} ausgewählte Bildpixel, Palettenplätze {result.first}–{result.last}. '
                    'Noch nicht übernommen.', result.selection, result.before, result.after, result.ticket,
                    gr.update(interactive=True))
        except ValueError as exc:
            return cleared(str(exc))

    def apply(*values):
        try:
            args, extend = arguments(*values[:-1])
            updated = apply_painted_cycle(*args[:-1], values[-1], phases=args[-1], extend_name=extend)
            story, linked = values[2:4]
            approved = approve_scene_image_edit(story, args[0], updated, args[1]) if linked else story
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        return (updated, approved if linked and approved != story else gr.skip(), _draw(updated, args[1], [], None),
                _context(updated, args[1], approved, linked), [], None, cycle_choices(updated, args[1]), *reset_form(),
                *cleared('Farbzyklus übernommen. Im Farbzyklus-Editor kann er weiter bearbeitet werden.'))

    def bind(native_state, native_room, story_state, linked_state):
        serial = {'concurrency_id': 'painted-room-cycle', 'concurrency_limit': 1}
        outputs = [report, mask, before, after, ticket, adopt]
        project_inputs = [native_state, native_room, story_state, linked_state]
        form_outputs = [existing, name, period, phases]
        load.click(load_room, project_inputs, [view, context, points, sample, *form_outputs, *outputs], **serial)
        view.select(pick, [*project_inputs, context, points, sample, mode],
                    [view, points, sample, *outputs], **serial)
        exact.click(point_exact, [*project_inputs, context, points, sample, mode, x_pos, y_pos],
                    [view, points, sample, *outputs], **serial)
        undo.click(undo_point, [*project_inputs, context, points, sample], [view, points, sample, *outputs], **serial)
        existing.input(select_existing, [*project_inputs, context, existing], [name, period, phases, *outputs], **serial)
        fields = [tolerance, contrast, name, period, phases]
        for field in fields:
            field.input(lambda: cleared(), None, outputs, show_progress='hidden', **serial)
        inputs = [*project_inputs, context, points, sample, *fields, existing]
        review.click(preview, inputs, outputs, **serial)
        adopt.click(apply, [*inputs, ticket],
                    [native_state, story_state, view, context, points, sample, *form_outputs, *outputs], **serial)

    return bind
