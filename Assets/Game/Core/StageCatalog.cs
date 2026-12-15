using System;
using UnityEngine;

namespace RocketGame
{
    [CreateAssetMenu(menuName = "Rocket Game/Stage Catalog")]
    public sealed class StageCatalog : ScriptableObject
    {
        [Serializable]
        public struct Entry
        {
            public string Id, Name, Target;
            public Sprite Thumbnail;
            public Color Accent;
            public string SceneKey => Id + "/scene";
            public string ConfigKey => Id + "/config";
        }

        public Entry[] Stages;
    }
}
