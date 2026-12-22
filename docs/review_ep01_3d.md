# Ep01 3D review (Dec 22) — issues found, with timestamps

| shot | time | issue | fix |
|---|---|---|---|
| ALL bus close-ups (p_01 0:08.7, p_02 0:11.5, p_03 0:12.7, w_09 0:41, ...) | | driver sits too low: face hidden behind dash + steering wheel; the white windshield glints cross the driver's face | bus asset: driver up, wheel lower, glints moved to the passenger side |
| w_04 | 0:26.1 | Ruvo's side-eye turns the head so far that the mouth sits on the outline edge (looks broken) | smaller head turn, camera more frontal |
| w_05 | 0:28.4 | "1830s" text baked into the sepia picture gets cut at the top edge during the push-in | crop the picture under the text |
| w_07 (+ kitchen two-shots) | 0:34.6 | both characters in pure profile; Ruvo's open mouth reads as a red clown nose | turn both 30° toward camera |
| w_13 | 0:50.3 | "Uh... hi?" — bus that should loom behind Ruvo is missing; arm pose with floating hand | add the bus behind, fix arms |
| w_15 | 0:53.0 | first second: a lamp post fills the middle of the frame | move camera off the pole |
| e_03 | 1:05.9 | the two elephants are seen from behind only | turn them side-on |
| e_05, e_07 | 1:13.0, 1:16.3 | buses in the ring overlap/intersect each other | fewer buses, spaced on the ring |
| e_06..e_09 park | 1:14–1:23 | green grass bounce turns white heads mint/cyan (Ruvo's face changes colour — breaks "character never changes") | park: less green bounce (neutral ground under cast, fewer diffuse bounces) |
| e_12 | 1:27.9 | "SUBSCRIBE" on the bus side is faint and ghosted | solid bold lettering |
| t_01 | 1:32.8 | push-in crops "BREAKING NEWS" title; anchor's pink top may read as a girl | gentler push-in; anchor in blue |
| t_03 (+ OMER's screenshot x_13/z_02) | 1:38.9 | chief/grandpa/Ruvo shown from behind — back of heads, no faces | camera from the front side / 3-4 view |
| t_08 | 1:57.4 | camera drifts off the buses and ends on an empty sidewalk wall | keep the camera on the bus fronts |
| l_02..l_04, l_08 | 2:05–2:39 | Ruvo and Grandpa sit on nothing (floating seated pose on the bridge) | add a low concrete kerb/bench under them |
| l_10, w_16 | 2:45.7, 0:58.0 | lamp post in the foreground blocks the right of the frame | move the camera off the pole |
| x_01 | 2:49.7 | "running over the bridge" — Ruvo is not in the shot | put Ruvo in front of the buses, in frame |
| x_06 | 2:59.4 | "Stop!" — chief's arms hang down (should be out), he is small in frame, no buses/Ruvo in shot | arms-out pose, tighter framing with Ruvo and buses |
| x_07 | 3:00.1 | top-down: buses point at the centre instead of circling, read as a random pile | buses tangent to the circle |
| x_08 | 3:03.8 | dizzy stars seen edge-on (yellow bars) | stars face the camera |
| x_09 | 3:08.2 | depot: the block of buses floats above the end of the ground (void below) | ground under the whole lot / camera |
| x_12 | 3:16.3 | last stop on an empty peach void, no depot behind | turn to the depot hall + parked buses |
| x_13, z_02 (OMER's screenshot) | 3:19.7, 3:45 | Ruvo and Grandpa seen from behind, driver's face hidden | camera from the side, 3/4 faces |
| z_04 | 3:53.8 | "this time the door opens" — the bus hides Ruvo and the door opening is never seen | camera on Ruvo's side, door visible |
| e_09, e_08, e_06 | 1:14–1:23 | (see park) | |

## Fixes applied (Dec 22)
- **Bus asset (bus.blend)**: driver moved to the right half of the windscreen (clear of the two white glints), seat raised so the whole face shows above the dash; steering wheel lowered in front of him. `seat()` in ep01_3d.py uses the same seat, so talking drivers match the asset.
- **Kitchen**: Grandpa and Ruvo cheated 30° toward camera (3/4 faces); w_03/w_04 singles pulled back; w_04 head turn halved; w_05 sepia card kept whole in frame (gentle push-in, correct aspect).
- **Poles**: any street lamp post closer than 9 m inside the frame is hidden automatically (`clear_poles`) – fixes w_15, w_16, l_10.
- **e_03** elephants 3/4 front (trunks visible); **e_05/e_07** ring spacing ≥13.5 m per bus (no overlaps); **park** grass no longer bounces green onto faces, benches have legs.
- **e_12** SUBSCRIBE: bold yellow letters on a dark ad panel.
- **t_01** anchor in blue (new `navy` cast outfit), push-in keeps BREAKING NEWS in frame; **t_03** chief in 3/4 front with Ruvo + buses; **t_08** pan stays on the bus fronts.
- **w_13** bus right behind Ruvo, real "hi" wave. **wave_pose** fixed globally (arm really goes up: w_08, x_16).
- **Bridge l_02–l_04, l_08**: concrete kerb under the seated characters.
- **x_01** Ruvo in frame running ahead of the buses; **x_06** arms really out (arms_out_pose fixed), wide side view; **x_07** 5 small buses in a neat ring; **x_08** stars face the camera; **x_09** ground + entry road + gap in the fence.
- **Depot**: town skyline, fence and trees behind the last stop (x_12 no void).
- **x_13/z_02** Ruvo and Grandpa face camera (3/4), bus behind; **z_04** Ruvo smiles at us, then walks to the door, which slides open.

## Rules added for future episodes (style-guide)
- Never shoot a key moment from behind the characters; cheat bodies ~30° toward camera.
- Driver sits right of the windscreen glints; check the face is fully above the dash.
- No lamp posts in the foreground; no seated pose without a seat; no ground void behind a shot.
- Grass/coloured ground must not bounce its colour onto white heads (visible_diffuse off).
- Check poses actually read on screen (arms out / waves).
