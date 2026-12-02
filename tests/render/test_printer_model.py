import pytest
from preview_panel import _build

pytestmark = pytest.mark.render


@pytest.mark.parametrize("width,height", [(800, 480), (480, 800)])
def test_printer_controls_open_the_selected_device(weston, monkeypatch, width, height):
    screen, _, panel, window = _build("job_status", width, height)
    opened = []
    monkeypatch.setattr(screen, "show_panel", lambda name, **kwargs: opened.append((name, kwargs)))
    try:
        for part in ("bed", "nozzle", "fan"):
            button = panel.model.buttons[part]
            assert button.get_mapped()
            button.clicked()
        assert opened == [
            ("temperature", {"extra": "heater_bed"}),
            ("temperature", {"extra": "extruder"}),
            ("fan", {}),
        ]
    finally:
        panel.deactivate()
        window.destroy()


def test_rotated_pin_targets_active_tool_without_sending_a_print_command(weston, monkeypatch):
    screen, _, panel, window = _build("job_status", extruders=2)
    opened = []
    monkeypatch.setattr(screen, "show_panel", lambda name, **kwargs: opened.append((name, kwargs)))
    try:
        screen.printer.set_stat("toolhead", {"extruder": "extruder1"})
        panel.process_update("notify_status_update", {"toolhead": {"extruder": "extruder1"}})
        model = panel.model
        before = model.pin_position("nozzle")
        model.drag.emit("drag-begin", *before)
        model.drag.emit("drag-update", 80, 0)
        model.drag.emit("drag-end", 80, 0)
        assert opened == []
        after = model.pin_position("nozzle")
        assert after != before
        model.drag.emit("drag-begin", *after)
        model.drag.emit("drag-end", 0, 0)
        assert opened == [("temperature", {"extra": "extruder1"})]
    finally:
        panel.deactivate()
        window.destroy()
