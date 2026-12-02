# Job status

Drag the printer to rotate it. Tap the nozzle or bed marker to open Temperature with that heater selected. Tap the fan marker to open the fan speed controls. The labels show current readings. Details includes other configured heaters and sensors. Tap the thumbnail beside the filename to enlarge the sliced part.

Use the picker beside Details to choose an open-frame VzBot-style CoreXY, an i3-style bed-slinger, or a three-tower delta. KlipperScreen remembers the choice for each printer. Auto reads Klipper's kinematics. It shows the delta for `delta`, the bed-slinger for `cartesian`, `corexz`, or `hybrid_corexz`, and the CoreXY for other values. If your printer has a different frame, choose the closest model manually.

Each model has 36 transparent views. The markers follow the illustrated parts as you rotate. Toolhead position and bed height are schematic. The editable models are available as [CoreXY](../../ks_includes/assets/corexy/corexy.glb), [bed-slinger](../../ks_includes/assets/bedslinger/bedslinger.glb), and [delta](../../ks_includes/assets/delta/delta.glb) files.

While printing, the overview shows the estimated time remaining and layer progress. When paused, it shows the printer's message when available. Resume appears in the same position as Pause. Cancel opens a confirmation dialog.

These screenshots show a simulated print in the Material Dark theme.

| Landscape, 800 × 480 | Portrait, 480 × 800 |
| --- | --- |
| ![Printing in landscape](../img/panels/job_status.png) | ![Printing in portrait](../img/panels/job_status_portrait_printing.png) |
| ![Paused in landscape](../img/panels/job_status_paused.png) | ![Paused in portrait](../img/panels/job_status_portrait_paused.png) |

Tap **Details** to inspect motion, extrusion, fan speed, or time estimates. Tap **Overview** to return to the model and progress bar.

## Position info
![speed_screenshot](../img/panels/job_status_speed.png)
!!! note
    Layer is calculated from object height, it may not be accurate if variable layer is used

    If that is the case use the Layer Progress method described in the [Quicktips](../Quicktips.md#layer-progress)

## Extrusion info
![extrusion_screenshot](../img/panels/job_status_extrusion.png)

## Time info
![time_screenshot](../img/panels/job_status_time.png)

## Extra temperature items

By default, only extruder and bed temperatures will be available but additional items can be defined
using ["titlebar_items" in the config](../Configuration.md#printer-options)
