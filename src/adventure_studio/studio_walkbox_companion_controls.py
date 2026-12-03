"""Use explicit walkbox companion files in the standard preview/apply transaction."""

from .scumm_boxedit_companions import assemble_walkbox_resources


def _submission(geometry, routes, scale):
    if isinstance(geometry, bytes) and geometry.startswith((b"BOXD", b"boxd")):
        return assemble_walkbox_resources(geometry, route_file=routes, scale_file=scale)
    if routes is None and scale is None:
        return geometry
    raise ValueError("Begleitdateien benötigen zuerst die passende BOXD- oder boxd-Geometrie.")


def preview_walkbox_upload(raw, room, geometry, routes, scale):
    from .studio_walkbox_exchange_controls import preview_upload
    return preview_upload(raw, room, _submission(geometry, routes, scale))


def apply_walkbox_upload(raw, room, geometry, routes, scale, checked):
    from .studio_walkbox_exchange_controls import apply_upload
    return apply_upload(raw, room, _submission(geometry, routes, scale), checked)


def build_companion_inputs(gr):
    with gr.Accordion("Getrennte BOXM- und SCAL-Dateien", open=False):
        gr.Markdown("Wähle Begleitdateien nur, wenn Routen oder Perspektive als "
                    "eigene Dateien vorliegen. Nichts wird ohne die Vorschau übernommen.")
        routes = gr.File(label="Routen als BOXM-Datei", type="binary",
                         file_types=[".boxm"], elem_id="native-box-exchange-boxm")
        scale = gr.File(label="Perspektive als SCAL-Datei", type="binary",
                        file_types=[".scal"], elem_id="native-box-exchange-scal")
    return routes, scale
