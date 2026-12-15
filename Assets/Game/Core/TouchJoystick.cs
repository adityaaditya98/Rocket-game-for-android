using UnityEngine;
using UnityEngine.EventSystems;

namespace RocketGame
{
    public sealed class TouchJoystick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        public RectTransform Base, Knob;
        public bool FixedAnchor { get; set; }
        private RectTransform area;
        private int pointer = int.MinValue;
        private Vector2 origin, value;
        private const float Radius = 100;
        public Vector2 Value => value;

        private void Awake() => area = (RectTransform)transform;

        public void OnPointerDown(PointerEventData eventData)
        {
            if (pointer != int.MinValue || area == null) return;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(area, eventData.position, eventData.pressEventCamera, out Vector2 local)) return;
            pointer = eventData.pointerId;
            origin = local;
            Base.anchoredPosition = FixedAnchor ? new Vector2(0, -area.rect.height * .5f + 190f) : origin;
            Base.gameObject.SetActive(true);
            OnDrag(eventData);
        }

        public void OnDrag(PointerEventData eventData)
        {
            if (pointer != eventData.pointerId) return;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(area, eventData.position, eventData.pressEventCamera, out Vector2 current)) return;
            Vector2 raw = Vector2.ClampMagnitude((current - origin) / Radius, 1);
            float strength = Mathf.InverseLerp(0.12f, 1f, raw.magnitude);
            value = raw.normalized * strength;
            Knob.anchoredPosition = raw * Radius;
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (eventData.pointerId == pointer) Cancel();
        }

        private void Update()
        {
            if (pointer == int.MinValue && Base.gameObject.activeSelf)
            {
                Knob.anchoredPosition = Vector2.MoveTowards(Knob.anchoredPosition, Vector2.zero, Time.unscaledDeltaTime * 950);
                if (Knob.anchoredPosition.sqrMagnitude < 0.01f) Base.gameObject.SetActive(false);
            }
        }

        public void Cancel()
        {
            value = Vector2.zero;
            pointer = int.MinValue;
        }

        private void OnDisable()
        {
            Cancel();
            if (Base != null) Base.gameObject.SetActive(false);
        }
    }
}
