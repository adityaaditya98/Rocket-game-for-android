using UnityEngine;

namespace RocketGame
{
    public static class StageArt
    {
        public static readonly Color32 WarmWindow = new Color32(255, 168, 82, 255);
        public static readonly Color32 CoolWindow = new Color32(154, 246, 255, 255);
        public static readonly Color32 HazardOrange = new Color32(255, 119, 54, 255);
        public static readonly Color32 RewardGold = new Color32(255, 209, 102, 255);

        public static (Color Horizon, Color Zenith) SkyGradient(int stage) => stage switch
        {
            1 => (new Color32(189, 216, 225, 255), new Color32(70, 116, 157, 255)),
            2 => (new Color32(193, 132, 111, 255), new Color32(61, 51, 77, 255)),
            3 => (new Color32(190, 145, 163, 255), new Color32(38, 52, 100, 255)),
            _ => (new Color32(237, 195, 155, 255), new Color32(60, 129, 171, 255))
        };

        public static Color SurfaceColor(int stage, Color water) => stage switch
        {
            1 => new Color32(41, 89, 116, 255),
            2 => new Color32(112, 48, 42, 255),
            3 => new Color32(31, 61, 98, 255),
            _ => water
        };

        private static SurfaceId CliffSurface(int stage) => stage switch
        {
            1 => SurfaceId.Ice,
            2 => SurfaceId.Basalt,
            _ => SurfaceId.Sandstone
        };

        private static Color ApronTint(int stage) => stage switch
        {
            1 => new Color(0.78f, 0.86f, 0.94f),
            2 => new Color(0.72f, 0.63f, 0.6f),
            3 => new Color(0.8f, 0.86f, 0.93f),
            _ => new Color(0.96f, 0.84f, 0.7f)
        };

        public static StageWorld Populate(StageDefinition stage, Transform root, Shader shader)
        {
            var art = new ArcadeArt(shader);
            var world = root.gameObject.AddComponent<StageWorld>();
            world.Details = art.Group("Detail props", root).transform;
            var random = new System.Random(157 + stage.Id);
            float length = stage.Distance + 1000;
            art.Box(stage.Id == 2 ? "Lava basin" : "Open water", root, new Vector3(0, -6, stage.Distance * 0.54f),
                new Vector3(1800, 12, length), stage.Water, true);
            art.Box("Launch apron", root, stage.LaunchPosition + new Vector3(0, -4.4f, -27),
                new Vector3(82, 4, 108), SurfaceId.Concrete, true, ApronTint(stage.Id));
            for (int i = 0; i < 6; i++)
                art.Box("Painted apron stripe", world.Details, stage.LaunchPosition + new Vector3(36 - i * 14, -2.37f, 10),
                    new Vector3(7, 0.04f, 0.34f), SurfaceId.Painted, tint: ArcadeArt.Amber);

            int segments = Mathf.CeilToInt(stage.Distance / 250f);
            for (int i = -1; i <= segments; i++)
            {
                float z = i * 250 + Range(-26, 26);
                if (stage.Id == 3)
                {
                    City(-126, z, i);
                    City(150, z + 30, i + 6);
                }
                else
                {
                    Cliff(-116 - Range(0, 23), z, Range(56, 82), Range(30, 90));
                    bool secondWall = stage.Id == 2 || i % 3 == 0;
                    if (secondWall) Cliff((stage.Id == 2 ? 114 : 187) + Range(0, 24), z + 18, Range(45, 72), Range(19, 73));
                }
                if (i % 2 == 0)
                {
                    // Consume the same random values so every later obstacle keeps its original geometry.
                    random.NextDouble();
                    random.NextDouble();
                    random.NextDouble();
                }
            }
            for (int i = 0; i < 4; i++)
            {
                float x = -44 - i * 8;
                Tower(x, 14 + i * 13);
            }

            BuildLaunchShelter();

            world.Target = art.Group("Primary target", root, stage.TargetPosition).transform;
            if (stage.Id == 0) Ship(world.Target);
            else Fortress(world.Target);
            var hitbox = world.Target.gameObject.AddComponent<BoxCollider>();
            hitbox.size = stage.Id == 0 ? new Vector3(34, 29, 57) : new Vector3(70, 42, 51);
            world.Debris = art.Group("Destruction fragments", root, stage.TargetPosition).transform;
            for (int i = 0; i < 10; i++)
            {
                var part = art.Box("Broken structure", world.Debris, new Vector3(Range(-24, 24), Range(-13, 0), Range(-17, 17)),
                    new Vector3(Range(3, 8), Range(2, 5), Range(3, 9)), SurfaceId.Painted, tint: stage.Structure);
                part.transform.localRotation = Quaternion.Euler(Range(0, 80), Range(0, 360), Range(0, 80));
            }
            world.Debris.gameObject.SetActive(false);
            HardCutCourse.Build(stage, world, art);
            ApplyPresentation(stage, world, shader);

            foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>(true))
                renderer.gameObject.isStatic = renderer.transform != world.Target &&
                    !renderer.transform.IsChildOf(world.Target) && !renderer.transform.IsChildOf(world.Debris) &&
                    renderer.GetComponentInParent<CourseHazard>(true) == null &&
                    (world.CashCore == null || !renderer.transform.IsChildOf(world.CashCore));

            return world;

            float Range(float low, float high) => low + (float)random.NextDouble() * (high - low);

            void Cliff(float x, float z, float radius, float height)
            {
                var rings = new[] { new Vector2(-6, radius * 1.06f), new Vector2(height * 0.26f, radius),
                    new Vector2(height * 0.64f, radius * 0.89f), new Vector2(height * 0.89f, radius * 0.72f),
                    new Vector2(height, radius * 0.61f) };
                string name = stage.Id == 1 ? "Ice formation" : "Faceted cliff";
                Transform lodRoot = art.Group(name, root, new Vector3(x, 0, z)).transform;
                // Consume the same random values as before so obstacle/backdrop layout stays identical.
                Color color = Color.Lerp(stage.Terrain, stage.TerrainAccent, Range(0, .68f));
                int shapeSeed = random.Next(1, int.MaxValue);
                SurfaceId surface = CliffSurface(stage.Id);
                var rock = art.Ringed(name + " near", lodRoot, Vector3.zero, rings, 8, surface, shapeSeed);
                if (radius < 22) return;
                var distantRock = art.Ringed(name + " far", lodRoot, Vector3.zero,
                    new[] { rings[0], rings[2], rings[4] }, 5, surface, shapeSeed);
                var lod = lodRoot.gameObject.AddComponent<LODGroup>();
                lod.SetLODs(new[]
                {
                    new LOD(.18f, new Renderer[] { rock.GetComponent<Renderer>() }),
                    new LOD(.012f, new Renderer[] { distantRock.GetComponent<Renderer>() })
                });
                lod.RecalculateBounds();
            }

            void BuildLaunchShelter()
            {
                var site = stage.LaunchPosition + new Vector3(-27, 0, 22);
                Color roof = Color.Lerp(stage.Structure, Color.black, .16f);
                art.Box("Launch operations", root, site, new Vector3(18, 7, 13), SurfaceId.Painted, true, stage.TerrainAccent);
                art.Box("Roof overhang", world.Details, site + Vector3.up * 4, new Vector3(19, 1.07f, 14), SurfaceId.Painted, tint: roof);
                art.Box("Hangar door", world.Details, site + new Vector3(0, -.78f, -6.54f), new Vector3(5, 4.4f, .10f),
                    SurfaceId.Painted, tint: roof);
                for (int window = -1; window <= 1; window += 2)
                    art.EmissiveBox("Operations window", world.Details, site + new Vector3(window * 5.7f, .32f, -6.56f),
                        new Vector3(4.1f, 1.55f, .09f), WarmWindow, 1.05f);

                Vector3 basePoint = site + new Vector3(-8, 3, -13);
                art.Box("Radar pedestal", root, basePoint, new Vector3(3.5f, 9.6f, 3.5f), SurfaceId.DarkSteel, true);
                var dish = art.Group("Radar swivel", world.Details, basePoint + Vector3.up * 5.8f);
                dish.transform.localRotation = Quaternion.Euler(42, -36, 13);
                const int sectors = 12;
                var vertices = new Vector3[sectors * 2 + 1];
                var indices = new int[sectors * 9];
                for (int i = 0; i < sectors; i++)
                {
                    float angle = i * Mathf.PI * 2f / sectors;
                    Vector3 ray = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle));
                    vertices[1 + i] = ray * 2.75f + Vector3.up * .42f;
                    vertices[1 + sectors + i] = ray * 5.9f + Vector3.up * 1.9f;
                    int next = (i + 1) % sectors;
                    int a = 1 + i, b = 1 + next, c = 1 + sectors + i, d = 1 + sectors + next;
                    int triangle = i * 9;
                    indices[triangle] = 0; indices[triangle + 1] = b; indices[triangle + 2] = a;
                    indices[triangle + 3] = a; indices[triangle + 4] = d; indices[triangle + 5] = c;
                    indices[triangle + 6] = a; indices[triangle + 7] = b; indices[triangle + 8] = d;
                }
                art.MeshObject("Faceted radar dish", dish.transform, Vector3.zero, vertices, indices, SurfaceId.BrushedSteel);
                art.Box("Dish receiver", dish.transform, Vector3.up * 1.5f, new Vector3(.34f, 3, .34f), SurfaceId.Gunmetal);
            }

            void Tower(float x, float z)
            {
                var position = new Vector3(x, stage.LaunchPosition.y, z);
                for (int column = 0; column < 4; column++)
                {
                    float dx = column < 2 ? -2 : 2;
                    float dz = column % 2 == 0 ? -2 : 2;
                    art.Box("Tower column", world.Details, position + new Vector3(dx, 3, dz), new Vector3(0.45f, 11, 0.45f),
                        SurfaceId.Painted, tint: stage.Structure);
                }
                art.Box("Lookout cabin", root, position + Vector3.up * 9, new Vector3(5.2f, 2.5f, 5.2f), SurfaceId.Painted, true, stage.Structure);
                art.Box("Lookout roof", world.Details, position + Vector3.up * 10.5f, new Vector3(6.4f, 0.54f, 6.4f),
                    SurfaceId.Painted, tint: stage.TerrainAccent);
            }

            void City(float x, float z, int seed)
            {
                art.Box("Offshore quay", root, new Vector3(x, 0, z), new Vector3(99, 13, 104), SurfaceId.Concrete,
                    tint: new Color(0.76f, 0.84f, 0.92f));
                for (int building = 0; building < 4; building++)
                {
                    float height = 20 + Mathf.Abs(Mathf.Sin(seed * 4.1f + building)) * 75;
                    Vector3 center = new Vector3(x + (building % 2 == 0 ? -20 : 20), height * 0.5f, z + (building < 2 ? -23 : 22));
                    art.Box("Skyline building", root, center, new Vector3(23, height, 22), SurfaceId.CityFacade);
                    for (int band = 1; band < 4; band++)
                        art.EmissiveBox("Window ribbon", world.Details, center + new Vector3(0, height * (band * 0.18f - 0.35f), -11),
                            new Vector3(22, 1.1f, .18f), WarmWindow, 1.05f);
                }
            }

            void Ship(Transform target)
            {
                var hull = art.Ringed("Command ship hull", target, Vector3.down * 12,
                    new[] { new Vector2(-31, 0.7f), new Vector2(-22, 13), new Vector2(16, 15), new Vector2(30, 0.4f) }, 10,
                    SurfaceId.Painted, 0, ArcadeArt.Teal);
                hull.transform.localRotation = Quaternion.Euler(90, 0, 0);
                hull.transform.localScale = new Vector3(1, 1, 0.45f);
                art.Box("Main deck", target, Vector3.down * 7, new Vector3(25, 3, 42), SurfaceId.Painted, tint: stage.Structure);
                art.Box("Bridge", target, new Vector3(0, 1, 5), new Vector3(20, 11, 15), SurfaceId.Painted, tint: stage.Structure);
                art.EmissiveBox("Bridge windows", target, new Vector3(0, 5, -3), new Vector3(16, 2.5f, 0.5f), stage.Sky, 1.15f);
                art.Box("Communications mast", target, new Vector3(0, 13, 5), new Vector3(0.8f, 17, 0.8f), SurfaceId.Painted, tint: ArcadeArt.Teal);
                art.Box("Mast crossbar", target, new Vector3(0, 16, 5), new Vector3(7, 0.55f, 0.6f), SurfaceId.Painted, tint: ArcadeArt.Teal);
            }

            void Fortress(Transform target)
            {
                art.Box("Fortress plinth", target, Vector3.down * 12, new Vector3(70, 12, 53), SurfaceId.Concrete,
                    tint: stage.Id == 1 ? new Color(0.78f, 0.86f, 0.94f) : new Color(0.86f, 0.82f, 0.8f));
                art.Box("Command hall", target, Vector3.up, new Vector3(45, 27, 34), SurfaceId.Painted, tint: stage.Structure);
                foreach (int side in new[] { -1, 1 })
                {
                    art.Box("Armored bastion", target, new Vector3(side * 29, 4, 0), new Vector3(16, 33, 42), SurfaceId.Painted, tint: stage.Structure);
                    art.Box("Bastion crown", target, new Vector3(side * 29, 21, 0), new Vector3(18, 5, 43), SurfaceId.Painted, tint: stage.TerrainAccent);
                }
                art.EmissiveBox("Command beacon", target, new Vector3(0, 17, -17.5f), new Vector3(19, 2.3f, 0.8f), ArcadeArt.Amber, 1.2f);
            }
        }

        // Update shipped scenes in place so authored obstacle and target geometry survives art regeneration.
        public static void ApplyPresentation(StageDefinition stage, StageWorld world, Shader shader)
        {
            var art = new ArcadeArt(shader);
            Transform root = world.transform;
            Transform water = root.Find(stage.Id == 2 ? "Lava basin" : "Open water");
            Shader waterShader = Shader.Find("Rocket Game/Arcade Water");
            if (waterShader != null && water != null)
            {
                Material waves = CreateWaterMaterial(stage, waterShader);
                water.GetComponent<Renderer>().sharedMaterial = waves;
            }
            foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (renderer.gameObject.name == "Water glint")
                {
                    renderer.enabled = false;
                    continue;
                }
            }

            if (stage.Id == 0)
            {
                if (root.Find("Sandstone survey arch") == null) SurveyArch();
                if (root.Find(HardCutCourse.RootName) == null) EnsureStageZeroObstacles();
                return;
            }
            if (world.Details.Find("Campaign landmarks") != null) return;
            Transform details = art.Group("Campaign landmarks", world.Details).transform;
            switch (stage.Id)
            {
                case 1: HarborBeacons(); break;
                case 2: BasaltColumns(); break;
                case 3: DuskSpire(); break;
            }

            void EnsureStageZeroObstacles()
            {
                if (root.Find("Sea stack S1") != null) return;

                SeaStack("Sea stack S1", -18, 290, 12, 22, 21, stage.Terrain);
                SeaStack("Sea stack S2", 24, 352, 13, 28, 34, stage.TerrainAccent);
                SeaStack("Sea stack S3", -22, 412, 11, 25, 53, stage.Terrain, .62f);

                var gate = art.Group("Sandstone arch gate", root, new Vector3(0, 0, 600)).transform;
                foreach (int side in new[] { -1, 1 })
                {
                    var pier = art.Group(side < 0 ? "Left pier" : "Right pier", gate, Vector3.right * (side * 20.5f)).transform;
                    // Shift the 9 m footprint outward so the inner faces leave 33 m clear.
                    var stone = art.Ringed("Weathered sandstone", pier, Vector3.right * (side * .5f),
                        new[] { new Vector2(-2, 1), new Vector2(3, 1), new Vector2(14, .9f),
                            new Vector2(24, .78f), new Vector2(26, .82f) }, 8, SurfaceId.Sandstone);
                    MakeSolid(stone, new Vector3(4.5f, 1, 7.5f));
                }

                var lintel = art.Ringed("Sandstone lintel", gate, Vector3.zero,
                    new[] { new Vector2(26, .96f), new Vector2(28, 1), new Vector2(32, .98f),
                        new Vector2(34, .88f) }, 8, SurfaceId.Sand);
                MakeSolid(lintel, new Vector3(25, 1, 7.5f));

                Shipwreck("Shipwreck W1", -8, 835, 26, 9, 8, 18, new Color32(156, 84, 54, 255));
                Shipwreck("Shipwreck W2", 20, 886, 20, 8, 7, -22, new Color32(196, 118, 74, 255));

                void SeaStack(string name, float x, float z, float radius, float height, int seed, Color color, float depth = 1f)
                {
                    var rock = art.Ringed(name, root, new Vector3(x, 0, z),
                        new[] { new Vector2(-3, radius * 1.03f), new Vector2(height * .22f, radius),
                            new Vector2(height * .57f, radius * .82f), new Vector2(height * .87f, radius * .65f),
                            new Vector2(height, radius * .52f) }, 8, SurfaceId.Sandstone, seed);
                    MakeSolid(rock, new Vector3(1, 1, depth));
                }

                void Shipwreck(string name, float x, float z, float length, float width, float height, float yaw, Color color)
                {
                    var hull = art.Ringed(name, root, new Vector3(x, 0, z),
                        new[] { new Vector2(-3, .72f), new Vector2(1, 1), new Vector2(height * .6f, .88f),
                            new Vector2(height, .55f) }, 8, SurfaceId.Timber);
                    hull.transform.localRotation = Quaternion.Euler(0, yaw, 0);
                    MakeSolid(hull, new Vector3(width * .5f, 1, length * .5f));
                }

                void MakeSolid(GameObject piece, Vector3 scale)
                {
                    piece.transform.localScale = scale;
                    piece.AddComponent<MeshCollider>().sharedMesh = piece.GetComponent<MeshFilter>().sharedMesh;
                    piece.isStatic = true;
                }
            }

            void SurveyArch()
            {
                // The landmark sits on the right bank and carries no colliders.
                Transform arch = art.Group("Sandstone survey arch", root, new Vector3(77, 0, 575)).transform;
                foreach (int side in new[] { -1, 1 })
                    art.Ringed("Weathered pier", arch, Vector3.right * (side * 13),
                        new[] { new Vector2(-2, 11), new Vector2(17, 8), new Vector2(32, 6),
                            new Vector2(42, 7) }, 6, SurfaceId.Sandstone, 79 + side);
                GameObject span = art.Ringed("Sandstone lintel", arch, Vector3.up * 41,
                    new[] { new Vector2(-20, 3.5f), new Vector2(-12, 7.2f), new Vector2(1, 6.2f),
                        new Vector2(13, 7.5f), new Vector2(21, 3.2f) }, 6, SurfaceId.Sand, 36);
                span.transform.localRotation = Quaternion.Euler(0, 0, -85);
                foreach (var renderer in arch.GetComponentsInChildren<MeshRenderer>())
                    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            void HarborBeacons()
            {
                Color deepBlue = new Color32(50, 90, 126, 255);
                Color lamp = new Color32(237, 162, 83, 255);
                foreach (Vector3 point in new[] { new Vector3(83, 0, 615), new Vector3(-103, 0, 1450) })
                {
                    Transform beacon = art.Group("Harbor channel beacon", details, point).transform;
                    art.Ringed("Layered pack ice", beacon, Vector3.zero,
                        new[] { new Vector2(-1, 16), new Vector2(2, 18), new Vector2(6, 12), new Vector2(8, 8) }, 6, SurfaceId.Snow, 18);
                    art.Ringed("Beacon shaft", beacon, Vector3.zero,
                        new[] { new Vector2(5, 3.5f), new Vector2(21, 2.5f), new Vector2(26, 2.4f) }, 6, SurfaceId.Painted, 0, deepBlue);
                    var lantern = art.Ringed("Amber lantern", beacon, Vector3.zero,
                        new[] { new Vector2(24, 3.5f), new Vector2(29, 3.5f), new Vector2(31, 1.2f) }, 6, lamp);
                    lantern.GetComponent<Renderer>().sharedMaterial = art.EmissiveFor(lamp, 1.5f);
                    DisableShadows(beacon);
                }
            }

            void BasaltColumns()
            {
                Transform columns = art.Group("Columnar basalt", details, new Vector3(80, 0, 710)).transform;
                for (int index = 0; index < 5; index++)
                {
                    float height = 16 + 8 * (index % 3);
                    art.Ringed("Basalt organ pipe", columns, new Vector3(index * 4, 0, index % 2 * 6),
                        new[] { new Vector2(-2, 5), new Vector2(height * .85f, 4), new Vector2(height, 3.5f) },
                        6, index % 2 == 0 ? SurfaceId.Basalt : SurfaceId.CharredRock);
                }
                DisableShadows(columns);
            }

            void DuskSpire()
            {
                Transform spire = art.Group("Dusk skyline spire", details, new Vector3(205, 0, 1160)).transform;
                Color stone = new Color32(54, 59, 94, 255);
                Color warm = new Color32(195, 150, 122, 255);
                art.Box("Stepped podium", spire, Vector3.up * 38, new Vector3(37, 76, 30), SurfaceId.Painted, tint: stone);
                art.Box("Upper tower", spire, Vector3.up * 93, new Vector3(24, 64, 21), SurfaceId.CityFacade);
                art.Box("Crown", spire, Vector3.up * 127, new Vector3(26, 5, 24), SurfaceId.Painted, tint: warm);
                art.Box("Spire antenna", spire, Vector3.up * 141, new Vector3(2, 25, 2), SurfaceId.DarkSteel);
                DisableShadows(spire);
            }

            static void DisableShadows(Transform details)
            {
                foreach (var renderer in details.GetComponentsInChildren<MeshRenderer>())
                    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
        }

        public static Material CreateWaterMaterial(StageDefinition stage, Shader shader)
        {
            Color surface = SurfaceColor(stage.Id, stage.Water);
            Color baseLinear = surface.linear;
            Texture2D normal = Resources.Load<Texture2D>("Surfaces/WaterNormal");
            var water = new Material(shader) { name = "Stage water", color = surface.linear };
            if (normal != null) water.SetTexture("_NormalMap", normal);
            water.SetFloat("_GlintFade", 1f);
            if (stage.Id == 2)
            {
                water.SetFloat("_Lava", 1f);
                water.SetColor("_BaseColor", new Color(0.055f, 0.022f, 0.018f, 1f));
                water.SetColor("_DeepColor", new Color(0.018f, 0.007f, 0.005f, 1f));
                water.SetColor("_FresnelColor", new Color(0.24f, 0.075f, 0.03f, 1f));
                water.SetColor("_CrestColor", new Color(0.9f, 0.3f, 0.07f, 1f));
                water.SetFloat("_NormalTiling", 0.03f);
                water.SetFloat("_NormalStrength", 0.85f);
                water.SetVector("_ScrollA", new Vector4(0.0035f, 0.0018f, 0, 0));
                water.SetVector("_ScrollB", new Vector4(-0.0026f, 0.0026f, 0, 0));
                water.SetFloat("_SpecPower", 70f);
                water.SetFloat("_SpecStrength", 0.4f);
                water.SetFloat("_CrestStrength", 0.22f);
                water.SetFloat("_WaveStrength", 0.22f);
                // Lava001_Emission is a dark crust with glowing fissures; Lava003 is too uniformly bright at basin scale.
                Texture2D emission = Resources.Load<Texture2D>("Surfaces/Lava001_Emission");
                if (emission != null) water.SetTexture("_EmissionMap", emission);
                water.SetFloat("_EmissionTiling", 0.0105f);
                water.SetFloat("_EmissionStrength", 1.75f);
                water.SetVector("_EmissionScroll", new Vector4(0.0032f, 0.0018f, 0, 0));
            }
            else
            {
                (Color horizon, Color zenith) = SkyGradient(stage.Id);
                Color deep = Color.Lerp(baseLinear, new Color(0.008f, 0.035f, 0.065f, 1f), stage.Id == 1 ? 0.45f : 0.55f);
                Color fresnel = Color.Lerp(horizon, zenith, 0.4f).linear * 0.75f;
                Color crest = Color.Lerp(Color.white, horizon, 0.25f).linear * 1.25f;
                water.SetColor("_BaseColor", baseLinear * 0.9f);
                water.SetColor("_DeepColor", deep);
                water.SetColor("_FresnelColor", fresnel);
                water.SetColor("_CrestColor", crest);
                water.SetFloat("_NormalTiling", stage.Id == 1 ? 0.055f : stage.Id == 3 ? 0.052f : 0.065f);
                water.SetFloat("_NormalStrength", stage.Id == 1 ? 0.95f : stage.Id == 3 ? 0.9f : 1.15f);
                water.SetVector("_ScrollA", new Vector4(0.012f, 0.005f, 0, 0));
                water.SetVector("_ScrollB", new Vector4(-0.008f, 0.009f, 0, 0));
                water.SetFloat("_SpecPower", 110f);
                water.SetFloat("_SpecStrength", 1.4f);
                water.SetFloat("_CrestStrength", 0.34f);
                water.SetFloat("_WaveStrength", stage.Id == 1 ? 0.16f : stage.Id == 3 ? 0.13f : 0.22f);
            }
            return water;
        }
    }
}
