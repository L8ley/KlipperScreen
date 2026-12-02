import pytest
from fakes.runtime import FakeScreen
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


@pytest.mark.parametrize("format_id", ["corexy", "bedslinger", "delta"])
def test_rotated_pin_targets_active_tool_without_sending_a_print_command(
    weston, monkeypatch, format_id
):
    screen, _, panel, window = _build("job_status", extruders=2)
    opened = []
    monkeypatch.setattr(screen, "show_panel", lambda name, **kwargs: opened.append((name, kwargs)))
    try:
        screen.printer.set_stat("toolhead", {"extruder": "extruder1"})
        panel.process_update("notify_status_update", {"toolhead": {"extruder": "extruder1"}})
        model = panel.model
        model.selector.set_active_id(format_id)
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


def test_model_picker_changes_geometry_and_restores_automatic_choice(weston):
    screen, _, panel, window = _build("job_status")
    try:
        model = panel.model
        assert model.format_id == "bedslinger"
        assert model.selector.get_active_id() == "auto"
        assert model.selector.get_mapped()
        pins = []
        for format_id in ("corexy", "bedslinger", "delta"):
            model.selector.set_active_id(format_id)
            assert model.format_id == format_id
            assert screen._config.get_config()["printer main"]["printer_model"] == format_id
            model.rotate_to(9)
            pins.append(model.pin_position("bed"))
        assert len(set(pins)) == 3
        model.selector.set_active_id("auto")
        assert model.format_id == "bedslinger"
    finally:
        panel.deactivate()
        window.destroy()


@pytest.mark.parametrize(
    "kinematics,configured,expected",
    [
        ("corexy", "auto", "corexy"),
        ("delta", "auto", "delta"),
        ("delta", "corexy", "corexy"),
        ("delta", "../unknown", "delta"),
        ("unrecognized", "auto", "corexy"),
    ],
)
def test_model_on_connection(weston, kinematics, configured, expected):
    from ks_includes.widgets.printer_model import PrinterModel

    screen = FakeScreen()
    screen.printer.config["printer"]["kinematics"] = kinematics
    screen._config.set("printer main", "printer_model", configured)
    model = PrinterModel(screen, {}, None)
    try:
        assert model.format_id == expected
    finally:
        model.destroy()
