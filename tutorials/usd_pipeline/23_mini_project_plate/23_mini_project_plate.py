#!/usr/bin/env python
"""
================================================================================
Tutorial 23: Mini Project - Pressure Plate (One Asset, One Rule, One Sensor)
================================================================================

The last project of the series: the smallest project that actually runs,
built around a FORCE sensor this time.

    ONE ASSET      /World/WeighingStation  Plate + Ball (a test weight drops
                                            onto a weighing plate)
    ONE RULE       PhysicsScene gravity + RigidBodyAPI/CollisionAPI on both
                   bodies: "a mass resting on the plate produces a load"
    ONE SENSOR     /World/LoadCell     load readings (newtons) time-sliced
                                       with VALUE CLIPS

The physical consistency is the star here: the load cell must read
load = mass * gravity, i.e. 2.0 kg * 9.81 m/s^2 = 19.62 N once the ball has
landed. The clips carry exactly that curve (0 N, 0 N, 19.62 N, 19.62 N), so a
PhysX runtime drops the ball, and a plain USD viewer scrubs the falling
sequence t=0..3 with sensor readings that agree with the physics.

Covered APIs:
    UsdPhysics.Scene / RigidBodyAPI (kinematic + dynamic) / CollisionAPI /
    MassAPI, stage metersPerUnit/gravity consistency
    Value clips: template clip set + manifest (sensor readings)

Run:
    cd E:/omniverse_env
    Scripts/activate
    python tutorials/usd_pipeline/23_mini_project_plate/23_mini_project_plate.py
================================================================================
"""

import os

from pxr import Usd, UsdPhysics, UsdGeom, Sdf, Gf

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output")
CLIPS_DIR = os.path.join(SCRIPT_DIR, "output", "clips")
USDA_PATH = os.path.join(OUTPUT_DIR, "23_mini_project_plate.usda")

NUM_CLIPS = 4                            # time codes t = 0 .. 3
BALL_MASS = 2.0                          # kg
GRAVITY_CM = 981.0                       # scene units/s^2
METERS_PER_UNIT = 0.01
GRAVITY_MS = GRAVITY_CM * METERS_PER_UNIT   # 9.81 m/s^2
DROP_HEIGHT = 4.0                        # ball rest height before the drop


# ==============================================================================
# Part 1: The sensor cache - value clips of load readings
# ==============================================================================

def write_sensor_clips():
    """One tiny clip file per time code holding the load-cell reading.

    Readings: 0 N while the ball falls (t=0,1), then mass * gravity once it
    rests on the plate (t=2,3). Clip prims use the SAME path as the stage
    prim (/World/LoadCell) - this build's clips machinery maps clips by
    identical paths, and the manifest must declare the attribute too.
    """
    if not os.path.isdir(CLIPS_DIR):
        os.makedirs(CLIPS_DIR)

    landed_load = BALL_MASS * GRAVITY_MS
    for i in range(NUM_CLIPS):
        load = landed_load if i >= 2 else 0.0
        path = os.path.join(CLIPS_DIR, "sim_t.%04d.usd" % i)
        with open(path, "w") as f:
            f.write(
                "#usda 1.0\n"
                "(\n"
                "    defaultPrim = \"World\"\n"
                "    startTimeCode = %d\n"
                "    endTimeCode = %d\n"
                ")\n"
                "\n"
                "def Xform \"World\"\n"
                "{\n"
                "    def Xform \"LoadCell\"\n"
                "    {\n"
                "        custom float data:load.timeSamples = {\n"
                "            %d: %.4f,\n"
                "        }\n"
                "    }\n"
                "}\n" % (i, i, i, load))

    with open(os.path.join(CLIPS_DIR, "manifest.usda"), "w") as f:
        f.write(
            "#usda 1.0\n"
            "(\n"
            "    defaultPrim = \"World\"\n"
            ")\n"
            "\n"
            "def Xform \"World\"\n"
            "{\n"
            "    def Xform \"LoadCell\"\n"
            "    {\n"
            "        custom float data:load\n"
            "    }\n"
            "}\n")
    print("  [Sensor] %d load clips written to clips/ (landing at %.2f N)"
          % (NUM_CLIPS, BALL_MASS * GRAVITY_MS))


# ==============================================================================
# Part 2: The asset + the physics rule
# ==============================================================================

def build_stage():
    if os.path.exists(USDA_PATH):
        os.remove(USDA_PATH)

    stage = Usd.Stage.CreateNew(USDA_PATH)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, METERS_PER_UNIT)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(NUM_CLIPS - 1)

    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())

    # ---------------------------------------------------------------- ONE RULE
    # Gravity pulls the ball onto the plate; collision keeps it resting
    # there. That contact is what the sensor measures.
    scene = UsdPhysics.Scene.Define(stage, "/World/PhysicsScene")
    scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0.0, -1.0, 0.0))
    scene.CreateGravityMagnitudeAttr().Set(GRAVITY_CM)

    plate = UsdGeom.Cube.Define(stage, "/World/WeighingStation/Plate")
    plate.GetSizeAttr().Set(2.0)
    plate.AddTranslateOp().Set(Gf.Vec3d(0.0, 0.25, 0.0))
    plate_prim = plate.GetPrim()
    UsdPhysics.RigidBodyAPI.Apply(plate_prim)
    UsdPhysics.CollisionAPI.Apply(plate_prim)
    UsdPhysics.RigidBodyAPI(plate_prim).CreateKinematicEnabledAttr().Set(True)

    ball = UsdGeom.Sphere.Define(stage, "/World/WeighingStation/Ball")
    ball.GetRadiusAttr().Set(0.5)
    ball.AddTranslateOp().Set(Gf.Vec3d(0.0, DROP_HEIGHT, 0.0))
    ball_prim = ball.GetPrim()
    UsdPhysics.RigidBodyAPI.Apply(ball_prim)
    UsdPhysics.CollisionAPI.Apply(ball_prim)
    UsdPhysics.MassAPI.Apply(ball_prim)
    UsdPhysics.MassAPI(ball_prim).CreateMassAttr().Set(BALL_MASS)
    print("  [Asset] /World/WeighingStation (Plate + Ball, %.1f kg)"
          % BALL_MASS)

    # ------------------------------------------------------------ ONE SENSOR
    # The load cell sits under the plate. No reading authored here - it comes
    # from the clips via the template clip set below.
    cell = UsdGeom.Xform.Define(stage, "/World/LoadCell")
    cell.AddTranslateOp().Set(Gf.Vec3d(0.0, 0.05, 0.0))
    cell_prim = cell.GetPrim()
    cell_prim.CreateAttribute("data:load", Sdf.ValueTypeNames.Float)
    cell_prim.CreateRelationship("sensor:mountedOn").SetTargets(
        ["/World/WeighingStation/Plate"])

    clipsapi = Usd.ClipsAPI(cell_prim)
    clipsapi.SetClipManifestAssetPath(
        Sdf.AssetPath("./clips/manifest.usda"), "default")
    clipsapi.SetClipTemplateAssetPath("./clips/sim_t.####.usd", "default")
    clipsapi.SetClipPrimPath("/World/LoadCell", "default")
    clipsapi.SetClipTemplateStartTime(0.0, "default")
    clipsapi.SetClipTemplateEndTime(float(NUM_CLIPS - 1), "default")
    clipsapi.SetClipTemplateStride(1.0, "default")
    print("  [Sensor] /World/LoadCell bound to value clips")

    stage.GetRootLayer().Save()
    print("  [+] Saved stage: %s" % os.path.basename(USDA_PATH))
    return stage


# ==============================================================================
# Part 3: Reload and verify - the sensor must agree with the physics
# ==============================================================================

def verify_stage():
    print("\n--- Step 3: Reloading and verifying ---")
    stage = Usd.Stage.Open(USDA_PATH)

    scene = UsdPhysics.Scene(stage.GetPrimAtPath("/World/PhysicsScene"))
    plate = stage.GetPrimAtPath("/World/WeighingStation/Plate")
    ball = stage.GetPrimAtPath("/World/WeighingStation/Ball")
    cell = stage.GetPrimAtPath("/World/LoadCell")

    assert scene.GetPrim().IsValid(), "PhysicsScene missing"
    assert plate.IsValid() and ball.IsValid(), "weighing station incomplete"
    assert cell.IsValid(), "load cell prim missing"

    # The asset: plate anchored, ball dynamic with the authored mass.
    plate_rb = UsdPhysics.RigidBodyAPI(plate)
    ball_rb = UsdPhysics.RigidBodyAPI(ball)
    assert plate_rb.GetKinematicEnabledAttr().Get() is True, "Plate not kinematic"
    assert ball.GetPrim().HasAPI(UsdPhysics.CollisionAPI), "Ball not collidable"
    mass = UsdPhysics.MassAPI(ball).GetMassAttr().Get()
    assert mass == BALL_MASS, "unexpected ball mass"
    print("    plate kinematic       : %s" % plate_rb.GetKinematicEnabledAttr().Get())
    print("    ball mass             : %s kg" % mass)

    # The geometry: ball starts ABOVE the plate so gravity can drop it.
    ball_y = ball.GetAttribute("xformOp:translate").Get()[1]
    plate_y = plate.GetAttribute("xformOp:translate").Get()[1]
    assert ball_y > plate_y, "ball must start above the plate"
    print("    ball above plate      : %.1f > %.1f" % (ball_y, plate_y))

    # The physics: gravity magnitude consistent with metersPerUnit.
    gravity = scene.GetGravityMagnitudeAttr().Get()
    mpu = UsdGeom.GetStageMetersPerUnit(stage)
    print("    gravity               : %s (units) * %s m/unit = %s m/s^2"
          % (gravity, mpu, gravity * mpu))
    assert abs(gravity - GRAVITY_CM) < 1e-6, "unexpected gravity"

    # The sensor: readings must resolve through VALUE CLIPS and match
    # load = mass * gravity once the ball has landed.
    loads = cell.GetAttribute("data:load")
    expected_load = BALL_MASS * gravity * mpu
    for i in range(NUM_CLIPS):
        reading = loads.Get(i)
        expected = expected_load if i >= 2 else 0.0
        assert reading is not None and abs(reading - expected) < 1e-3, \
            "t=%d: load %s != physics %s" % (i, reading, expected)
        print("    t=%d: load cell %.2f N (physics %.2f N)"
              % (i, reading, expected))

    info = loads.GetResolveInfo(Usd.TimeCode(2))
    assert info.GetSource() == Usd.ResolveInfoSourceValueClips, \
        "sensor reading did not come from clips: %s" % info.GetSource()
    print("    readings source       : %s" % info.GetSource())
    print("    [OK] mini project verification passed")


# ==============================================================================
# Main entry point
# ==============================================================================

def main():
    print("=" * 80)
    print("Tutorial 23: Mini Project - Pressure Plate")
    print("=" * 80)

    print("\n--- Step 1: Writing sensor clips (the sensor's data stream) ---")
    write_sensor_clips()

    print("\n--- Step 2: Building the asset + the physics rule ---")
    build_stage()

    verify_stage()

    print("\n" + "=" * 80)
    print("Tutorial 23 complete!")
    print("One asset (/World/WeighingStation) + one rule (gravity + contact)")
    print("+ one sensor (/World/LoadCell, value clips). Scrub t=0..3 in")
    print("USDView, or drop the stage into Omniverse Composer and PhysX drops")
    print("the ball - the load cell then reads mass * gravity.")
    print("USD output: %s" % USDA_PATH)
    print("=" * 80)


if __name__ == "__main__":
    main()
