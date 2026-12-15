using UnityEngine;

namespace RocketGame
{
    public sealed class StageWorld : MonoBehaviour
    {
        public Transform Target;
        public Transform Debris;
        public Transform Details;

        public bool IsTarget(Collider collider) => collider != null && collider.transform.IsChildOf(Target);

        public void ResetTarget()
        {
            Target.gameObject.SetActive(true);
            Debris.gameObject.SetActive(false);
        }
    }
}
