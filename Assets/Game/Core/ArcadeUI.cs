using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace RocketGame
{
    public sealed class ArcadeUI
    {
        public static readonly Color Ink = new Color(0.022f, 0.15f, 0.17f, 0.97f);
        public static readonly Color Mid = new Color(0.046f, 0.24f, 0.27f, 1f);
        public static readonly Color Gold = new Color(1f, 0.62f, 0.12f, 1f);
        public static readonly Color Paper = new Color(1f, 0.95f, 0.82f, 1f);
        private readonly RectTransform safe;
        private readonly TMP_FontAsset font;
        private readonly GameBootstrap game;
        private readonly RectTransform menus, flight, modal, loading;
        private readonly RectTransform marker;
        private readonly TMP_Text targetDistance, traveled, countdown, loadingMessage;
        private readonly RectTransform fuelFill;
        private readonly Button retry, back;
        private Rect cachedScreen;
        private int cachedWidth, cachedHeight;
        private int tab;
        private Action modalBack;
        private const int Hangar = 0, Maps = 1, Missions = 2, Shop = 3, Settings = 4;

        public TouchJoystick Joystick { get; }
        public bool ModalVisible => modal.gameObject.activeSelf;
        public bool OnHangarTab => tab == Hangar;

        public ArcadeUI(GameBootstrap game, TMP_FontAsset font)
        {
            this.game = game;
            this.font = font;
            var canvasGO = new GameObject("Game canvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            canvasGO.transform.SetParent(game.transform, false);
            canvasGO.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGO.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1080, 1920);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0;

            safe = Rect("Safe area", canvasGO.transform, 0, 0, 1, 1);
            menus = Rect("Menus", safe, 0, 0, 1, 1);
            flight = Rect("Flight HUD", safe, 0, 0, 1, 1);
            flight.gameObject.AddComponent<Canvas>();
            flight.gameObject.AddComponent<GraphicRaycaster>();
            modal = Rect("Modal", safe, 0, 0, 1, 1);
            loading = Rect("Loading", safe, 0, 0, 1, 1);

            RectTransform targetPanel = Panel("Distance to target", flight, .035f, .873f, .395f, .976f, Ink);
            Label(targetPanel, "TO TARGET", 32, .04f, .58f, .96f, .95f);
            targetDistance = Label(targetPanel, "— m", 65, .04f, .06f, .96f, .64f);
            RectTransform fuelPanel = Panel("Fuel", flight, .035f, .822f, .48f, .865f, Ink);
            Label(fuelPanel, "FUEL", 32, .025f, .10f, .23f, .91f);
            RectTransform track = Panel("Fuel track", fuelPanel, .28f, .24f, .96f, .76f, Mid);
            fuelFill = Panel("Fuel fill", track, 0, 0, 1, 1, Gold);

            ButtonAt(flight, "II", game.Pause, .87f, .912f, .965f, .975f, false);
            RectTransform traveledPanel = Panel("Distance flown", flight, .705f, .04f, .965f, .128f, Ink);
            Label(traveledPanel, "DISTANCE", 29, .03f, .57f, .97f, .96f);
            traveled = Label(traveledPanel, "0 m", 53, .03f, .04f, .97f, .65f);
            marker = Rect("Target marker", flight, .5f, .5f, .5f, .5f);
            marker.sizeDelta = new Vector2(52, 52);
            RectTransform diamond = Panel("Target diamond", marker, .23f, .23f, .77f, .77f, Gold);
            diamond.localRotation = Quaternion.Euler(0, 0, 45);
            countdown = Label(flight, "", 145, .30f, .44f, .70f, .60f);

            RectTransform touchArea = Panel("Steering touch area", flight, 0, 0, 1, .79f, Color.clear, true);
            Joystick = touchArea.gameObject.AddComponent<TouchJoystick>();
            Joystick.Base = Panel("Joystick base", touchArea, .5f, .5f, .5f, .5f, new Color(Ink.r, Ink.g, Ink.b, .48f));
            Joystick.Base.sizeDelta = new Vector2(221, 221);
            RectangleToDisc(Joystick.Base.GetComponent<Image>(), 72);
            Joystick.Knob = Panel("Joystick thumb", Joystick.Base, .5f, .5f, .5f, .5f, Paper);
            Joystick.Knob.sizeDelta = new Vector2(86, 86);
            RectangleToDisc(Joystick.Knob.GetComponent<Image>(), 72);
            Joystick.Base.gameObject.SetActive(false);

            Panel("Loading background", loading, 0, 0, 1, 1, Ink, true);
            loadingMessage = Label(loading, "LOADING", 63, .09f, .45f, .91f, .62f);
            retry = ButtonAt(loading, "RETRY", game.RetryStage, .25f, .34f, .75f, .42f);
            retry.gameObject.SetActive(false);
            back = ButtonAt(loading, "PREVIOUS MAP", game.ReturnToPreviousStage, .25f, .24f, .75f, .32f, false);
            back.gameObject.SetActive(false);
            menus.gameObject.SetActive(false);
            flight.gameObject.SetActive(false);
            modal.gameObject.SetActive(false);
            loading.gameObject.SetActive(false);
            Resize();
        }

        public void Resize()
        {
            int width = Screen.width, height = Screen.height;
            if (width <= 0 || height <= 0) return;
            UnityEngine.Rect area = Screen.safeArea;
            if (cachedScreen == area && cachedWidth == width && cachedHeight == height) return;
            cachedScreen = area;
            cachedWidth = width;
            cachedHeight = height;
            safe.anchorMin = new Vector2(area.xMin / width, area.yMin / height);
            safe.anchorMax = new Vector2(area.xMax / width, area.yMax / height);
        }

        public void Loading(string message, bool canRetry = false)
        {
            loading.gameObject.SetActive(true);
            menus.gameObject.SetActive(false);
            flight.gameObject.SetActive(false);
            modal.gameObject.SetActive(false);
            loadingMessage.text = message;
            retry.gameObject.SetActive(canRetry);
            back.gameObject.SetActive(canRetry && game.CanReturnToPreviousStage);
        }

        public void ShowHangar()
        {
            tab = Hangar;
            RefreshMenu();
        }

        public void RefreshMenu()
        {
            menus.gameObject.SetActive(true);
            loading.gameObject.SetActive(false);
            flight.gameObject.SetActive(false);
            modal.gameObject.SetActive(false);
            Clear(menus);
            CampaignData data = game.Data;
            StageCatalog.Entry stage = game.Catalog.Stages[data.CurrentStage];
            if (tab == Hangar)
            {
                Header(stage.Name, data.Cash);
                string rank = data.Missile >= 20 ? "STEALTH" : data.Missile >= 10 ? "CRUISE" : data.Missile >= 5 ? "HEAVY" : "CADET";
                Label(Panel("Best", menus, .035f, .845f, .47f, .899f, Ink),
                    "BEST " + data.Records[data.CurrentStage].Meters + " m", 38, 0, 0, 1, 1);
                Label(Panel("Rank", menus, .60f, .845f, .965f, .899f, Ink),
                    rank + "   LV " + data.Missile, 35, 0, 0, 1, 1);
                if (!string.IsNullOrEmpty(game.LastFlightNotice))
                {
                    RectTransform notice = Panel("Last flight", menus, .035f, .754f, .965f, .804f, Ink);
                    Label(notice, game.LastFlightNotice, 34, .03f, .10f, .97f, .93f).color = Gold;
                }
                ButtonAt(menus, "TAP TO LAUNCH", game.Launch, .07f, .317f, .93f, .409f, true, 72);
                for (int upgrade = 0; upgrade < 3; upgrade++)
                {
                    Upgrade kind = (Upgrade)upgrade;
                    int level = data.Level(kind);
                    long cost = CampaignData.Cost(kind, level);
                    float x = .035f + upgrade * .314f;
                    RectTransform card = Panel(kind.ToString(), menus, x, .084f, x + .302f, .302f, Ink);
                    Label(card, kind.ToString().ToUpperInvariant(), 42, .03f, .74f, .97f, .96f);
                    string iconName = kind == Upgrade.Missile ? "upgrade_missile" : kind == Upgrade.Fuel ? "upgrade_fuel" : "upgrade_profit";
                    Icon(card, iconName, .14f, .34f, .86f, .72f);
                    Label(card, "LV " + level, 32, .04f, .23f, .96f, .37f);
                    Button button = ButtonAt(card, cost == long.MaxValue ? "MAX" : "$" + cost.ToString("N0"),
                        () => game.BuyUpgrade(kind), .075f, .06f, .925f, .22f);
                    button.interactable = data.Cash >= cost && cost != long.MaxValue;
                }
            }
            else
            {
                Panel("Menu surface", menus, 0, 0, 1, 1, Ink, true);
                string title = tab == Maps ? "MAPS" : tab == Missions ? "MISSIONS" : tab == Shop ? "SHOP" : "SETTINGS";
                Header(title, data.Cash);
                if (tab == Maps) MapCards(data);
                if (tab == Missions) MissionCards(data);
                if (tab == Shop) ShopCards(data);
                if (tab == Settings) SettingsCards(data);
            }
            if (game.TemporaryProgress)
            {
                var banner = Panel("Save notice", menus, .035f, .806f, .965f, .842f, Ink);
                Label(banner, "TEMPORARY PROGRESS  •  SAVE CREATED IN A NEWER VERSION", 29, .02f, 0, .98f, 1);
            }
            RectTransform bar = Panel("Bottom navigation", menus, 0, 0, 1, .074f, Ink, true);
            string[] names = { "HANGAR", "MAPS", "MISSIONS", "SHOP" };
            for (int index = 0; index < names.Length; index++)
            {
                int selected = index;
                ButtonAt(bar, names[index], () => { tab = selected; RefreshMenu(); },
                    index * .25f + .012f, .12f, (index + 1) * .25f - .012f, .88f, tab == index, 39);
            }
        }

        private void Header(string title, long cash)
        {
            var backdrop = Panel("Stage title", menus, .035f, .91f, .635f, .978f, Ink);
            Label(backdrop, title.ToUpperInvariant(), 54, .04f, .04f, .96f, .96f);
            var balance = Panel("Balance", menus, .649f, .91f, .846f, .978f, Ink);
            Label(balance, "$" + cash.ToString("N0"), 43, .04f, .04f, .96f, .96f);
            ButtonAt(menus, tab == Settings ? "<" : "SET", () => { tab = tab == Settings ? Hangar : Settings; RefreshMenu(); },
                .862f, .91f, .965f, .978f, false, 62);
        }

        private void MapCards(CampaignData data)
        {
            RectTransform area = Scroller(menus, 4, 334);
            for (int index = 0; index < game.Catalog.Stages.Length; index++)
            {
                int selected = index;
                StageCatalog.Entry stage = game.Catalog.Stages[index];
                RectTransform row = Row(area, index, 334);
                RectTransform preview = Panel("Map artwork", row, .02f, .10f, .34f, .90f, stage.Accent);
                if (stage.Thumbnail != null)
                {
                    var mapImage = preview.GetComponent<Image>();
                    mapImage.sprite = stage.Thumbnail;
                    mapImage.color = Color.white;
                    mapImage.preserveAspect = true;
                }
                Label(row, stage.Name.ToUpperInvariant(), 49, .37f, .58f, .97f, .94f, TextAlignmentOptions.MidlineLeft);
                Label(row, stage.Target, 32, .37f, .42f, .97f, .63f, TextAlignmentOptions.MidlineLeft);
                string status = index > data.UnlockedStage ? "LOCKED" : data.HasCompleted(index) ? "COMPLETE" : index == data.CurrentStage ? "ACTIVE" : "UNLOCKED";
                Label(row, status + " • " + data.Records[index].Meters + "\u00A0m", 28, .37f, .11f, .695f, .42f, TextAlignmentOptions.MidlineLeft);
                bool locked = index > data.UnlockedStage;
                ButtonAt(row, locked ? "LOCKED" : "DEPLOY", () =>
                {
                    if (locked)
                        Confirm("STAGE LOCKED", stage.Name + " unlocks after you clear " +
                            game.Catalog.Stages[selected - 1].Name + ".", HideModal, null, "OK");
                    else
                        game.ChangeStage(selected);
                }, .70f, .10f, .965f, .38f, !locked);
            }
        }

        private void MissionCards(CampaignData data)
        {
            string[] missions = { "Complete 3 flights", "Fly 2,000 rewardable meters", "Buy 3 upgrades", "Set a distance record", "Clear a stage" };
            RectTransform area = Scroller(menus, 5, 235);
            for (int index = 0; index < missions.Length; index++)
            {
                int mission = index;
                long progress = data.MissionProgress(index);
                int goal = CampaignData.MissionGoal(index);
                bool claimed = (data.ClaimedMissions & (1 << index)) != 0;
                RectTransform row = Row(area, index, 235);
                Label(row, missions[index], 44, .04f, .53f, .96f, .91f, TextAlignmentOptions.MidlineLeft);
                Label(row, $"{Math.Min(progress, goal):N0} / {goal:N0}     •     ${CampaignData.MissionReward(index):N0}",
                    38, .04f, .12f, .60f, .51f, TextAlignmentOptions.MidlineLeft);
                var button = ButtonAt(row, claimed ? "CLAIMED" : "CLAIM", () => game.Claim(mission), .67f, .13f, .96f, .48f);
                button.interactable = progress >= goal && !claimed;
            }
        }

        private void ShopCards(CampaignData data)
        {
            string[] names = { "GLACIER ROCKET SKIN", "CYAN EXHAUST", "OLIVE LAUNCHER FINISH" };
            string[] icons = { "shop_skin_glacier", "shop_exhaust_cyan", "shop_launcher_olive" };
            RectTransform area = Scroller(menus, 3, 255);
            for (int index = 0; index < names.Length; index++)
            {
                int selected = index;
                RectTransform row = Row(area, index, 255);
                Icon(row, icons[index], .02f, .10f, .20f, .90f);
                Label(row, names[index], 43, .23f, .54f, .97f, .92f, TextAlignmentOptions.MidlineLeft);
                int cost = 500 + index * 300;
                bool owned = (data.OwnedCosmetics & (1 << index)) != 0;
                bool equipped = (data.EquippedCosmetics & (1 << index)) != 0;
                Label(row, equipped ? "EQUIPPED" : owned ? "OWNED" : "$" + cost.ToString("N0"), 35, .23f, .12f, .64f, .50f, TextAlignmentOptions.MidlineLeft);
                Button button = ButtonAt(row, equipped ? "REMOVE" : owned ? "EQUIP" : "BUY", () =>
                {
                    if (owned) game.Equip(selected);
                    else Confirm("BUY COSMETIC?", names[selected] + "  $" + cost.ToString("N0"), () => game.Equip(selected), RefreshMenu);
                }, .68f, .13f, .965f, .48f);
                button.interactable = owned || data.Cash >= cost;
            }
        }

        private void SettingsCards(CampaignData data)
        {
            RectTransform area = Scroller(menus, data.CompletedStages == 15 ? 13 : 12, 122);
            Option("MASTER VOLUME", $"{data.Volume:P0}", 0, () => data.Volume = NextVolume(data.Volume));
            Option("MUSIC", $"{data.Music:P0}", 1, () => data.Music = NextVolume(data.Music));
            Option("SFX", $"{data.Effects:P0}", 2, () => data.Effects = NextVolume(data.Effects));
            Option("VIBRATION", data.Vibration ? "ON" : "OFF", 3, () => data.Vibration = !data.Vibration);
            Option("STEERING", $"{data.Sensitivity:F2}", 4, () => data.Sensitivity = data.Sensitivity >= 1.75f ? .5f : data.Sensitivity + .25f);
            Option("INVERT PITCH", data.InvertPitch ? "ON" : "OFF", 5, () => data.InvertPitch = !data.InvertPitch);
            Option("QUALITY", new[] { "AUTO", "LOW", "MEDIUM", "HIGH" }[data.Quality], 6, () => data.Quality = (data.Quality + 1) % 4);
            Option("FPS", new[] { "AUTO", "30", "60" }[data.FrameRate], 7, () => data.FrameRate = (data.FrameRate + 1) % 3);
            Option("JOYSTICK", data.FixedJoystick ? "FIXED" : "FLOATING", 8, () => data.FixedJoystick = !data.FixedJoystick);
            Option("ROUTE GUIDES", data.ShowGuides ? "ON" : "OFF", 9, () => data.ShowGuides = !data.ShowGuides);
            RectTransform records = Row(area, 10, 122);
            Label(records, "RECORDS", 40, .04f, .08f, .64f, .92f, TextAlignmentOptions.MidlineLeft);
            ButtonAt(records, "VIEW", () => ShowRecords(data), .66f, .11f, .96f, .89f, false, 42);
            ButtonAt(Row(area, 11, 122), "RESET PROGRESS", () => Confirm("RESET PROGRESS?", "This clears upgrades, maps, records and cosmetics.", game.ResetProgress, RefreshMenu),
                .04f, .13f, .96f, .87f, false, 42);
            if (data.CompletedStages == 15)
                Option("CHALLENGE FLIGHTS", data.Challenge ? "ON" : "OFF", 12, () => data.Challenge = !data.Challenge);

            void Option(string name, string value, int index, Action set)
            {
                RectTransform row = Row(area, index, 122);
                Label(row, name, 40, .04f, .08f, .64f, .92f, TextAlignmentOptions.MidlineLeft);
                ButtonAt(row, value, () => { set(); game.ApplySettings(); RefreshMenu(); }, .66f, .11f, .96f, .89f, false, 42);
            }
        }

        private void ShowRecords(CampaignData data)
        {
            RectTransform card = Modal("RECORDS");
            modalBack = () => DismissModal();
            string summary = "";
            for (int index = 0; index < game.Catalog.Stages.Length; index++)
                summary += game.Catalog.Stages[index].Name.ToUpperInvariant() + "     " +
                    data.Records[index].Meters.ToString("N0") + " m\n";
            summary += "\nFLIGHTS     " + data.Flights.ToString("N0") +
                "\nLIFETIME     " + data.LifetimeMeters.ToString("N0") + " m";
            Label(card, summary, 38, .06f, .22f, .94f, .78f, TextAlignmentOptions.MidlineLeft);
            ButtonAt(card, "CLOSE", () => DismissModal(), .25f, .07f, .75f, .18f);
        }

        public void ShowFlight()
        {
            menus.gameObject.SetActive(false);
            loading.gameObject.SetActive(false);
            modal.gameObject.SetActive(false);
            flight.gameObject.SetActive(true);
        }

        public void FlightData(float remaining, float distance, float fuel, Vector3 target, Camera camera, bool core = false)
        {
            targetDistance.SetText("{0:0} m", remaining);
            if (core) traveled.SetText("{0:0} m  •  CORE", distance);
            else traveled.SetText("{0:0} m", distance);
            fuelFill.anchorMax = new Vector2(fuel, 1);
            Vector3 screenPoint = camera.WorldToScreenPoint(target);
            if (screenPoint.z <= 0) { marker.gameObject.SetActive(false); return; }
            marker.gameObject.SetActive(true);
            Rect bounds = cachedScreen;
            Vector2 anchor = new Vector2(Mathf.Clamp((screenPoint.x - bounds.xMin) / Mathf.Max(1, bounds.width), .055f, .945f),
                Mathf.Clamp((screenPoint.y - bounds.yMin) / Mathf.Max(1, bounds.height) + .028f, .16f, .79f));
            marker.anchorMin = marker.anchorMax = anchor;
        }

        public void Countdown(int number)
        {
            countdown.gameObject.SetActive(number > 0);
            if (number > 0) countdown.SetText("{0}", number);
        }

        public void PauseModal() => Confirm("PAUSED", "Your flight is waiting.", game.Resume, null, "RESUME", game.Resume);
        public void HideModal()
        {
            modal.gameObject.SetActive(false);
            modalBack = null;
        }

        public bool DismissModal()
        {
            if (!modal.gameObject.activeSelf) return false;
            Action action = modalBack;
            HideModal();
            action?.Invoke();
            return true;
        }

        public void Reward(FlightResult result)
        {
            string title = result.Victory
                ? game.Data.CompletedStages == 15 && game.Data.CurrentStage == 3 ? "CAMPAIGN COMPLETE" : "TARGET DESTROYED"
                : "FLY REWARD";
            RectTransform card = Modal(title);
            modalBack = game.ReturnToHangar;
            string summary = $"REWARDABLE     {result.Distance:N0}\u00A0m\nMULTIPLIER     ×{result.Multiplier:0.00}\nFLIGHT INCOME     ${result.Income:N0}";
            if (result.Bonus > 0) summary += $"\nCLEAR BONUS     ${result.Bonus:N0}";
            if (result.RiskBonus > 0) summary += $"\nRISK ROUTE     ${result.RiskBonus:N0}";
            summary += $"\nTOTAL     ${result.Total:N0}";
            Label(card, summary, 46, .055f, .26f, .945f, .79f);
            if (result.NewRecord) Label(card, "NEW RECORD", 41, .08f, .19f, .92f, .29f).color = Gold;
            int current = game.Data.CurrentStage;
            if (result.Victory && current < CampaignData.StageCount - 1)
            {
                ButtonAt(card, "REPLAY", game.ReturnToHangar, .06f, .06f, .47f, .18f, false);
                ButtonAt(card, "NEXT MAP", () => game.ChangeStage(current + 1), .52f, .06f, .94f, .18f);
            }
            else if (result.Victory)
                ButtonAt(card, "HANGAR", game.ReturnToHangar, .20f, .06f, .80f, .18f);
            else
            {
                ButtonAt(card, "RETRY", game.RetryFlight, .52f, .06f, .94f, .18f);
                ButtonAt(card, "HANGAR", game.ReturnToHangar, .06f, .06f, .47f, .18f, false);
            }
        }

        private void Confirm(string title, string description, Action accept, Action cancel, string acceptLabel = "CONFIRM", Action back = null)
        {
            RectTransform card = Modal(title);
            modalBack = back ?? cancel ?? HideModal;
            Label(card, description, 50, .10f, .31f, .90f, .77f);
            ButtonAt(card, acceptLabel, () => { HideModal(); accept(); },
                cancel == null ? .18f : .51f, .10f, cancel == null ? .82f : .93f, .25f);
            if (cancel != null)
                ButtonAt(card, "CANCEL", () => { HideModal(); cancel(); }, .07f, .10f, .48f, .25f, false);
        }

        private RectTransform Modal(string title)
        {
            modal.gameObject.SetActive(true);
            modalBack = null;
            Clear(modal);
            Panel("Dim", modal, 0, 0, 1, 1, new Color(0.01f, 0.04f, 0.07f, .67f), true);
            RectTransform card = Panel("Dialog", modal, .09f, .28f, .91f, .73f, Ink, true);
            Label(card, title, 68, .04f, .79f, .96f, .96f).color = Gold;
            return card;
        }

        private RectTransform Scroller(Transform parent, int rows, int rowHeight)
        {
            RectTransform scroll = Rect("Scroll", parent, .035f, .082f, .965f, .886f);
            ScrollRect controller = scroll.gameObject.AddComponent<ScrollRect>();
            RectTransform viewport = Panel("Viewport", scroll, 0, 0, 1, 1, Color.clear, true);
            viewport.gameObject.AddComponent<RectMask2D>();
            RectTransform content = Rect("Content", viewport, 0, 1, 1, 1);
            content.pivot = new Vector2(.5f, 1);
            content.sizeDelta = new Vector2(0, rows * rowHeight);
            controller.viewport = viewport;
            controller.content = content;
            controller.horizontal = false;
            controller.scrollSensitivity = 68;
            return content;
        }

        private static RectTransform Row(Transform area, int index, int rowHeight)
        {
            RectTransform row = Panel("Row", area, 0, 1, 1, 1, Mid);
            row.pivot = new Vector2(.5f, 1);
            row.anchoredPosition = new Vector2(0, -index * rowHeight);
            row.sizeDelta = new Vector2(0, rowHeight - 13);
            return row;
        }

        private Button ButtonAt(Transform parent, string title, Action action, float x1, float y1, float x2, float y2,
            bool highlight = true, float fontSize = 45)
        {
            RectTransform element = Panel(title, parent, x1, y1, x2, y2, highlight ? Gold : Mid, true);
            var button = element.gameObject.AddComponent<Button>();
            button.targetGraphic = element.GetComponent<Image>();
            button.onClick.AddListener(() => action());
            var label = Label(element, title, fontSize, .06f, .035f, .94f, .965f);
            label.color = highlight ? Ink : Paper;
            return button;
        }

        private TMP_Text Label(Transform parent, string title, float fontSize, float x1, float y1, float x2, float y2,
            TextAlignmentOptions alignment = TextAlignmentOptions.Center)
        {
            RectTransform container = Rect(title.Length > 0 ? title : "Label", parent, x1, y1, x2, y2);
            var label = container.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) label.font = font;
            label.text = title;
            label.fontSize = fontSize;
            label.enableAutoSizing = true;
            label.fontSizeMin = fontSize * .48f;
            label.fontSizeMax = fontSize;
            label.fontStyle = FontStyles.Bold;
            label.alignment = alignment;
            label.color = Paper;
            label.raycastTarget = false;
            return label;
        }

        private static RectTransform Panel(string name, Transform parent, float x1, float y1, float x2, float y2, Color color, bool raycast = false)
        {
            RectTransform container = Rect(name, parent, x1, y1, x2, y2);
            var image = container.gameObject.AddComponent<Image>();
            image.color = color;
            image.raycastTarget = raycast;
            return container;
        }

        private static readonly Dictionary<string, Sprite> iconCache = new Dictionary<string, Sprite>();

        private static void Icon(Transform parent, string iconName, float x1, float y1, float x2, float y2)
        {
            if (!iconCache.TryGetValue(iconName, out Sprite sprite))
            {
                sprite = Resources.Load<Sprite>("UI/" + iconName);
                iconCache[iconName] = sprite;
            }
            if (sprite == null) return;
            RectTransform container = Rect("Icon " + iconName, parent, x1, y1, x2, y2);
            var image = container.gameObject.AddComponent<Image>();
            image.sprite = sprite;
            image.color = Color.white;
            image.preserveAspect = true;
            image.raycastTarget = false;
        }

        private static RectTransform Rect(string name, Transform parent, float x1, float y1, float x2, float y2)
        {
            var container = new GameObject(name, typeof(RectTransform));
            var rect = (RectTransform)container.transform;
            rect.SetParent(parent, false);
            rect.anchorMin = new Vector2(x1, y1);
            rect.anchorMax = new Vector2(x2, y2);
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            return rect;
        }

        private static void Clear(Transform element)
        {
            for (int index = element.childCount - 1; index >= 0; index--)
            {
                GameObject child = element.GetChild(index).gameObject;
                child.SetActive(false);
                UnityEngine.Object.Destroy(child);
            }
        }

        private static Sprite disc;
        private static void RectangleToDisc(Image image, int size)
        {
            if (disc == null)
            {
                var texture = new Texture2D(size, size, TextureFormat.RGBA32, false);
                var pixels = new Color32[size * size];
                float radius = (size - 1) * .5f;
                for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    pixels[y * size + x] = new Color32(255, 255, 255,
                        (byte)(255 * Mathf.Clamp01(radius - Vector2.Distance(new Vector2(x, y), new Vector2(radius, radius)))));
                texture.SetPixels32(pixels);
                texture.Apply(false, true);
                disc = Sprite.Create(texture, new Rect(0, 0, size, size), Vector2.one * .5f);
            }
            image.sprite = disc;
        }

        private static float NextVolume(float volume) => volume >= 1 ? 0 : Mathf.Min(1, volume + .20f);
    }
}
