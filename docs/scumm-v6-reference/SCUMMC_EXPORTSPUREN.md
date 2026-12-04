# ScummC v6: vorhandene Exportstellen zur Prüfung

Quellinventur: ScummC `2f61ce0f7b5051e920876dc4b71935dc99f38fff`.

Diese Stichprobe scannt Zeichenketten in den regulären Studio-Emittern.
Eine Fundstelle ist **kein** Nachweis für Bedienung, Export oder Spiel.
Feste Startscripts, berechnete Codepfade und Ressourcen müssen separat
geprüft werden; ein fehlender Treffer ist ebenfalls kein Negativnachweis.
Der Status kommt unverändert aus dem kanonischen ScummC-Abgleich.

## Vorrangig zu prüfen (46)

| ScummC-Funktion | Stand | Erste Exportstelle | Stellen |
| --- | --- | --- | ---: |
| `animateActor` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L994) | 8 |
| `breakScript` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1343) | 2 |
| `createBoxMatrix` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1298) | 3 |
| `delay` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L993) | 4 |
| `dimInt` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L217) | 3 |
| `egoSay` | Nicht geprüft | [`scummc_room_source.say`](../../src/adventure_studio/scumm_assets.py#L977) | 7 |
| `findInventory` | Nicht geprüft | [`inject_inventory_objects`](../../src/adventure_studio/scumm_bootstrap.py#L65) | 4 |
| `getActorAnimCounter1` | Nicht geprüft | [`inject_actor_count_rules`](../../src/adventure_studio/scumm_bootstrap.py#L484) | 2 |
| `getActorElevation` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L806) | 4 |
| `getInventoryCount` | Nicht geprüft | [`inject_inventory_objects`](../../src/adventure_studio/scumm_bootstrap.py#L75) | 2 |
| `getObjectOwner` | Nicht geprüft | [`use_rule_guard`](../../src/adventure_studio/scumm_assets.py#L750) | 11 |
| `initActor` | Nicht geprüft | [`inject_actor_bindings`](../../src/adventure_studio/scumm_bootstrap.py#L299) | 2 |
| `initVerb` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L231) | 1 |
| `loadRoom` | Nicht geprüft | [`retarget_upstream_bootstrap`](../../src/adventure_studio/scumm_bootstrap.py#L26) | 1 |
| `lockRoom` | Nicht geprüft | [`retarget_upstream_bootstrap`](../../src/adventure_studio/scumm_bootstrap.py#L27) | 1 |
| `pickupObject` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1118) | 5 |
| `redrawVerb` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L244) | 2 |
| `setActorCostume` | Nicht geprüft | [`inject_actor_bindings`](../../src/adventure_studio/scumm_bootstrap.py#L299) | 3 |
| `setActorDirection` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L1013) | 4 |
| `setActorElevation` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L806) | 4 |
| `setActorName` | Nicht geprüft | [`inject_actor_bindings`](../../src/adventure_studio/scumm_bootstrap.py#L366) | 1 |
| `setActorStanding` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L998) | 3 |
| `setActorTalkColor` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L820) | 2 |
| `setActorTalkFrame` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L999) | 3 |
| `setActorTalkPos` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L821) | 2 |
| `setActorZClip` | Nicht geprüft | [`inject_actor_bindings`](../../src/adventure_studio/scumm_bootstrap.py#L375) | 6 |
| `setCameraAt` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1373) | 1 |
| `setCurrentActor` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L997) | 30 |
| `setCurrentVerb` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L231) | 3 |
| `setObjectClass` | Nicht geprüft | [`inject_actor_talk_bindings`](../../src/adventure_studio/scumm_bootstrap.py#L418) | 3 |
| `setObjectName` | Nicht geprüft | [`scummc_room_source.localized_name`](../../src/adventure_studio/scumm_assets.py#L1054) | 2 |
| `setObjectOwner` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1116) | 5 |
| `setVerbColor` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L234) | 2 |
| `setVerbHiColor` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L234) | 1 |
| `setVerbName` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L231) | 1 |
| `setVerbOff` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L252) | 1 |
| `setVerbOn` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L252) | 1 |
| `setVerbXY` | Nicht geprüft | [`inject_screen_language_verbs`](../../src/adventure_studio/scumm_bootstrap.py#L233) | 1 |
| `shutdown` | Nicht geprüft | [`inject_interaction_sequences`](../../src/adventure_studio/scumm_bootstrap.py#L620) | 2 |
| `startMusic` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1387) | 3 |
| `startScript2` | Nicht geprüft | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1275) | 1 |
| `stopMusic` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L851) | 2 |
| `stopScript` | Nicht geprüft | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L772) | 1 |
| `stopSound` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L1035) | 2 |
| `stopTalking` | Nicht geprüft | [`inject_interaction_sequences.playable_sequence`](../../src/adventure_studio/scumm_bootstrap.py#L1007) | 1 |
| `waitForMessage` | Nicht geprüft | [`scummc_room_source.spoken`](../../src/adventure_studio/scumm_assets.py#L1018) | 6 |

## Bereits eingeordnet (33)

| ScummC-Funktion | Stand | Erste Exportstelle | Stellen |
| --- | --- | --- | ---: |
| `actorSay` | Teilbelegt | [`scummc_room_source.say`](../../src/adventure_studio/scumm_assets.py#L976) | 3 |
| `cameraFollowActor` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1366) | 4 |
| `delaySeconds` | Teilbelegt | [`inject_interaction_sequences`](../../src/adventure_studio/scumm_bootstrap.py#L708) | 2 |
| `drawObjectAt` | Teilbelegt | [`inject_interaction_sequences.move_object_code`](../../src/adventure_studio/scumm_bootstrap.py#L739) | 1 |
| `fadeIn` | Teilbelegt | [`inject_interaction_sequences.playable_sequence`](../../src/adventure_studio/scumm_bootstrap.py#L1115) | 1 |
| `fadeOut` | Teilbelegt | [`inject_interaction_sequences.playable_sequence`](../../src/adventure_studio/scumm_bootstrap.py#L1113) | 2 |
| `getActorRoom` | Teilbelegt | [`inject_actor_room_zclip`](../../src/adventure_studio/scumm_bootstrap.py#L396) | 21 |
| `getActorWalkBox` | Teilbelegt | [`native_predicate_source`](../../src/adventure_studio/scumm_native_predicates.py#L47) | 1 |
| `getObjectState` | Teilbelegt | [`scummc_room_source.reward_source`](../../src/adventure_studio/scumm_assets.py#L1127) | 10 |
| `isSoundRunning` | Teilbelegt | [`native_predicate_source`](../../src/adventure_studio/scumm_native_predicates.py#L57) | 1 |
| `panCameraTo` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1374) | 3 |
| `putActorAt` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1353) | 7 |
| `screenEffect` | Teilbelegt | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L839) | 3 |
| `setActorAnimSpeed` | Teilbelegt | [`ActorAnimationCadenceStep.operation`](../../src/adventure_studio/scumm_actor_cadence.py#L21) | 2 |
| `setActorFollowBoxes` | Teilbelegt | [`actor_scale_operations`](../../src/adventure_studio/scumm_actor_scale.py#L21) | 2 |
| `setActorIgnoreBoxes` | Teilbelegt | [`actor_scale_operations`](../../src/adventure_studio/scumm_actor_scale.py#L22) | 3 |
| `setActorPalette` | Teilbelegt | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L816) | 2 |
| `setActorScale` | Teilbelegt | [`actor_scale_operations`](../../src/adventure_studio/scumm_actor_scale.py#L22) | 1 |
| `setActorWalkSpeed` | Teilbelegt | [`ActorWalkPaceStep.operation`](../../src/adventure_studio/scumm_actor_cadence.py#L40) | 1 |
| `setBoxFlags` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1293) | 4 |
| `setObjectState` | Teilbelegt | [`scummc_room_source.show_choice`](../../src/adventure_studio/scumm_assets.py#L1077) | 23 |
| `setRoomColor` | Teilbelegt | [`palette_action_scummc`](../../src/adventure_studio/scumm_room_palette_actions.py#L51) | 1 |
| `setRoomCycleDelay` | Teilbelegt | [`cycle_speed_scummc`](../../src/adventure_studio/scumm_room_cycle_speed.py#L31) | 1 |
| `setRoomIntensity` | Teilbelegt | [`palette_action_scummc`](../../src/adventure_studio/scumm_room_palette_actions.py#L54) | 1 |
| `setRoomPalette` | Teilbelegt | [`inject_interaction_sequences.palette_command`](../../src/adventure_studio/scumm_bootstrap.py#L605) | 1 |
| `setRoomRGBIntensity` | Teilbelegt | [`palette_action_scummc`](../../src/adventure_studio/scumm_room_palette_actions.py#L55) | 1 |
| `setShakeOff` | Abgenommen | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L842) | 2 |
| `setShakeOn` | Abgenommen | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L841) | 2 |
| `startRoom` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1251) | 5 |
| `startSound` | Teilbelegt | [`inject_interaction_sequences.instructions_for.line`](../../src/adventure_studio/scumm_bootstrap.py#L871) | 1 |
| `waitForActor` | Teilbelegt | [`inject_interaction_sequences.instructions_for`](../../src/adventure_studio/scumm_bootstrap.py#L790) | 1 |
| `waitForCamera` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1375) | 4 |
| `walkActorTo` | Teilbelegt | [`scummc_room_source`](../../src/adventure_studio/scumm_assets.py#L1370) | 3 |

