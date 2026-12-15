using System.Collections.Generic;
using UnityEngine;

namespace RocketGame
{
    internal sealed class HardCutCourse
    {
        internal const string RootName = "Hard Cut V3 course";
        private static readonly Color Gold = new Color32(255, 209, 102, 255);
        private static readonly Color Orange = new Color32(255, 119, 54, 255);
        private static readonly Color Cyan = new Color32(154, 246, 255, 255);
        private static readonly Color Dark = new Color32(39, 47, 61, 255);
        private readonly StageDefinition stage;
        private readonly StageWorld world;
        private readonly ArcadeArt art;
        private readonly Transform course;

        private SurfaceId RockSurface => stage.Id switch { 1 => SurfaceId.Ice, 2 => SurfaceId.Basalt, _ => SurfaceId.Sandstone };
        private SurfaceId RockCrownSurface => stage.Id switch { 1 => SurfaceId.Snow, 2 => SurfaceId.CharredRock, _ => SurfaceId.Sand };
        private SurfaceId GateStoneSurface => stage.Id == 3 ? SurfaceId.Concrete : stage.Id == 1 ? SurfaceId.Ice : stage.Id == 2 ? SurfaceId.Basalt : SurfaceId.Sandstone;
        private Color CityConcreteTint => new Color(0.76f, 0.84f, 0.92f);

        internal static void Build(StageDefinition stage, StageWorld world, ArcadeArt art)
        {
            var builder = new HardCutCourse(stage, world, art);
            switch (stage.Id)
            {
                case 1: builder.Arctic(); break;
                case 2: builder.Volcanic(); break;
                case 3: builder.Megapolis(); break;
                default: builder.Desert(); break;
            }

            world.Hazards = builder.course.GetComponentsInChildren<CourseHazard>(true);
            builder.Beacon();
        }

        private HardCutCourse(StageDefinition stage, StageWorld world, ArcadeArt art)
        {
            this.stage = stage;
            this.world = world;
            this.art = art;
            course = art.Group(RootName, world.transform).transform;
        }

        private void Desert()
        {
            for (int i = 0; i < 5; i++)
                Rock("Sea stack " + (i + 1), i % 2 == 0 ? -10 : 10, 155 + 60 * i, 11, 24 + (i % 3) * 5);
            Gate("Sandstone arch 1", 476, 38, 36, 13);
            Gate("Sandstone arch 2", 545, 38, 36, 13);
            Rock("Rock needle", -10, 602, 7, 27);
            Wreck("Shipwreck 1", -14, 728, 9, false);
            Wreck("Shipwreck 2", 13, 775, 11, false);
            Wreck("Shipwreck 3 and mast", 11, 829, 12, true);
            for (int i = 0; i < 3; i++)
                Rock("Rock tooth " + (i + 1), i % 2 == 0 ? -8 : 8, 929 + i * 53, 8, 17 + 4 * i);

            Routes(new[] { Point(0, 14, 55), Point(13, 29, 155), Point(-13, 32, 215), Point(13, 34, 275),
                Point(-13, 36, 335), Point(13, 32, 395), Point(0, 23, 476), Point(0, 23, 545), Point(0, 40, 620),
                Point(0, 29, 728), Point(-13, 35, 829), Point(0, 35, 950), Point(0, 32, 1030), stage.TargetPosition },
                new[] { Point(10, 32, 275), Point(4, 53, 423), Point(1, 62, 505), Point(0, 48, 620) });
        }

        private void Arctic()
        {
            for (int i = 0; i < 3; i++)
                Rock("Launch ice needle " + (i + 1), i % 2 == 0 ? -19 : 19, 81 + 53 * i, 10, 24 + 10 * i);
            for (int i = 0; i < 6; i++)
                Rock("Slalom iceberg " + (i + 1), i % 2 == 0 ? -19 : 19, 375 + i * 112, 22, 58 + 12 * (i % 3));
            Buoy(-34, 655);
            Buoy(33, 1230);
            Transform arch = Gate("Calving ice arch", 1360, 102, 62, 19);
            var ice = Hazard("Calving chunks", 1360, Point(24, 85, 0), Point(24, 5, 0), 0.7f, 1.12f);
            WarningLine(ice, Point(25, 57, -18), Point(25, 8, -18));
            for (int i = 0; i < 3; i++)
                Box("Falling ice", ice.Body, Point(i * 5 - 5, -i * 6, 0), Point(5, 5, 6), SurfaceId.Ice, true)
                    .transform.localRotation = Quaternion.Euler(20 + 11 * i, 24, 17);
            for (int i = 0; i < 5; i++)
                Box("Hanging icicle", arch, Point(-42 + 21 * i, 67, 0), Point(3, 10, 6), SurfaceId.Ice, true);
            Wreck("Frozen trawler and mast", 12, 1535, 23, true);
            Rock("Twin iceberg 1", -19, 1920, 23, 45);
            Rock("Twin iceberg 2", 32, 2070, 27, 56);
            Routes(new[] { Point(0, 86, 90), Point(0, 141, 245), Point(19, 111, 375), Point(-19, 101, 487),
                Point(19, 95, 599), Point(-19, 91, 711), Point(19, 87, 823), Point(-19, 83, 935), Point(-19, 58, 1160),
                Point(-19, 46, 1360), Point(-9, 53, 1535), Point(7, 37, 1920), Point(-16, 29, 2070), stage.TargetPosition },
                new[] { Point(-8, 60, 1180), Point(12, 43, 1360), Point(5, 43, 1458), Point(-9, 53, 1535) });
        }

        private void Volcanic()
        {
            Gate("Basalt arch 1", 260, 100, 76, 26);
            for (int i = 0; i < 3; i++)
                Rock("Basalt tooth " + (i + 1), i % 2 == 0 ? -22 : 22, 505 + 203 * i, 18, 54 + 10 * i);
            Gate("Basalt arch 2", 1125, 108, 60, 27);
            Geyser(1370, 24, 0.3f);
            Transform plug = Gate("Volcanic Plug and lava tunnel", 2060, 64, 40, 68);
            Glow("Tunnel lip", plug, Point(0, 45, -33), Point(64, 10, 5), Orange, 1.7f, true);
            Rock("Volcanic Plug west peak", -36, 2060, 23, 96, plug);
            Rock("Volcanic Plug east peak", 34, 2060, 24, 105, plug);
            Gate("Basalt arch 3", 2530, 114, 87, 28);
            Geyser(2775, 29, 1.7f);
            Gate("Basalt arch 4", 3140, 112, 64, 24);
            Gate("Basalt arch 5", 3252, 110, 62, 24);
            Rock("Basalt tooth 4", -27, 3530, 21, 47);
            Rock("Basalt tooth 5", 24, 3700, 22, 52);
            Geyser(3880, 27, 2.9f);
            Routes(new[] { Point(0, 61, 153), Point(0, 57, 260), Point(19, 61, 505), Point(-19, 62, 708),
                Point(19, 57, 911), Point(-13, 47, 1180), Point(-17, 49, 1370), Point(0, 78, 1710),
                Point(0, 118, 2060), Point(0, 71, 2530), Point(-17, 51, 2775), Point(0, 47, 3200),
                Point(0, 61, 3580), Point(-18, 55, 3880), Point(0, 46, 4130), stage.TargetPosition },
                new[] { Point(0, 70, 1710), Point(0, 24, 2060), Point(0, 34, 2470) });
        }

        private void Megapolis()
        {
            Transform dock = Landmark("Cargo ship and gantry crane", 0, 450);
            Box("Cargo hull", dock, Point(0, 7, 0), Point(41, 15, 86), SurfaceId.Painted, true, stage.Structure);
            Box("Deck containers", dock, Point(0, 18, -14), Point(26, 9, 40), SurfaceId.CorrugatedSteel, true, new Color(0.78f, 0.88f, 0.95f));
            foreach (int side in new[] { -1, 1 })
            {
                Box("Crane frame", dock, Point(19 * side, 26, 0), Point(4, 47, 7), SurfaceId.DarkSteel, true);
                Box("Crane cross brace", dock, Point(17 * side, 29, 9), Point(3, 32, 3), SurfaceId.BrushedSteel, true)
                    .transform.localRotation = Quaternion.Euler(32, 0, 0);
            }
            Box("Crane beam", dock, Point(0, 51, 0), Point(45, 6, 10), SurfaceId.BrushedSteel, true);
            Box("Suspended orange container", dock, Point(0, 34, -4), Point(12, 7, 8), SurfaceId.Painted, true, Orange);
            Glow("Crane warning lamp", dock, Point(0, 55, -2), Point(4, 2, 3), Gold, 1.4f);

            int[] decks = { 1010, 2170, 3420, 4380, 5540, 6760 };
            for (int i = 0; i < decks.Length; i++)
            {
                Transform bridge = Gate("Bridge deck " + (i + 1), decks[i], 126, i == 5 ? 83 : 71, 24);
                if (i == 5)
                {
                    Box("Final bridge crown", bridge, Point(0, 111, 2), Point(142, 8, 13), SurfaceId.DarkSteel, true);
                    Glow("Final arch light", bridge, Point(0, 99, -12), Point(23, 2, 2), Gold, 1.35f);
                }
            }

            int[] quays = { 1520, 2670, 3710, 5140, 5950 };
            for (int i = 0; i < quays.Length; i++)
            foreach (int side in new[] { -1, 1 })
            {
                Transform district = Landmark(i == 1 ? "Downtown hero tower" : "Skyline cluster " + (i + 1), side * (i == 1 ? 54 : 103), quays[i]);
                float height = i == 1 ? 144 : i >= 3 ? 50 : 106;
                Box("Concrete quay", district, Point(0, 1, 0), Point(56, 9, 111), SurfaceId.Concrete, true, CityConcreteTint);
                Box("Glass tower", district, Point(0, height / 2, 0), Point(39, height, 35), SurfaceId.CityFacade, true);
                for (int band = 1; band < 5; band++)
                    Glow("Warm window ribbon", district, Point(0, height * band / 5, -17.6f), Point(37, 4, .5f), StageArt.WarmWindow, 1.15f);
            }

            Gate("Finance skybridge", 1610, 133, 67, 24);
            Transform skybridge = Gate("Downtown skybridge", 2670, 75, 57, 27);
            Glow("Downtown hanging cyan sign", skybridge, Point(0, 54, -13), Point(17, 3, 2), Cyan, 1.55f, true);

            CourseHazard airship = Hazard("Cargo airship", 5010, Point(-115, 79, 0), Point(115, 79, 0), 1.1f, 4);
            var balloon = art.Ringed("Pale blimp", airship.Body, Vector3.zero,
                new[] { new Vector2(-28, 0.5f), new Vector2(-16, 8), new Vector2(12, 10), new Vector2(26, .5f) }, 10,
                SurfaceId.Painted, 0, ArcadeArt.Ivory);
            balloon.transform.localRotation = Quaternion.Euler(0, 0, 90);
            balloon.AddComponent<MeshCollider>().sharedMesh = balloon.GetComponent<MeshFilter>().sharedMesh;
            Box("Airship gondola", airship.Body, Point(0, -9, 0), Point(17, 5, 8), SurfaceId.Painted, true, stage.Structure);
            Box("Orange tail", airship.Body, Point(-23, 0, 0), Point(7, 13, 6), SurfaceId.Painted, true, Orange);
            Glow("Tail lamp", airship.Body, Point(-25, 2, -3), Point(3, 3, 2), Gold, 1.4f);
            WarningLine(airship, Point(-89, 74, -10), Point(92, 74, -10));

            CourseHazard maglev = Hazard("Maglev train", 5540, Point(-141, 87, 0), Point(142, 87, 0), 2.1f, 2.1f);
            Box("Train car", maglev.Body, Vector3.zero, Point(50, 9, 9), SurfaceId.Painted, true, ArcadeArt.Ivory);
            Box("Orange driving cab", maglev.Body, Point(25, -1, 0), Point(8, 7, 8), SurfaceId.Painted, true, Orange);
            for (int i = 0; i < 4; i++)
                Glow("Train window", maglev.Body, Point(-16 + 10 * i, 1, -4.6f), Point(6, 3, .5f), Cyan, 1.35f);
            Glow("Train headlight", maglev.Body, Point(29.1f, 0, 0), Point(.5f, 4, 6), Gold, 1.6f);
            WarningLine(maglev, Point(-81, 90, -11), Point(113, 90, -11));

            Routes(new[] { Point(0, 34, 140), Point(0, 73, 450), Point(0, 43, 1010), Point(0, 48, 1610),
                Point(0, 44, 2170), Point(0, 34, 2670), Point(0, 48, 3420), Point(0, 49, 4380),
                Point(0, 45, 5010), Point(0, 48, 5540), Point(0, 53, 6240), Point(0, 40, 6760), stage.TargetPosition },
                new[] { Point(0, 42, 2860), Point(0, 63, 3420), Point(0, 90, 4420), Point(0, 55, 4920) });
        }

        private void Geyser(float z, float x, float offset)
        {
            CourseHazard hazard = Hazard("Lava geyser", z, Point(x, -17, 0), Point(x, 54, 0), offset, 2.1f);
            Transform ring = hazard.Warning.transform;
            for (int i = 0; i < 12; i++)
            {
                float angle = i * Mathf.PI / 6;
                Glow("Pressure ring dash", ring, Point(x + Mathf.Cos(angle) * 12, 1.5f, Mathf.Sin(angle) * 12),
                    Point(2.7f, .6f, 1.5f), Orange, 2.0f).transform.localRotation = Quaternion.Euler(0, -i * 30 - 90, 0);
            }

            GameObject plume = art.Ringed("Erupting lava plume", hazard.Body, Vector3.zero,
                new[] { new Vector2(-37, 7), new Vector2(-21, 9), new Vector2(3, 7), new Vector2(16, 2) },
                7, SurfaceId.LavaCrust, 23);
            plume.AddComponent<MeshCollider>().sharedMesh = plume.GetComponent<MeshFilter>().sharedMesh;
            for (int i = 0; i < 6; i++)
                Glow("Geyser ember", hazard.Body, Point(-4 + 1.75f * i, 15 + 1.6f * i, i % 2 * 3), Point(1, 2, 1), Gold, 1.6f);
        }

        private CourseHazard Hazard(string name, float z, Vector3 from, Vector3 to, float offset, float active)
        {
            Transform root = Landmark(name, 0, z);
            CourseHazard hazard = root.gameObject.AddComponent<CourseHazard>();
            hazard.Warning = art.Group("One-second warning", root);
            hazard.Body = art.Group("Moving obstacle", root).transform;
            hazard.Offset = offset;
            hazard.ActiveSeconds = active;
            hazard.From = from;
            hazard.To = to;
            hazard.ResetRun();
            return hazard;
        }

        private void WarningLine(CourseHazard hazard, Vector3 from, Vector3 to)
        {
            for (int i = 0; i < 12; i++)
            {
                GameObject dash = Glow("Warning dash", hazard.Warning.transform, Vector3.Lerp(from, to, i / 11f),
                    Point(1.45f, 1.45f, Vector3.Distance(from, to) / 19), Orange, 1.9f);
                dash.transform.localRotation = Quaternion.LookRotation(to - from, Vector3.forward);
            }
        }

        private void Routes(Vector3[] gold, Vector3[] risk)
        {
            world.GoldRoute = gold;
            world.RiskRoute = risk;
            Marks("Gold dotted route", gold, Gold, 20 + stage.Id * 12, false);
            Marks("Orange risk route", risk, Orange, 13 + stage.Id * 9, true);

            int key = risk.Length / 2;
            Transform core = art.Group("Bonus Cash Core", course, risk[key]).transform;
            core.localScale = Vector3.one * (stage.Id == 1 ? 2.9f : 1.5f + stage.Id * .6f);
            Glow("Orange diamond", core, Vector3.zero, Point(1, 1, 1), Orange, 1.35f).transform.localRotation = Quaternion.Euler(33, 29, 45);
            for (int i = 0; i < 8; i++)
            {
                float angle = i * Mathf.PI / 4;
                Glow("Gold core ring", core, Point(Mathf.Cos(angle) * 1.1f, Mathf.Sin(angle) * 1.1f, 0),
                    Point(.8f, .22f, .22f), Gold, 1.15f).transform.localRotation = Quaternion.Euler(0, 0, 90 + i * 45);
            }
            world.CashCore = core;
        }

        private void Marks(string name, Vector3[] route, Color color, float spacing, bool dash)
        {
            var points = new List<Vector3>();
            var triangles = new List<int>();
            float radius = .67f + .38f * stage.Id;
            for (int i = 1; i < route.Length; i++)
            {
                int count = Mathf.Max(1, Mathf.RoundToInt(Vector3.Distance(route[i - 1], route[i]) / spacing));
                for (int step = 0; step < count; step++)
                {
                    Vector3 p = Vector3.Lerp(route[i - 1], route[i], step / (float)count);
                    int offset = points.Count;
                    points.Add(p + Vector3.left * radius);
                    points.Add(p + Vector3.up * radius);
                    points.Add(p + Vector3.right * radius);
                    points.Add(p + Vector3.down * radius);
                    points.Add(p + Vector3.back * radius * (dash ? 4 : 1));
                    points.Add(p + Vector3.forward * radius * (dash ? 4 : 1));
                    foreach (int index in new[] { 0, 1, 2, 2, 3, 0, 0, 2, 1, 2, 0, 3, 0, 4, 2, 2, 5, 0, 0, 2, 4, 2, 0, 5 })
                        triangles.Add(offset + index);
                }
            }

            var guide = art.MeshObject(name, course, Vector3.zero, points.ToArray(), triangles.ToArray(), color);
            var renderer = guide.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { name = name, color = color };
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
        }

        private void Beacon()
        {
            Color color = stage.Id == 2 ? Cyan : Gold;
            float width = stage.Id == 0 ? 3.8f : 6.3f;
            float height = 45 + stage.Id * 14;
            Box("Target signal mast", world.Target, Point(0, 16, -5), Point(width, 32, width), SurfaceId.Painted, tint: stage.Structure);
            Glow("Target beacon lens", world.Target, Point(0, 35, -5), Point(width * 2.5f, width * 2.5f, width * 2.5f), color, 1.35f);
            Glow("Target beacon beam", world.Target, Point(0, 35 + height / 2, -5), Point(width * .65f, height, width * .65f), color, 1.25f);
            Glow("Target command windows", world.Target, Point(0, stage.Id == 0 ? 5 : 15, stage.Id == 0 ? -3.1f : -17.8f),
                Point(stage.Id == 0 ? 17 : 24, 2.5f, .7f), stage.Id == 0 ? Cyan : color, 1.2f);

            if (stage.Id == 1)
                for (int i = -3; i <= 3; i++)
                    Box("Fortress crenellation", world.Target, Point(i * 7, 17, -17), Point(4, 4, 4), SurfaceId.Painted, tint: stage.TerrainAccent);
            if (stage.Id == 3)
                Box("Citadel stepped crown", world.Target, Point(0, 18, 0), Point(35, 6, 31), SurfaceId.Painted, tint: stage.TerrainAccent);
        }

        private void Buoy(float x, float z)
        {
            Transform buoy = Landmark("Amber guide buoy", x, z);
            Box("Ice float", buoy, Point(0, 1, 0), Point(10, 2, 9), SurfaceId.Snow);
            Box("White signal pole", buoy, Point(0, 5, 0), Point(.8f, 9, .8f), SurfaceId.Painted, tint: ArcadeArt.Ivory);
            Glow("Amber guide lamp", buoy, Point(0, 10, 0), Point(2.8f, 2.8f, 2.8f), Gold, 1.45f);
        }

        private void Wreck(string name, float x, float z, float height, bool mast)
        {
            Transform wreck = Landmark(name, x, z);
            Color hullTint = stage.Id == 1 ? new Color(0.5f, 0.56f, 0.64f) : new Color(0.92f, 0.86f, 0.8f);
            var body = art.Ringed("Wreck hull", wreck, Point(0, 4, 0),
                new[] { new Vector2(-25, .5f), new Vector2(-16, 6), new Vector2(12, 7), new Vector2(24, 1.5f) }, 7,
                SurfaceId.Timber, 0, hullTint);
            body.transform.localRotation = Quaternion.Euler(81, 16, 16);
            body.AddComponent<MeshCollider>().sharedMesh = body.GetComponent<MeshFilter>().sharedMesh;
            Box("Broken deck cabin", wreck, Point(0, height * .58f, -7), Point(11, height, 12), SurfaceId.Painted, true, stage.TerrainAccent);
            if (!mast) return;
            Box("Tall mast", wreck, Point(0, height + 6, 0), Point(2, 26, 2), SurfaceId.Timber, true, new Color(0.5f, 0.44f, 0.38f))
                .transform.localRotation = Quaternion.Euler(0, 0, -11);
            Box("Ragged sail", wreck, Point(4, height + 10, 0), Point(7, 9, .6f), SurfaceId.Painted, true, ArcadeArt.Ivory)
                .transform.localRotation = Quaternion.Euler(0, 25, 12);
            Glow("Mast warning lamp", wreck, Point(2.5f, height + 18, 0), Point(3, 2, 2), Gold, 1.4f);
        }

        private Transform Gate(string name, float z, float width, float clearance, float depth)
        {
            Transform gate = Landmark(name, 0, z);
            SurfaceId stone = GateStoneSurface;
            Color? stoneTint = stage.Id == 3 ? CityConcreteTint : (Color?)null;
            SurfaceId edgeSurface = stage.Id switch
            {
                1 => SurfaceId.Snow,
                3 => SurfaceId.Painted,
                2 => SurfaceId.Painted,
                _ => SurfaceId.Sand
            };
            Color? edgeTint = stage.Id >= 2 ? stage.TerrainAccent : (Color?)null;
            foreach (int side in new[] { -1, 1 })
            {
                float x = (width / 2 + depth * .31f) * side;
                Box("Solid gate pier", gate, Point(x, clearance / 2, 0), Point(depth * .62f, clearance, depth), stone, true, stoneTint);
                Box("Lit pier edge", gate, Point(x - side * depth * .2f, clearance / 2, -depth * .501f),
                    Point(depth * .09f, clearance * .89f, .65f), edgeSurface, tint: edgeTint);
            }

            bool curved = stage.Id != 3 && !name.StartsWith("Volcanic Plug", System.StringComparison.Ordinal);
            if (curved) ArchSpan(gate, width, clearance, depth, stone);
            else Box("Overhead span", gate, Point(0, clearance + 5, 0), Point(width + depth * .8f, 10, depth),
                stage.Id == 3 ? SurfaceId.DarkSteel : stone, true, stoneTint);
            int panels = stage.Id == 3 ? 6 : 4;
            for (int i = 0; i < panels; i++)
            {
                float along = Mathf.Lerp(-.41f, .41f, i / (float)(panels - 1));
                float rise = curved ? width * .15f * Mathf.Sqrt(1 - 4 * along * along) : 0;
                Vector3 pos = Point(along * width, clearance + rise + 2, -depth * .51f);
                Vector3 size = Point(width * .10f, 2.1f, .75f);
                if (stage.Id == 3)
                    Glow("Span edge and warning trim", gate, pos, size, i % 2 == 0 ? Cyan : Gold, 1.2f);
                else
                    Box("Span edge and warning trim", gate, pos, size, SurfaceId.Painted, tint: stage.TerrainAccent);
            }
            return gate;
        }

        private void ArchSpan(Transform gate, float width, float clearance, float depth, SurfaceId surface)
        {
            const int facets = 9;
            var points = new Vector3[(facets + 1) * 4];
            var triangles = new List<int>(facets * 24 + 12);
            float rise = width * .15f;
            for (int i = 0; i <= facets; i++)
            {
                float angle = i * Mathf.PI / facets;
                float x = Mathf.Cos(angle);
                float y = Mathf.Sin(angle);
                int offset = i * 4;
                points[offset] = Point(x * width / 2, clearance + y * rise, -depth / 2);
                points[offset + 1] = Point(x * (width / 2 + depth * .62f), clearance + y * (rise + 9), -depth / 2);
                points[offset + 2] = Point(points[offset + 1].x, points[offset + 1].y, depth / 2);
                points[offset + 3] = Point(points[offset].x, points[offset].y, depth / 2);
                if (i == 0) continue;
                for (int side = 0; side < 4; side++)
                {
                    int next = (side + 1) % 4;
                    Quad(offset - 4 + side, offset + side, offset + next, offset - 4 + next);
                }
            }

            Quad(0, 1, 2, 3);
            int last = facets * 4;
            Quad(last + 3, last + 2, last + 1, last);
            var span = art.MeshObject("Faceted overhead arch", gate, Vector3.zero, points, triangles.ToArray(), surface);
            span.AddComponent<MeshCollider>().sharedMesh = span.GetComponent<MeshFilter>().sharedMesh;

            void Quad(int a, int b, int c, int d)
            {
                triangles.Add(a); triangles.Add(b); triangles.Add(c);
                triangles.Add(a); triangles.Add(c); triangles.Add(d);
            }
        }

        private void Rock(string name, float x, float z, float radius, float height, Transform parent = null)
        {
            Transform group = art.Group(name, parent ?? course, Point(x, 0, parent == null ? z : 0)).transform;
            Vector2[] rings = { new(-3, radius), new(height * .25f, radius * .94f),
                new(height * .70f, radius * .64f), new(height * .91f, radius * .42f), new(height, radius * .19f) };
            var rock = art.Ringed("Faceted obstacle", group, Vector3.zero, rings, 7, RockSurface, (int)z);
            rock.AddComponent<MeshCollider>().sharedMesh = rock.GetComponent<MeshFilter>().sharedMesh;
            art.Ringed("Lit crown", group, Vector3.zero,
                new[] { new Vector2(height * .91f, radius * .43f), new Vector2(height + .24f, radius * .20f) },
                7, RockCrownSurface, (int)z);
        }

        private Transform Landmark(string name, float x, float z) => art.Group(name, course, Point(x, 0, z)).transform;

        private GameObject Box(string name, Transform group, Vector3 pos, Vector3 size, Color paint, bool solid = false) =>
            art.Box(name, group, pos, size, paint, solid);

        private GameObject Box(string name, Transform group, Vector3 pos, Vector3 size, SurfaceId surface, bool solid = false, Color? tint = null) =>
            art.Box(name, group, pos, size, surface, solid, tint);

        private GameObject Glow(string name, Transform group, Vector3 pos, Vector3 size, Color color, float strength = 1.2f, bool solid = false) =>
            art.EmissiveBox(name, group, pos, size, color, strength, solid);

        private static Vector3 Point(float x, float y, float z) => new Vector3(x, y, z);
    }
}
