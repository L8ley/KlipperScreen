import pytest
from preview_panel import _build

pytestmark = pytest.mark.render


@pytest.mark.parametrize("width,height", [(480, 320), (320, 480), (800, 480), (480, 800)])
def test_print_overview_pause_and_resume(weston, width, height, monkeypatch):
    screen, host, panel, window = _build("job_status", width, height)
    requests = []
    monkeypatch.setattr(
        screen, "_send_action", lambda widget, method, params: requests.append((method, params))
    )
    try:
        remaining = panel.labels["headline"].get_text()
        assert remaining.endswith(("m", "min"))
        assert 0 < panel.progress_bar.get_fraction() < 1
        panel.details.clicked()
        assert panel.buttons["elapsed"].get_mapped()
        panel.buttons["elapsed"].clicked()
        assert panel.labels["time_left"].get_mapped()

        panel.buttons["pause"].clicked()
        panel.process_update(
            "notify_status_update", {"print_stats": {"state": "paused", "message": "Load filament"}}
        )
        assert panel.labels["headline"].get_mapped()
        assert panel.labels["headline"].get_text() == "Paused"
        assert panel.labels["lcdmessage"].get_text() == "Load filament"
        assert panel.buttons["resume"].get_mapped()
        assert not panel.buttons["pause"].get_mapped()
        assert host.main_grid.get_preferred_width()[0] <= width
        assert host.main_grid.get_preferred_height()[0] <= height

        panel.process_update("notify_status_update", {"print_stats": {"message": ""}})
        assert not panel.labels["lcdmessage"].get_visible()
        panel.buttons["resume"].clicked()
        panel.process_update("notify_gcode_response", "// action:resumed")
        assert panel.labels["headline"].get_text() == remaining
        assert requests == [("printer.print.pause", {}), ("printer.print.resume", {})]
    finally:
        panel.deactivate()
        window.destroy()


def test_print_without_thumbnail_or_estimate(weston, monkeypatch):
    screen, _, panel, window = _build("job_status")
    monkeypatch.setattr(screen.files, "has_thumbnail", lambda filename: False)
    try:
        screen.printer.set_stat("virtual_sdcard", {"progress": 0})
        panel.process_update(
            "notify_status_update", {"print_stats": {"filename": "no-preview.gcode"}}
        )
        assert panel.labels["file"].get_text() == "no-preview"
        assert not panel.labels["thumbnail"].get_visible()
        assert panel.labels["headline"].get_text() == "-"
        assert panel.labels["overview_layer"].get_text() == ""

        screen.printer.set_stat("display_status", {"message": "Check the spool"})
        panel.process_update("notify_gcode_response", "// action:paused")
        assert panel.labels["lcdmessage"].get_text() == "Check the spool"
        assert panel.buttons["resume"].get_mapped()
    finally:
        panel.deactivate()
        window.destroy()
