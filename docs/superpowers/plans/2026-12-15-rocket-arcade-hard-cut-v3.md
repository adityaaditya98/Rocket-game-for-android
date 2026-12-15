# Rocket Arcade Hard Cut V3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Ship four regenerated, harder courses and the four stage rocket upgrades with reproducible flight and Android checks.

**Architecture:** Course geometry is generated from ordered per-stage layouts. Deterministic flight-relative hazards, swept optional pickups and the existing settlement handle gameplay. Editor generators produce scenes, prefabs and previews.

**Tech Stack:** Unity 6000.3.22f1, URP, Addressables, NUnit, PowerShell and Android IL2CPP ARM64.

**Spec:** [Hard Cut V3 design](../specs/2026-12-15-rocket-arcade-hard-cut-v3-design.md)

## Global constraints

- Keep current stage distances, target hitboxes, 0.72 m swept collision, one-hit failure, save schema and Addressables identities.
- Keep Level 1 Normal and Challenge completion on gold routes, about 2–3 seconds of preview for new decisions and about one second of warning per timed hazard.
- Preserve Tier 0–3, skin toggles and nozzle orientation. Verify portrait Android against 30 FPS.

## Review focus

- Level 1 Challenge exhausts fuel before Megapolis finishes. Test legal steering and target-range progress in PlayMode.
- Timed collider state can survive retry or activate before the warning. Assert repeatable phases and reset.
- A fast rocket can skip a trigger. Use a swept pickup check and test exactly-once, victory-only reward.
- An existing stage scene might keep its obsolete layout or acquire duplicates. Verify stage counts and inactive hazards after generation and rerun.
- An editor thumbnail can drift from the rocket used in play. Check generated prefabs, verify skin and nozzle in PlayMode or EditMode, then review all four preview images.

## 1. Flight range

**Files:** StageDefinition.cs, RocketController.cs, RocketFlightTests.cs.
**Interface:** StageDefinition per-stage glide settings consumed by RocketController. Stage coordinates and speed caps stay fixed.

- [x] Add Level 1 Challenge range coverage using legal inputs in the existing RocketFlightTests. Observe failure before tuning.
- [x] Measure the old controller's reach and tune glide only as needed. Keep test fixtures for unaffected controller behavior.
- [x] Rerun PlayMode and record the settings that changed.

## 2. Course generation and obstacle behavior

**Files:** StageArt.cs, HardCutCourse.cs, CourseHazard.cs, StageWorld.cs, ProjectSetup.cs and stage/flight tests.
**Interface:** HardCutCourse.Build(StageDefinition, StageWorld, ArcadeArt) builds geometry, route markers and hazards. StageWorld manages run reset and time. ProjectSetup regenerates affected content without replacing scene assets.

- [x] Cover static budgets 14/13/14/11 including Volcanic's three geysers, timed counts 0/1/3/2, target references and warning phases.
- [x] Build the named stage obstacles and two routes from the spec, maintaining matching colliders and open final approaches.
- [x] Wire the hazards to flight start, pause, stop and retry with an allocation-free fixed-step update. Verify target and hazard phase separation.
- [x] Regenerate using the editor, rerun and check counts, references and whitespace.

## 3. Risk-route cash

**Files:** StageWorld.cs, GameBootstrap.cs, RocketController.cs, ArcadeUI.cs, Rules/Campaign.cs and campaign tests.
**Interface:** FlightSettlement receives a run-local core flag and includes its value in FlightResult and total cash only on victory.

- [x] Test victory, crash, duplicate settlement and saturation before adding the core.
- [x] Sweep each rocket step against the run-local core and clear it on retry. Present collection and payout in the HUD and reward screen.
- [x] Run the campaign script, EditMode and PlayMode checks.

## 4. Stage vehicles and previews

**Files:** ArcadeArt.cs, FlightEffects.cs, GameBootstrap.cs, ProjectSetup.cs, StagePresentationTests.cs and generated assets.
**Interface:** Keep existing Rocket dispatch and nozzle, pass stage to launcher dressing, and produce previews from shared vehicle art.

- [x] Extend vehicle coverage to check stage trim, hardware, cosmetic hull and exhaust anchor.
- [x] Build all four visual upgrades, launchers and exhaust variants. Generate a 16:9 preview per stage with its actual generated rocket.
- [x] Initialize twice, validate Addressables and inspect stage and rocket images.

## 5. Acceptance

- [x] Run Tools/Test-Syntax.ps1 and Tools/Test-Campaign.ps1.
- [x] Run Tools/Unity-Project.ps1 for Initialize, EditMode and PlayMode. Review Unity validation and test XML.
- [x] Exercise gold and risk routes in Unity across the documented modes and upgrade levels. Test runway clearance and warning timing.
- [ ] Measure every reaction window and target approach through a full physical-device flight.
- [x] Build the Android APK, preserve device saves, verify portrait UI and capture short frame timing samples across all maps.
- [x] Review the full patch and report changed paths, exact generation commands, verification results and any deferred checks.
