# Tutorial 23: Mini Project — Pressure Plate

The last project of the series: one asset, one physics rule, one sensor —
built around a **force** sensor, and the stage's physics is the rule itself.

## Overview

| Piece | Prim(s) | What it is |
|-------|---------|------------|
| **One asset** | `/World/WeighingStation` (Plate + Ball) | A weighing station: a kinematic plate and a 2 kg test ball that drops onto it |
| **One rule** | `PhysicsScene` gravity + `RigidBodyAPI`/`CollisionAPI` on both bodies | A mass resting on the plate produces a load — no joint, no servo, just gravity and contact |
| **One sensor** | `/World/LoadCell` | A load cell whose `data:load` readings (newtons) stream in as **value clips** |

Physical consistency is the star: once the ball rests on the plate, the load
cell must read **load = mass × gravity = 2.0 kg × 9.81 m/s² = 19.62 N**. The
clips carry exactly that curve, so the sensor readings always agree with the
physics.

## Prerequisites

- Tutorials 01–20 (especially 13 and 18 — rigid-body physics and value clips)
- USD 26.x via `usd-core`; no GPU or renderer required to build and verify

## How to Run

```batch
cd E:\omniverse_env
Scripts\activate
python tutorials\usd_pipeline\23_mini_project_plate\23_mini_project_plate.py
```

Re-running is safe: the script deletes and regenerates its output.

## What It Does

1. **Writes the sensor cache** — `output\clips\sim_t.0000–0003.usd` hold one
   load sample each (0, 0, 19.62, 19.62 N — the ball lands between t=1 and
   t=2) plus a manifest declaring `data:load`.
2. **Builds the stage** — PhysicsScene (gravity 981 cm/s² at
   metersPerUnit 0.01 = 9.81 m/s²), the station asset (kinematic Plate +
   dynamic Ball with mass 2.0 kg starting 4 units above the plate), and the
   load cell prim bound to the clip set.
3. **Reloads and verifies** — the ball must start above the plate, gravity
   must be consistent with the stage units, and every clip reading must equal
   the physically expected load:

```
t=0: load cell 0.00 N (physics 0.00 N)      falling
t=1: load cell 0.00 N (physics 0.00 N)      falling
t=2: load cell 19.62 N (physics 19.62 N)    landed
t=3: load cell 19.62 N (physics 19.62 N)    resting
```

## Key API / Concepts

- `UsdPhysics.Scene` gravity magnitude × stage `metersPerUnit` — real-world
  units: 981 cm/s² = 9.81 m/s², so `mass × gravity` is true newtons
- `UsdPhysics.RigidBodyAPI` kinematic vs dynamic — the anchored plate vs the
  falling ball; `UsdPhysics.MassAPI` for the authored mass
- `Usd.ClipsAPI` setters — template clip sets authored programmatically
- `Usd.ResolveInfo.GetSource() == Usd.ResolveInfoSourceValueClips`
- Sensor-to-physics agreement: `data:load(t) == mass × gravity` after impact

## Output

```
23_mini_project_plate\
├── 23_mini_project_plate.py
├── guide.md
└── output\
    ├── 23_mini_project_plate.usda   # the runnable stage
    └── clips\                       # manifest + sim_t.0000–0003.usd
```

## Notes

- **"Actually runs" means:** scrub t=0..3 in any USD viewer and the falling
  sequence plays with sensor readings that agree with the physics; drop the
  stage into Omniverse Composer and PhysX drops the ball onto the plate for
  real.
- The three mini projects (21–23) cover the three fundamental sensor-driven
  motions: **rotate** (21), **translate** (22), **fall + contact** (23).
- Extend it by adding a second ball, a heavier load, or writing the clips
  from a live simulator — the series ends here, your pipelines begin here.
