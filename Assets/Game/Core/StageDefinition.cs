using UnityEngine;

namespace RocketGame
{
    [CreateAssetMenu(menuName = "Rocket Game/Stage")]
    public sealed class StageDefinition : ScriptableObject
    {
        public int Id;
        public int Distance = 1200;
        public Vector3 LaunchPosition = new Vector3(0, 12, 0);
        public float LaunchPitch = 18;
        public float TargetHeight = 18;
        public float StartingSpeed = 27;
        public float Thrust = 44;
        public float MaxSpeed = 78;
        public float FuelSeconds = 9;
        public float SteeringDegrees = 60;
        public float Gravity = 12;
        public AudioClip AmbientLoop, VictoryCue;
        [Header("Phase 0.5 Audio (optional; null uses built-in procedural clips)")]
        public AudioClip EngineLoop, LaunchServo, ImpactClip;
        [Header("Phase 4 Audio (optional shared pickup chime; null uses built-in procedural fallback)")]
        public AudioClip PickupClip;
        public Color Sky, LightColor, Water, Terrain, TerrainAccent, Structure;
        public Material Skybox;
        public float GlideSeconds => Id switch { 0 => 23, 1 => 28, 2 => 37, _ => 45 };
        public float GlideDrag => Id switch { 0 => .034f, 1 => .027f, 2 => .020f, _ => .012f };
        public float GlideGravity => Gravity * .065f;
        public float HazeStart => Id switch { 0 => 155, 1 => 210, 2 => 245, _ => 315 };
        public float HazeEnd => Id switch { 0 => 1040, 1 => 2150, 2 => 2700, _ => 3450 };
        public Vector3 TargetPosition => new Vector3(0, TargetHeight, Distance);

        [Header("Real Hardware (optional; null falls back to ArcadeArt)")]
        public GameObject[] RocketModels = new GameObject[0];
        public GameObject[] LauncherModels = new GameObject[0];
        public GameObject EnvironmentHardware;
    }
}
