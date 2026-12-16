using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace RocketGame.Tests
{
    /// <summary>Phase 2 contracts for the three remaining capital targets (Arctic Icebound Fortress, Volcanic
    /// Magma Stronghold, Megapolis Offshore Command Citadel), their authored destruction debris, integrated
    /// target beacons, stage overlay presenter wiring and the runtime presenter hitbox/Low-quality/victory contract.</summary>
    public sealed class Phase2HardwareTests
    {
        private sealed class StageSpec
        {
            public string Stage;
            public string Title;
            public string TargetModel;
            public string DebrisModel;
            public string TargetRootName;
            public string DebrisRootName;
            public string ConfigPath;
            public string LegacyEnvPrefabPath;
            public string TargetPrefabPath;
            public string DebrisPrefabPath;
            public string BeaconMaterial;
            public string BeaconColor;
            public string ForbiddenMaterial;
            public string LegacyBeaconMarker;
        }

        private static readonly Dictionary<string, StageSpec> Specs = new Dictionary<string, StageSpec>
        {
            ["Arctic"] = new StageSpec
            {
                Stage = "Arctic", Title = "Arctic", TargetModel = "IceboundFortress", DebrisModel = "IceboundFortressDebris",
                TargetRootName = "IceboundFortress_Hardware", DebrisRootName = "IceboundFortressDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
                LegacyEnvPrefabPath = "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Arctic/Prefabs/Targets/IceboundFortress.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Arctic/Prefabs/Targets/IceboundFortressDebris.prefab",
                BeaconMaterial = "Emit_Gold", BeaconColor = "gold", ForbiddenMaterial = null, LegacyBeaconMarker = "Target beacon beam",
            },
            ["Volcanic"] = new StageSpec
            {
                Stage = "Volcanic", Title = "Volcanic", TargetModel = "MagmaStronghold", DebrisModel = "MagmaStrongholdDebris",
                TargetRootName = "MagmaStronghold_Hardware", DebrisRootName = "MagmaStrongholdDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                LegacyEnvPrefabPath = "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Targets/MagmaStronghold.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Volcanic/Prefabs/Targets/MagmaStrongholdDebris.prefab",
                BeaconMaterial = "Emit_CyanWhite", BeaconColor = "cyan-white", ForbiddenMaterial = "Emit_Gold", LegacyBeaconMarker = "Target beacon beam",
            },
            ["Megapolis"] = new StageSpec
            {
                Stage = "Megapolis", Title = "Megapolis", TargetModel = "OffshoreCommandCitadel", DebrisModel = "OffshoreCommandCitadelDebris",
                TargetRootName = "OffshoreCommandCitadel_Hardware", DebrisRootName = "OffshoreCommandCitadelDebris_Hardware",
                ConfigPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                LegacyEnvPrefabPath = "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
                TargetPrefabPath = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Targets/OffshoreCommandCitadel.prefab",
                DebrisPrefabPath = "Assets/Game/Content/Hardware/Megapolis/Prefabs/Targets/OffshoreCommandCitadelDebris.prefab",
                BeaconMaterial = "Emit_Gold", BeaconColor = "gold", ForbiddenMaterial = null, LegacyBeaconMarker = "Target beacon beam",
            },
        };

        private static readonly Dictionary<string, HashSet<string>> AllowedByStage = new Dictionary<string, HashSet<string>>
        {
            ["Arctic"] = new HashSet<string>
            {
                "Arctic_Concrete", "Arctic_Armor", "Arctic_Steel", "Arctic_Ice", "Arctic_Glass",
                "Arctic_Emit_Warm", "Arctic_Emit_Cool", "Emit_Gold",
            },
            ["Volcanic"] = new HashSet<string>
            {
                "Volcanic_Basalt", "Volcanic_Concrete", "Volcanic_Armor", "Volcanic_Steel", "Volcanic_Copper",
                "Volcanic_Glass", "Volcanic_Emit_Ember", "Emit_CyanWhite",
            },
            ["Megapolis"] = new HashSet<string>
            {
                "Megapolis_Concrete", "Megapolis_Armor", "Megapolis_DeckSteel", "Megapolis_DarkSteel",
                "Megapolis_Glass", "Megapolis_Emit_Warm", "Megapolis_Emit_Cool", "Emit_Gold",
            },
        };

        private static Bounds BoundsOf(GameObject obj)
        {
            Renderer[] rs = obj.GetComponentsInChildren<Renderer>(true);
            Assert.That(rs.Length, Is.GreaterThan(0), obj.name + " has no renderers");
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        private static int TrianglesOf(Renderer r)
        {
            MeshFilter mf = r.GetComponent<MeshFilter>();
            Mesh m = mf != null ? mf.sharedMesh : null;
            if (m == null) return 0;
            int tris = 0;
            for (int s = 0; s < m.subMeshCount; s++) tris += (int)(m.GetIndexCount(s) / 3);
            return tris;
        }

        private static LOD[] LodsOf(GameObject inst)
        {
            LODGroup group = inst.GetComponentInChildren<LODGroup>(true);
            Assert.That(group, Is.Not.Null, inst.name + " missing LODGroup");
            LOD[] lods = group.GetLODs();
            Assert.That(lods.Length, Is.EqualTo(3), inst.name + " must have 3 authored LOD levels");
            foreach (LOD lod in lods) Assert.That(lod.renderers.Length, Is.GreaterThan(0), inst.name + " LOD has no renderers");
            return lods;
        }

        private static int[] LodTriangles(LOD[] lods) => lods.Select(l => l.renderers.Sum(TrianglesOf)).ToArray();
        private static int[] LodSlots(LOD[] lods) => lods.Select(l => l.renderers.Sum(r => r.sharedMaterials.Length)).ToArray();
        private static IEnumerable<Material> LodMaterials(LOD[] lods, int level) => lods[level].renderers.SelectMany(r => r.sharedMaterials);

        private static void AssertAuthoredStageMeshes(GameObject inst, string stage)
        {
            foreach (MeshFilter mf in inst.GetComponentsInChildren<MeshFilter>(true))
            {
                Assert.That(mf.sharedMesh, Is.Not.Null, inst.name + " has a missing mesh");
                string meshPath = AssetDatabase.GetAssetPath(mf.sharedMesh);
                Assert.That(meshPath, Does.StartWith($"Assets/Game/Content/Hardware/{stage}/Models/"), inst.name + " mesh is not an authored stage FBX: " + meshPath);
                Assert.That(mf.sharedMesh.name.Contains("UV Box"), Is.False, inst.name + " uses a legacy UV Box mesh");
                Assert.That(mf.sharedMesh.name.StartsWith("Generated_"), Is.False, inst.name + " uses a legacy generated mesh");
                Assert.That(mf.sharedMesh.name, Is.Not.EqualTo("Cube").And.Not.EqualTo("Sphere").And.Not.EqualTo("Capsule"), inst.name + " uses a built-in primitive");
            }
        }

        private static Bounds MaterialSubmeshBounds(Renderer[] renderers, string materialName, float minWorldY = float.NegativeInfinity, float maxWorldY = float.PositiveInfinity)
        {
            bool found = false;
            Bounds total = new Bounds();
            foreach (Renderer renderer in renderers)
            {
                MeshFilter mf = renderer.GetComponent<MeshFilter>();
                Mesh mesh = mf != null ? mf.sharedMesh : null;
                if (mesh == null) continue;
                Material[] mats = renderer.sharedMaterials;
                for (int sub = 0; sub < mesh.subMeshCount && sub < mats.Length; sub++)
                {
                    if (mats[sub] == null || mats[sub].name != materialName) continue;
                    int[] indices = mesh.GetIndices(sub);
                    Vector3[] verts = mesh.vertices;
                    for (int i = 0; i < indices.Length; i++)
                    {
                        Vector3 world = mf.transform.TransformPoint(verts[indices[i]]);
                        if (world.y < minWorldY || world.y > maxWorldY) continue;
                        if (!found) { total = new Bounds(world, Vector3.zero); found = true; }
                        else total.Encapsulate(world);
                    }
                }
            }
            Assert.That(found, Is.True, "No geometry uses beacon material " + materialName + " in the requested Y band [" + minWorldY + ", " + maxWorldY + "]");
            return total;
        }

        // Splits authored mesh vertices at the hitbox top: structural body (within the 70x42x51 hitbox envelope)
        // vs the authored beacon beam column that intentionally extends above the silhouette for final-approach readability.
        private static void VertexBoundsSplit(Renderer[] renderers, float splitY, out Bounds structure, out Bounds beam, out bool hasBeam)
        {
            bool hasStruct = false;
            hasBeam = false;
            structure = new Bounds();
            beam = new Bounds();
            foreach (Renderer renderer in renderers)
            {
                MeshFilter mf = renderer.GetComponent<MeshFilter>();
                Mesh mesh = mf != null ? mf.sharedMesh : null;
                if (mesh == null) continue;
                Vector3[] verts = mesh.vertices;
                for (int i = 0; i < verts.Length; i++)
                {
                    Vector3 world = mf.transform.TransformPoint(verts[i]);
                    if (world.y > splitY)
                    {
                        if (!hasBeam) { beam = new Bounds(world, Vector3.zero); hasBeam = true; }
                        else beam.Encapsulate(world);
                    }
                    else
                    {
                        if (!hasStruct) { structure = new Bounds(world, Vector3.zero); hasStruct = true; }
                        else structure.Encapsulate(world);
                    }
                }
            }
            Assert.That(hasStruct, Is.True, "No structural geometry found below hitbox split " + splitY);
        }

        // Mirrors the live-material emission rules in Tools/RealHardware/validate_hardware.py --gate 2.
        private static string GoldBeaconEmissionError(Color emission)
        {
            float peak = Mathf.Max(emission.r, Mathf.Max(emission.g, emission.b));
            if (peak <= 0.25f) return "beacon emission is black";
            if (!(emission.r > emission.g)) return "gold beacon must be warm (R > G)";
            if (!(emission.g > emission.b)) return "gold beacon must be amber-gold (G > B)";
            if (!(emission.r > emission.b * 2.5f)) return "gold beacon must not clip to white (R > 2.5 B)";
            if (peak > 4.0f) return "gold beacon emission must stay at peak <= 4.0";
            return null;
        }

        private static string CyanWhiteBeaconEmissionError(Color emission)
        {
            float peak = Mathf.Max(emission.r, Mathf.Max(emission.g, emission.b));
            if (peak <= 0.25f) return "beacon emission is black";
            // Gate 2 round-2 guard: R <= 0.5, G > 3R, B > 4R, B >= 0.85G, peak <= 2.0 rejects the round-1
            // white-clipping (0.96, 2.624, 3.2) emission while accepting the retuned (0.28, 1.295, 1.75).
            if (emission.r > 0.5f) return "cyan-white beacon red channel must stay low (R <= 0.5)";
            if (!(emission.g > emission.r * 3.0f)) return "cyan-white beacon must be strongly cool (G > 3.0 R)";
            if (!(emission.b > emission.r * 4.0f)) return "cyan-white beacon must be strongly cool (B > 4.0 R)";
            if (!(emission.b >= emission.g * 0.85f)) return "cyan-white beacon must stay cyan-white (B >= 0.85 G)";
            if (peak > 2.0f) return "cyan-white beacon emission must stay at peak <= 2.0 to avoid white clipping under Neutral tonemapping";
            return null;
        }

        private static void AssertBeaconMaterial(Material beacon, StageSpec spec)
        {
            Assert.That(beacon, Is.Not.Null, spec.Stage + " beacon material missing");
            Assert.That(beacon.HasProperty("_EmissionColor"), Is.True, spec.Stage + " beacon material must be emissive");
            Assert.That(beacon.IsKeywordEnabled("_EMISSION") || beacon.globalIlluminationFlags != MaterialGlobalIlluminationFlags.EmissiveIsBlack, Is.True,
                spec.Stage + " beacon material emission must be enabled");
            Color emission = beacon.GetColor("_EmissionColor");
            string error = spec.BeaconColor == "gold" ? GoldBeaconEmissionError(emission) : CyanWhiteBeaconEmissionError(emission);
            Assert.That(error, Is.Null, spec.Stage + " beacon emission (" + emission.r + ", " + emission.g + ", " + emission.b + ") " + error);
        }

        [Test]
        public void BeaconEmissionRulesRejectRound1WhiteClippingEmission()
        {
            // Gate 2 round-2 blocking finding: the actual round-1 Volcanic emission (0.96, 2.624, 3.2) rendered pure
            // white on device and must fail the tightened rule, while the shipped retuned material passes.
            Color round1Cyan = new Color(0.96f, 2.624f, 3.2f, 3.2f);
            Assert.That(CyanWhiteBeaconEmissionError(round1Cyan), Is.Not.Null, "Round-1 white-clipping Volcanic emission must be rejected");
            Assert.That(CyanWhiteBeaconEmissionError(new Color(2.6f, 2.62f, 3.2f, 3.2f)), Is.Not.Null, "Near-white cyan emission must be rejected");
            Assert.That(CyanWhiteBeaconEmissionError(new Color(0.6f, 1.9f, 1.95f, 1.95f)), Is.Not.Null, "High red channel must be rejected");
            Assert.That(CyanWhiteBeaconEmissionError(new Color(0.28f, 1.295f, 1.75f, 1.75f)), Is.Null, "Current tuned cyan-white emission must pass");
            Assert.That(GoldBeaconEmissionError(new Color(2.8f, 1.316f, 0.196f, 2.8f)), Is.Null, "Current gold emission must pass");
            Assert.That(GoldBeaconEmissionError(new Color(3.0f, 2.6f, 2.8f, 2.8f)), Is.Not.Null, "Near-white emission must be rejected for gold");
        }

        [TestCase("Arctic")]
        [TestCase("Volcanic")]
        [TestCase("Megapolis")]
        public void TargetPrefabsHaveAuthoredLodsBudgetsFitHitboxAndIntegratedBeacon(string stage)
        {
            StageSpec spec = Specs[stage];
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.TargetPrefabPath);
            Assert.That(prefab, Is.Not.Null, "Missing target prefab " + spec.TargetPrefabPath);
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                LOD[] lods = LodsOf(inst);
                Assert.That(inst.GetComponentsInChildren<Renderer>(true).Length, Is.EqualTo(3), inst.name + " should have exactly 3 LOD renderers");
                int[] tris = LodTriangles(lods);
                Assert.That(tris[0], Is.InRange(30000, 90000), inst.name + " LOD0 tris must be rich and within 90k budget");
                Assert.That(tris[1], Is.InRange(10000, 30000), inst.name + " LOD1 tris must be within 30k budget");
                Assert.That(tris[2], Is.InRange(3000, 8000), inst.name + " LOD2 tris must be within 8k budget");
                Assert.That(tris[0], Is.GreaterThan(tris[1]));
                Assert.That(tris[1], Is.GreaterThan(tris[2]));

                int[] slots = LodSlots(lods);
                for (int i = 0; i < slots.Length; i++) Assert.That(slots[i], Is.LessThanOrEqualTo(8), inst.name + " LOD" + i + " material slots exceed 8");
                for (int i = 0; i < 3; i++)
                {
                    foreach (Material m in LodMaterials(lods, i))
                    {
                        Assert.That(m, Is.Not.Null, inst.name + " LOD" + i + " has a null material slot");
                        Assert.That(AllowedByStage[stage].Contains(m.name), Is.True, inst.name + " LOD" + i + " has unmapped material " + m.name);
                    }
                }
                Assert.That(LodMaterials(lods, 0).Select(m => m.name).Distinct().Count(), Is.EqualTo(8), inst.name + " target should use the 8-slot stage palette");
                Material[] lod0Mats = LodMaterials(lods, 0).ToArray();
                Assert.That(lod0Mats.Any(m => m.name == spec.BeaconMaterial), Is.True, inst.name + " missing " + spec.BeaconColor + " beacon material " + spec.BeaconMaterial);
                if (spec.ForbiddenMaterial != null)
                    Assert.That(lod0Mats.Any(m => m.name == spec.ForbiddenMaterial), Is.False, inst.name + " must not use " + spec.ForbiddenMaterial + " (" + spec.BeaconColor + " beacon stage)");
                foreach (int level in new[] { 1, 2 })
                    Assert.That(LodMaterials(lods, level).Any(m => m.name == spec.BeaconMaterial), Is.True, inst.name + " LOD" + level + " lost the beacon material");
                AssertBeaconMaterial(lod0Mats.First(m => m.name == spec.BeaconMaterial), spec);

                Assert.That(lods[0].renderers.Any(r => r.shadowCastingMode != ShadowCastingMode.Off), Is.True, "LOD0 should cast shadows");
                Assert.That(lods[1].renderers.Any(r => r.shadowCastingMode != ShadowCastingMode.Off), Is.True, "LOD1 should cast shadows");
                Assert.That(lods[2].renderers.All(r => r.shadowCastingMode == ShadowCastingMode.Off), Is.True, "LOD2 must have shadows disabled (shadow_lod_max=1)");

                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty, inst.name + " hardware target must be collider-free");
                AssertAuthoredStageMeshes(inst, stage);

                Bounds b = BoundsOf(inst);
                Assert.That(b.min.x, Is.GreaterThanOrEqualTo(-35.05f), inst.name + " exceeds hitbox -X");
                Assert.That(b.max.x, Is.LessThanOrEqualTo(35.05f), inst.name + " exceeds hitbox +X");
                Assert.That(b.min.z, Is.GreaterThanOrEqualTo(-25.6f), inst.name + " exceeds hitbox -Z");
                Assert.That(b.max.z, Is.LessThanOrEqualTo(25.6f), inst.name + " exceeds hitbox +Z");
                Assert.That(b.min.y, Is.GreaterThanOrEqualTo(-21.05f), inst.name + " exceeds hitbox bottom");
                // Full prefab bounds now include the authored beacon beam column rising above the hitbox top.
                Assert.That(b.max.y, Is.InRange(34.5f, 37.5f), inst.name + " authored beacon beam must rise above the target silhouette (~36 m)");

                // Structural body (vertices within the 70x42x51 hitbox envelope) must still fill and fit the hitbox.
                VertexBoundsSplit(lods[0].renderers, 21.05f, out Bounds structure, out Bounds beam, out bool hasBeam);
                Assert.That(structure.min.x, Is.GreaterThanOrEqualTo(-35.05f), inst.name + " structure exceeds hitbox -X");
                Assert.That(structure.max.x, Is.LessThanOrEqualTo(35.05f), inst.name + " structure exceeds hitbox +X");
                Assert.That(structure.min.z, Is.GreaterThanOrEqualTo(-25.6f), inst.name + " structure exceeds hitbox -Z");
                Assert.That(structure.max.z, Is.LessThanOrEqualTo(25.6f), inst.name + " structure exceeds hitbox +Z");
                Assert.That(structure.min.y, Is.GreaterThanOrEqualTo(-21.05f), inst.name + " structure exceeds hitbox bottom");
                Assert.That(structure.max.y, Is.LessThanOrEqualTo(21.05f), inst.name + " structure exceeds hitbox top");
                Assert.That(structure.max.y, Is.GreaterThanOrEqualTo(19.5f), inst.name + " beacon/mast must reach near hitbox top (y=+21)");
                Assert.That(structure.size.x, Is.GreaterThanOrEqualTo(64f), inst.name + " must fill hitbox width (70 m)");
                Assert.That(structure.size.z, Is.GreaterThanOrEqualTo(46f), inst.name + " must fill hitbox length (51 m)");
                Assert.That(structure.size.y, Is.GreaterThanOrEqualTo(38f), inst.name + " must fill hitbox height (42 m)");
                Assert.That(Mathf.Abs(structure.center.x), Is.LessThan(2.0f));
                Assert.That(Mathf.Abs(structure.center.z), Is.LessThan(2.0f));

                // Authored beacon beam: a tapered emissive column above the hitbox top at the front-center roof axis.
                Assert.That(hasBeam, Is.True, inst.name + " missing authored beacon beam above the hitbox top");
                Assert.That(Mathf.Abs(beam.center.x), Is.LessThan(0.6f), inst.name + " beacon beam must sit on the centreline (X)");
                Assert.That(beam.center.z, Is.InRange(-6.6f, -3.4f), inst.name + " beacon beam must sit above the front roof lamp (z ~ -5)");
                // The beam base/collar overlaps the lamp just under the hitbox top (captured in structure.max.y ~20.9);
                // its next ring sits at ~24.2 m, so the above-hitbox beam segment starts there.
                Assert.That(structure.max.y, Is.InRange(20.4f, 21.05f), inst.name + " lamp/collar should reach the hitbox top");
                Assert.That(beam.min.y, Is.LessThanOrEqualTo(24.6f), inst.name + " beacon beam column must continue immediately above the lamp/hitbox top");
                Assert.That(beam.size.y, Is.GreaterThanOrEqualTo(11.0f), inst.name + " beacon beam column is too short");
                Assert.That(beam.max.y, Is.InRange(34.5f, 37.5f), inst.name + " beacon beam should top out near ~36 m local");
                Assert.That(beam.size.x, Is.InRange(0.6f, 2.6f), inst.name + " beacon beam width out of authored range");
                Assert.That(beam.size.z, Is.InRange(0.6f, 2.6f), inst.name + " beacon beam depth out of authored range");

                // Integrated beacon orientation: front-center roof, Blender +Y (approach front) -> Unity -Z around z=-5.
                Bounds beacon = MaterialSubmeshBounds(lods[0].renderers, spec.BeaconMaterial, float.NegativeInfinity, 21.05f);
                Assert.That(Mathf.Abs(beacon.center.x), Is.LessThan(0.6f), inst.name + " beacon must sit on the centreline (X)");
                Assert.That(beacon.center.z, Is.InRange(-6.6f, -3.4f), inst.name + " beacon must sit at the approach-facing front roof (Unity local z ~ -5)");
                Assert.That(beacon.max.y, Is.InRange(19.0f, 21.05f), inst.name + " beacon lamp should top out near the hitbox top");
                Assert.That(beacon.size.x, Is.LessThan(6.0f), inst.name + " beacon lamp/halo unexpectedly wide");
                Assert.That(beacon.size.z, Is.LessThan(6.0f), inst.name + " beacon lamp/halo unexpectedly deep");

                // The beam column uses the dedicated beacon material and survives LOD1/LOD2 decimation (BeaconKeep protection).
                for (int level = 0; level < 3; level++)
                {
                    Bounds lodBeam = MaterialSubmeshBounds(lods[level].renderers, spec.BeaconMaterial, 21.05f, float.PositiveInfinity);
                    Assert.That(Mathf.Abs(lodBeam.center.x), Is.LessThan(0.6f), inst.name + " LOD" + level + " beam off-centre");
                    Assert.That(lodBeam.center.z, Is.InRange(-6.6f, -3.4f), inst.name + " LOD" + level + " beam not above front roof beacon");
                    Assert.That(lodBeam.max.y, Is.InRange(34.5f, 37.5f), inst.name + " LOD" + level + " lost the authored beacon beam");
                }
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [TestCase("Arctic")]
        [TestCase("Volcanic")]
        [TestCase("Megapolis")]
        public void DebrisPrefabsHaveThreeLodsShareAllowedMaterialsAndFitTargetVolume(string stage)
        {
            StageSpec spec = Specs[stage];
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.DebrisPrefabPath);
            Assert.That(prefab, Is.Not.Null, "Missing debris prefab " + spec.DebrisPrefabPath);
            GameObject inst = Object.Instantiate(prefab);
            try
            {
                LOD[] lods = LodsOf(inst);
                Assert.That(inst.GetComponentsInChildren<Renderer>(true).Length, Is.EqualTo(3), inst.name + " should have exactly 3 LOD renderers");
                int[] tris = LodTriangles(lods);
                Assert.That(tris[0], Is.InRange(400, 12000), inst.name + " debris should be low-tri authored chunks");
                Assert.That(tris[1], Is.LessThanOrEqualTo(30000));
                Assert.That(tris[2], Is.LessThanOrEqualTo(8000));
                Assert.That(tris[0], Is.GreaterThan(tris[1]));
                Assert.That(tris[1], Is.GreaterThan(tris[2]));
                int[] slots = LodSlots(lods);
                for (int i = 0; i < slots.Length; i++) Assert.That(slots[i], Is.LessThanOrEqualTo(8), inst.name + " LOD" + i + " material slots exceed 8");
                for (int i = 0; i < 3; i++)
                {
                    foreach (Material m in LodMaterials(lods, i))
                    {
                        Assert.That(m, Is.Not.Null);
                        Assert.That(AllowedByStage[stage].Contains(m.name), Is.True, inst.name + " LOD" + i + " has unmapped material " + m.name);
                    }
                }
                Assert.That(LodMaterials(lods, 0).Any(m => m.name == spec.BeaconMaterial), Is.True, inst.name + " debris should include a recognizable beacon lamp wreck");
                if (spec.ForbiddenMaterial != null)
                    Assert.That(LodMaterials(lods, 0).Any(m => m.name == spec.ForbiddenMaterial), Is.False, inst.name + " must not use " + spec.ForbiddenMaterial);
                Assert.That(lods[2].renderers.All(r => r.shadowCastingMode == ShadowCastingMode.Off), Is.True, "Debris LOD2 must have shadows disabled");
                Assert.That(inst.GetComponentsInChildren<Collider>(true), Is.Empty, "Debris prefab must be collider-free");
                AssertAuthoredStageMeshes(inst, stage);

                Bounds b = BoundsOf(inst);
                Assert.That(b.min.x, Is.GreaterThanOrEqualTo(-35.05f));
                Assert.That(b.max.x, Is.LessThanOrEqualTo(35.05f));
                Assert.That(b.min.z, Is.GreaterThanOrEqualTo(-25.6f));
                Assert.That(b.max.z, Is.LessThanOrEqualTo(25.6f));
                Assert.That(b.min.y, Is.GreaterThanOrEqualTo(-21.05f));
                Assert.That(b.max.y, Is.LessThanOrEqualTo(21.05f));
                Assert.That(b.size.x, Is.GreaterThanOrEqualTo(25f), inst.name + " debris should spread across the target footprint");
                Assert.That(b.size.z, Is.GreaterThanOrEqualTo(18f), inst.name + " debris should spread across the target depth");
                Assert.That(b.size.y, Is.GreaterThanOrEqualTo(6f), inst.name + " debris should show vertical wreck layering");
            }
            finally { Object.DestroyImmediate(inst); }
        }

        [TestCase("Arctic")]
        [TestCase("Volcanic")]
        [TestCase("Megapolis")]
        public void StageConfigWiresHardwareOverlayPresenterAndPreservesPhase1Catalog(string stage)
        {
            StageSpec spec = Specs[stage];
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(spec.ConfigPath);
            Assert.That(config, Is.Not.Null);
            Assert.That(config.RocketModels, Has.Length.EqualTo(4));
            Assert.That(config.RocketModels.All(x => x != null), Is.True, spec.Stage + " lost Phase 1 rocket catalog references");
            Assert.That(config.LauncherModels, Has.Length.EqualTo(4));
            Assert.That(config.LauncherModels.All(x => x != null), Is.True, spec.Stage + " lost Phase 1 launcher catalog references");
            Assert.That(config.EnvironmentHardware, Is.Not.Null, spec.Stage + " EnvironmentHardware overlay not wired");
            Assert.That(config.EnvironmentHardware.GetComponent<DesertHardwarePresenter>(), Is.Null,
                spec.Stage + " must not reuse the Desert hide-except-whitelist presenter");
            StageHardwarePresenter presenter = config.EnvironmentHardware.GetComponent<StageHardwarePresenter>();
            Assert.That(presenter, Is.Not.Null, spec.Stage + " overlay missing StageHardwarePresenter");
            GameObject targetPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.TargetPrefabPath);
            GameObject debrisPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.DebrisPrefabPath);
            Assert.That(presenter.targetPrefab, Is.EqualTo(targetPrefab), spec.Stage + " presenter targetPrefab mismatch");
            Assert.That(presenter.debrisPrefab, Is.EqualTo(debrisPrefab), spec.Stage + " presenter debrisPrefab mismatch");
            Assert.That(config.EnvironmentHardware.GetComponentsInChildren<Collider>(true), Is.Empty, "Overlay must be collider-free");
            // Phase 3 extends the per-stage overlay with authored landmark/environment/hazard hardware children,
            // while the Phase 2 presenter targetPrefab/debrisPrefab contract and collider-free overlay remain.
            Assert.That(config.EnvironmentHardware.GetComponentsInChildren<Renderer>(true).Length, Is.GreaterThan(0), "Phase 3 overlay must carry authored world hardware children");
            Assert.That(config.Id, Is.EqualTo(Specs[stage].Stage == "Arctic" ? 1 : Specs[stage].Stage == "Volcanic" ? 2 : 3));
            Assert.That(config.TargetHeight, Is.EqualTo(24f));
            Assert.That(config.Distance, Is.EqualTo(stage == "Arctic" ? 2500 : stage == "Volcanic" ? 4500 : 7000));
        }

        [Test]
        public void DesertOverlayPresenterAndConfigRemainUnchangedByPhase2()
        {
            StageDefinition desert = AssetDatabase.LoadAssetAtPath<StageDefinition>("Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset");
            Assert.That(desert, Is.Not.Null);
            Assert.That(desert.EnvironmentHardware, Is.Not.Null);
            Assert.That(desert.EnvironmentHardware.GetComponent<StageHardwarePresenter>(), Is.Null, "Desert must keep its approved DesertHardwarePresenter");
            var presenter = desert.EnvironmentHardware.GetComponent<DesertHardwarePresenter>();
            Assert.That(presenter, Is.Not.Null);
            Assert.That(presenter.targetPrefab, Is.Not.Null);
            Assert.That(presenter.debrisPrefab, Is.Not.Null);
            Assert.That(presenter.hardwareCore, Is.Not.Null);
            Assert.That(desert.EnvironmentHardware.GetComponentsInChildren<Transform>(true).Length, Is.GreaterThan(30));
            Assert.That(desert.EnvironmentHardware.GetComponentsInChildren<Collider>(true), Is.Empty);
        }

        [TestCase("Arctic")]
        [TestCase("Volcanic")]
        [TestCase("Megapolis")]
        public void StagePresenterReplacesOnlyLegacyTargetAndDebrisVisualsAndKeepsHitboxLowQualityAndVictoryContract(string stage)
        {
            StageSpec spec = Specs[stage];
            StageDefinition config = AssetDatabase.LoadAssetAtPath<StageDefinition>(spec.ConfigPath);
            GameObject legacyPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.LegacyEnvPrefabPath);
            Assert.That(legacyPrefab, Is.Not.Null, "Missing generated environment prefab " + spec.LegacyEnvPrefabPath);
            GameObject root = Object.Instantiate(legacyPrefab);
            try
            {
                StageWorld world = root.GetComponent<StageWorld>();
                Assert.That(world, Is.Not.Null, "Generated environment missing StageWorld");
                Assert.That(world.Target, Is.Not.Null);
                Assert.That(world.Debris, Is.Not.Null);
                Assert.That(world.Details, Is.Not.Null);
                world.Target.position = config.TargetPosition;
                world.Debris.position = config.TargetPosition;

                BoxCollider hitbox = world.Target.GetComponent<BoxCollider>();
                Assert.That(hitbox, Is.Not.Null, spec.Stage + " legacy target hitbox must stay on world.Target");
                Assert.That(hitbox.size, Is.EqualTo(new Vector3(70f, 42f, 51f)), spec.Stage + " target hitbox size changed");
                Assert.That(hitbox.enabled, Is.True);

                Renderer[] legacyTargetRenderers = world.Target.GetComponentsInChildren<Renderer>(true);
                Renderer[] legacyDebrisRenderers = world.Debris.GetComponentsInChildren<Renderer>(true);
                Assert.That(legacyTargetRenderers.Length, Is.GreaterThan(4), "Legacy fortress + beacon renderers expected under world.Target");
                Assert.That(legacyTargetRenderers.Any(r => r.gameObject.name == spec.LegacyBeaconMarker), Is.True, "Legacy beacon should live under world.Target");
                Assert.That(legacyDebrisRenderers.Length, Is.GreaterThan(0), "Legacy broken-structure debris expected under world.Debris");
                Assert.That(world.Debris.gameObject.activeSelf, Is.False, "Legacy debris group must start inactive (shown only on victory)");

                Renderer[] outside = world.GetComponentsInChildren<Renderer>(true)
                    .Where(r => !r.transform.IsChildOf(world.Target) && !r.transform.IsChildOf(world.Debris)).ToArray();
                Assert.That(outside.Length, Is.GreaterThan(20), "Legacy environment/water/routes should exist outside Target/Debris in Phase 2");
                var enabledBefore = new Dictionary<Renderer, bool>();
                foreach (Renderer r in outside) enabledBefore[r] = r.enabled;

                GameObject overlay = Object.Instantiate(config.EnvironmentHardware, world.transform);
                StageHardwarePresenter presenter = overlay.GetComponent<StageHardwarePresenter>();
                Assert.That(presenter, Is.Not.Null);
                presenter.Apply();
                Assert.That(presenter.Applied, Is.True);

                foreach (Renderer r in legacyTargetRenderers) Assert.That(r.enabled, Is.False, "Legacy target/beacon renderer still enabled: " + r.name);
                foreach (Renderer r in legacyDebrisRenderers) Assert.That(r.enabled, Is.False, "Legacy debris renderer still enabled: " + r.name);
                // Presenter contract (Phase 4): helpers, hazard warning telegraphs and kept hazard visuals stay
                // visible while every replaced legacy landmark/environment/hazard-body/city renderer and the
                // legacy Cash Core renderers (replaced by the authored hardware Cash Core in the overlay) are hidden.
                var phase3KeptNames = new HashSet<string> { "Open water", "Lava basin", "Launch apron", "Painted apron stripe", "Gold dotted route", "Orange risk route" };
                var warningRoots = world.Hazards.Where(h => h != null && h.Warning != null).Select(h => h.Warning.transform).ToArray();
                int keptCount = 0, warningCount = 0, legacyCashCoreHidden = 0, keptHazardVisualCount = 0, hiddenReplacedCount = 0;
                foreach (Renderer r in outside)
                {
                    bool isHelper = phase3KeptNames.Contains(r.name);
                    bool isWarning = warningRoots.Any(w => r.transform.IsChildOf(w));
                    bool isCashCore = world.CashCore != null && r.transform.IsChildOf(world.CashCore);
                    bool isKeptHazardVisual = r.name == "Falling ice";
                    if (isCashCore)
                    {
                        Assert.That(r.enabled, Is.False, "Phase 4 presenter must hide legacy Cash Core renderer (replaced by hardware Cash Core): " + r.name);
                        legacyCashCoreHidden++;
                    }
                    else if (isHelper || isWarning || isKeptHazardVisual)
                    {
                        Assert.That(r.enabled, Is.EqualTo(enabledBefore[r]), "Presenter must not hide kept helper/warning/Falling ice renderer: " + r.name);
                        if (isHelper) keptCount++;
                        if (isWarning) warningCount++;
                        if (isKeptHazardVisual) keptHazardVisualCount++;
                    }
                    else
                    {
                        Assert.That(r.enabled, Is.False, "Presenter must hide replaced legacy environment renderer: " + r.name);
                        hiddenReplacedCount++;
                    }
                }
                Assert.That(keptCount, Is.GreaterThanOrEqualTo(4), "Helpers should remain visible");
                Assert.That(warningCount, Is.GreaterThan(0), "Hazard warning telegraph renderers must stay visible");
                Assert.That(legacyCashCoreHidden, Is.GreaterThan(0), "Legacy Cash Core renderers should be hidden now that the hardware Cash Core exists");
                Assert.That(presenter.HardwareCore, Is.Not.Null, "Presenter must reference the local overlay hardware Cash Core");
                Assert.That(presenter.HardwareCore.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled), Is.True, "Hardware Cash Core renderers should be visible");
                Assert.That(keptHazardVisualCount, Is.EqualTo(stage == "Arctic" ? 3 : 0), "Arctic Calving chunks Falling ice visuals must stay visible");
                Assert.That(hiddenReplacedCount, Is.GreaterThan(10), "Replaced legacy landmark/environment renderers should be hidden");
                Assert.That(outside.Any(r => r.enabled && (r.name == "Open water" || r.name == "Lava basin")), Is.True, "Water/lava basin must stay visible");
                Assert.That(outside.Any(r => r.enabled && r.name == "Launch apron"), Is.True, "Launch apron must stay visible");
                Assert.That(outside.Any(r => r.enabled && r.name == "Gold dotted route"), Is.True, "Route guides must stay visible");

                Transform hwTarget = world.Target.Cast<Transform>().FirstOrDefault(t => t.name == "Hardware target");
                Assert.That(hwTarget, Is.Not.Null, "Hardware target not instantiated under world.Target");
                Assert.That(hwTarget.localPosition, Is.EqualTo(Vector3.zero));
                Assert.That(Quaternion.Angle(hwTarget.localRotation, Quaternion.identity), Is.LessThan(0.01f));
                Transform hwDebris = world.Debris.Cast<Transform>().FirstOrDefault(t => t.name == "Hardware debris");
                Assert.That(hwDebris, Is.Not.Null, "Hardware debris not instantiated under world.Debris");
                Assert.That(hwDebris.localPosition, Is.EqualTo(Vector3.zero));
                Assert.That(Quaternion.Angle(hwDebris.localRotation, Quaternion.identity), Is.LessThan(0.01f));
                Assert.That(hwTarget.GetComponentsInChildren<Collider>(true), Is.Empty, "Hardware target must not add colliders");
                Assert.That(hwDebris.GetComponentsInChildren<Collider>(true), Is.Empty, "Hardware debris must not add colliders");
                Assert.That(world.Target.GetComponent<BoxCollider>(), Is.SameAs(hitbox));
                Assert.That(hitbox.size, Is.EqualTo(new Vector3(70f, 42f, 51f)));
                Assert.That(world.IsTarget(hitbox), Is.True, "IsTarget contract must still resolve the legacy hitbox on world.Target");
                Assert.That(world.IsTarget(null), Is.False);

                // Idempotent Apply (no duplicate hardware instances across re-applies / late Start)
                presenter.Apply();
                Assert.That(world.Target.Cast<Transform>().Count(t => t.name == "Hardware target"), Is.EqualTo(1));
                Assert.That(world.Debris.Cast<Transform>().Count(t => t.name == "Hardware debris"), Is.EqualTo(1));

                LODGroup hwGroup = hwTarget.GetComponent<LODGroup>();
                Assert.That(hwGroup, Is.Not.Null);
                Assert.That(hwGroup.GetLODs().Length, Is.EqualTo(3));
                Assert.That(hwTarget.gameObject.activeInHierarchy, Is.True);
                Assert.That(hwGroup.GetLODs()[0].renderers.All(r => r.enabled), Is.True);

                // Low quality hides only StageWorld.Details; hardware target lives under world.Target so it survives.
                world.Details.gameObject.SetActive(false);
                Assert.That(hwTarget.gameObject.activeInHierarchy, Is.True, "Hardware target must survive Low quality (not under Details)");
                Assert.That(hwGroup.GetLODs()[0].renderers.All(r => r.enabled), Is.True, "Hardware target LOD0 should stay enabled in Low quality");
                foreach (Renderer r in legacyTargetRenderers) Assert.That(r.enabled, Is.False, "Legacy target/beacon must remain hidden in Low quality");
                world.Details.gameObject.SetActive(true);

                // Victory contract: HandleImpact deactivates world.Target, activates world.Debris and ShowReward descends/rotates it.
                Assert.That(hwDebris.gameObject.activeInHierarchy, Is.False, "Hardware debris must stay hidden until victory");
                world.Target.gameObject.SetActive(false);
                world.Debris.gameObject.SetActive(true);
                world.Debris.localPosition = config.TargetPosition;
                world.Debris.localRotation = Quaternion.identity;
                Assert.That(hwTarget.gameObject.activeInHierarchy, Is.False);
                Assert.That(hwDebris.gameObject.activeInHierarchy, Is.True, "Hardware debris must appear on victory");
                Assert.That(hwDebris.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled), Is.True);
                float descent = stage == "Arctic" ? 9f : stage == "Volcanic" ? 13f : 26f;
                float fraction = 0.5f;
                world.Debris.localPosition = config.TargetPosition + Vector3.down * (descent * fraction);
                world.Debris.localRotation = Quaternion.Euler(stage == "Arctic" ? 5f * fraction : 0f, 0f, -7f * fraction);
                Assert.That(Vector3.Distance(hwDebris.position, world.Debris.position), Is.LessThan(0.001f), "Hardware debris must inherit ShowReward descent");
                Assert.That(Quaternion.Angle(hwDebris.rotation, world.Debris.rotation), Is.LessThan(0.01f), "Hardware debris must inherit ShowReward rotation");
                Assert.That(hwDebris.localPosition, Is.EqualTo(Vector3.zero));

                // ResetTarget (Park/Retry/ReturnToHangar) restores target hardware and hides debris again.
                world.ResetTarget();
                Assert.That(hwTarget.gameObject.activeInHierarchy, Is.True);
                Assert.That(hwDebris.gameObject.activeInHierarchy, Is.False);
                Assert.That(hwTarget.GetComponentsInChildren<Renderer>(true).Any(r => r.enabled && r.shadowCastingMode != ShadowCastingMode.Off), Is.True);
            }
            finally { Object.DestroyImmediate(root); }
        }
    }
}
