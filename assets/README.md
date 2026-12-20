# Ruvo asset library (Blender)

Every 3D asset is built ONCE and saved here. Episodes never rebuild a shape: they append these files,
so Ruvo, the buses and the street are identical in every shot of every episode.

| file | collections | what it holds |
|---|---|---|
| ruvo.blend | `Ruvo` | main character, rig (empties), all mouths, brows, antenna (permanent signature, orange bulb) |
| cast.blend | `Cast_mint`, `Cast_sky`, `Cast_lilac`, `Cast_berry`, `Cast_grandpa`, `Cast_chief` | side characters (same body, other hoodies) |
| bus.blend | `BusA` (42), `BusB` (17), `BusC` (8) | full 3D city bus: body, cab, driver, windows, wheels, lamps |
| street_set.blend | `Street`, `Lights`; worlds `Sky_morning`, `Sky_noon`, `Sky_sunset` | busy street, sidewalks, shops, lamps, trees, string lights; sun + fill per time of day |

## Using it in an episode script (Python, headless Blender = `pip install bpy`)

```python
import sys; sys.path.insert(0, "/mnt/project-files/what-if-cartoon/src3d")
import ruvo_lib as L
from ruvo3d import reset, run_pose, camera, look_at, instance, render_setup
reset()
L.street("morning")            # set + sky + lights
ruvo = L.ruvo()                # Rig: .pose(dict) .place(loc, rot_z) .set_mouth(kind) .set_brows(kind)
ruvo.pose(run_pose(0.25)); ruvo.place((0, 5, 0), 3.1416)
buses = L.buses()              # collections, use with instance(bus, name, loc, rot_z)
```

Mouths: smile, bigsmile, neutral, worried, determined, open. Brows: calm, determined, worried, happy.

## Opening by hand
Open any .blend in Blender 4.2+ (built with 5.3). Collections are marked as assets, so you can drag them
from the Asset Browser too.

## Changing a design
Edit `src3d/ruvo3d.py`, then run `python3 src3d/build_assets.py`. Never edit the shapes inside an episode.
