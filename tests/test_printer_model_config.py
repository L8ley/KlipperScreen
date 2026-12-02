from unittest.mock import Mock

from ks_includes.config import KlipperScreenConfig


def test_model_preference_survives_restart_per_printer(tmp_path):
    path = tmp_path / "KlipperScreen.conf"
    path.write_text(
        "[printer VzBot]\nmoonraker_host: localhost\n[printer Workshop]\nprinter_model: delta\n"
    )
    config = KlipperScreenConfig(str(path), Mock())
    config.set("printer VzBot", "printer_model", "bedslinger")
    config.set("printer Workshop", "printer_model", "auto")
    config.save_user_config_options()

    loaded = KlipperScreenConfig(str(path), Mock())
    assert loaded.get_printer_config("VzBot")["printer_model"] == "bedslinger"
    assert loaded.get_printer_config("Workshop")["printer_model"] == "auto"
