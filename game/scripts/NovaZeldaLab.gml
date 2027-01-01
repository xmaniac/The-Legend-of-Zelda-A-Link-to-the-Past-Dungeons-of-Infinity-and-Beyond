// Experimental Zelda vertical slice. This mode borrows DoIB's existing room, objects, physics,
// camera, HD-2D view and input. It is not the Zelda simulation and it never loads or writes its save.

function NovaZeldaLab_DefaultLinkName() {
    return "Link";
}

function NovaZeldaLab_Begin() {

    if (global.Users[global.UserIndex].Name == "") {
        var before = global.Users[global.UserIndex].Prefs;
        global.Users[global.UserIndex] = new User_Create();
        global.Users[global.UserIndex].Name = NovaZeldaLab_DefaultLinkName();
        if (Pref.SFX < array_length(before)) global.Users[global.UserIndex].Prefs[Pref.SFX] = before[Pref.SFX];
        if (Pref.Music < array_length(before)) global.Users[global.UserIndex].Prefs[Pref.Music] = before[Pref.Music];
        if (Pref.CRT < array_length(before)) global.Users[global.UserIndex].Prefs[Pref.CRT] = before[Pref.CRT];
        if (Pref.ItemMsg < array_length(before)) global.Users[global.UserIndex].Prefs[Pref.ItemMsg] = before[Pref.ItemMsg];
        NovaButtons_SetByPlace(global.NovaButtonsByPlace);
        DungeonSeq_Init(global.UserIndex);
    }

    NovaMenu_RememberPlayer();
    global.ZeldaLabStart = true;
    global.Continue = false;
    global.SaveLevel = false;
    global.NovaExplorer = false;
    global.StartingGear = StartingGear.None;
    global.LinkCharacterIndex = LinkCharacter.Link;
    NovaChallenges_Apply(NovaChallenges_None());
    NovaCustom_Choose(LinkCharacter.Link);
    if (environment_get_variable("ZELDA_LAB_AUTOSTART") == "1") Menu_StartGame();
    else NovaMenu_Leave(Menu_StartGame, true);
}

function NovaZeldaLab_EmptyInventory() {
    // Link already exists when this mode begins and received DoIB's usual kit. Inventory_InitData is
    // the reset DoIB itself uses when another player needs a fresh bag. ALttP begins with three hearts only.
    Inventory_InitData();
    global.Inventory.ItemData[ItemClass.HeartPiece].Amount = 3;
    global.Inventory.ItemData[ItemClass.Heart].Amount = 3;
    Inventory_Update();
    Link_UpdateAttackDefence();
}

// Called after DoIB has built the normal level structure, camera, Link and HUD.
// The normal Village generator has already built every room. We select its authored House 004 and put Link on its
// open floor; no room template, tile, pot, collision or physics is replaced by the laboratory.
function NovaZeldaLab_Prepare() {
    with (oIntro) instance_destroy();

    var _cleanScenario = environment_get_variable("ZELDA_LAB_CLEAN_ROOM");
    if (_cleanScenario != "") {
        if (_cleanScenario == "1") _cleanScenario = "earth";
        NovaZeldaLab_EmptyInventory();
        NovaZeldaLab_BeginCleanRoom(_cleanScenario);
        exit;
    }

    var _targetIndex = -1;
    for (var i = 0; i < global.Level.RoomCount; i++) {
        var _candidate = global.Level.Rooms[i];
        if (_candidate.TemplateClass == RoomTemplateClass.Village &&
            _candidate.TemplateSubClass == RoomTemplateClass_Village.House &&
            _candidate.Template.id == 28645) {
            _targetIndex = i;
            break;
        }
    }
    if (_targetIndex < 0) throw "The selected DoIB village has no residential house 004.";

    NovaZeldaLab_EmptyInventory();

    // House 004 already has its outside door in the generated village's 2 x 2 residential room. Keep that
    // connection and the native house transition instead of building a second, unrelated exterior scene.
    instance_activate_object(oHouseDoor);
    var _outsideDoor = noone;
    with (oHouseDoor) {
        if (House_RoomIndex == _targetIndex) {
            _outsideDoor = id;
            break;
        }
    }
    if (_outsideDoor == noone) throw "The selected DoIB village has no exterior door for house 004.";
    var _outsideIndex = Dungeon_GetRoomIndex(_outsideDoor.x, _outsideDoor.y);
    instance_deactivate_object(oHouseDoor);

    var _house = global.Level.Rooms[_targetIndex];
    global.ZeldaLabWorld = {inside: _targetIndex, outside: _outsideIndex, door: _outsideDoor, pots: [], chest: noone,
        chestX: _house.x + 40, chestY: _house.y + 176, chestOpened: false, chestGone: false, entries: 0};

    with (oLink) {
        x = _house.x + 128;
        y = _house.y + 144;
        HitBox.x = x;
        HitBox.y = y;
        FloorLevel = GetFloorLevelID(x, y);
        layer = (FloorLevel == UPPER ? global.LayerID_Objs_Upper : global.LayerID_Objs_Lower);
        House_Inside = true;
        House_RoomIndex = _targetIndex;
        House_OldRoomIndex = _outsideIndex;
        House_X = _outsideDoor.House_X;
        House_Y = _outsideDoor.House_Y;
        // The position outside is just below the door's frame. The native exit advances 20 pixels farther down.
        House_OldX = _outsideDoor.x + 8;
        House_OldY = _outsideDoor.y;
        House_DoorInst = _outsideDoor;
        UpdateSprites();
    }
    oCamera.SetToRoomIndex(_targetIndex, true);
    Dungeon_RoomActivate(_targetIndex);
    _house.Visited = true;
    Map_UpdateExploredRooms();

    // The four interactive pots of this house hold one heart each. DoIB's normal pickup path
    // reveals each reward when the pot is lifted and clears ContentsObj so it cannot be given twice.
    var _labPots = 0;
    with (oPot) {
        if (RoomIndex != _targetIndex) continue;
        ContentsObj = ItemClass.Heart;
        array_push(global.ZeldaLabWorld.pots, {x: x - 8, y: y - 12, index: Index});
        _labPots++;
    }
    if (_labPots != 4) throw "Zelda Lab expected four interactive pots, found " + string(_labPots) + ".";

    // Keep the chest in the clear lower-left part of this authored house. DoIB's dining table remains on
    // the right, where the chest would otherwise sit too close to its furniture.
    // A fixed Lamp bypasses DoIB's random treasure selection, curses and limits. The ordinary chest
    // raises the Lamp through ItemSpawn's Float presentation and lets Link collect it through Item_Get.
    NovaZeldaLab_CreateChest();

    // Open the shared house's authored south passage with the same tile and wall cutout that Door_Create
    // uses for a bottom door. oDoor marks the native exit threshold; CheckDoors below keeps all unrelated
    // dungeon door interactions out of the laboratory.
    var _doorX = _house.x + 120;
    var _doorY = _house.y + 216;
    ClearTileBlock(global.TMID_Walls_Upper, _doorX + 8, _doorY, 2, 2);
    // Match Door_Create's bottom-door probe. oWall is placed at the tile corner, while its collider
    // reaches the doorway four pixels in; probing the corner itself can miss the wall to cut.
    var _doorWall = collision_point(_doorX + 4, _doorY + 4, oWall, false, true);
    if (_doorWall != noone) WallObj_Cutout_H(_doorWall, _doorX + 8, _doorX + 23);
    var _visualDoor = instance_create_layer(_doorX, _doorY, "ObjsDoors_Upper", oDoor);
    _visualDoor.RoomIndex = _targetIndex;
    _visualDoor.FloorLevel = UPPER;
    _visualDoor.Location = "Bottom";
    _visualDoor.Position = 7;
    _visualDoor.ConnectedRoomIndex = -1;

    Music_Play(_house.RoomSongIndex);
    global.ZeldaLabWorld.entries = 1;
    global.ZeldaLabMode = true;
    global.ZeldaLabStart = false;
    oRender.FadeIn();
}

// The laboratory keeps the original appearance of the outdoor reference rather than the village's live
// seasonal coat. These are view-only flags; they never touch DoIB's calendar or the game's dice.
function NovaZeldaLab_ExteriorLook() {
    global.NovaSnow = false;
    global.NovaFireworks = false;
    global.NovaSpring = 0;
    global.NovaSummer = 0;
    global.NovaAutumn = 0;
    global.NovaPumpkins = false;
}

// Called by oLink's native house transition in the black frame before the outside fades in.
function NovaZeldaLab_HouseExitComplete() {
    var _world = global.ZeldaLabWorld;
    if (_world == undefined) exit;
    _world.chestOpened = _world.chestOpened || (instance_exists(_world.chest) && _world.chest.image_index > 0);
    if (environment_get_variable("ZELDA_LAB_NATIVE_FLOOR_PROBE") == "1") NovaZeldaLab_InstallNativeFloorProbe(_world);
    NovaZeldaLab_ExteriorLook();
}

// DoIB removes a room's loose treasures when it deactivates that room. The laboratory therefore keeps
// the chest's recipe, like the pots' recipes, and builds a fresh closed chest only while it has not been
// opened on an earlier visit. Once Link leaves with the chest open, HouseEntered removes it for good.
function NovaZeldaLab_CreateChest() {
    var _world = global.ZeldaLabWorld;
    var _chest = Treasure_Create(_world.inside, _world.chestX, _world.chestY, ItemClass.Lamp, true);
    if (_chest == noone || !_chest.visible || _chest.ContentsObj != ItemClass.Lamp || _chest.image_index != 0)
        throw "Zelda Lab could not create its closed Lamp chest.";
    _world.chest = _chest;
}

// Called after the native transition has activated the interior and placed Link in its door frame.
// Link keeps his health, inventory and story objects. The room itself restores its four pots as a dungeon
// does. An opened chest has already been marked while leaving; it does not return on this or later entries.
function NovaZeldaLab_HouseEntered() {
    var _world = global.ZeldaLabWorld;
    if (_world == undefined || _world.inside != global.CurrentRoomIndex) exit;

    with (oPot) {
        if (RoomIndex != _world.inside) continue;
        var _potWall = WallObj;
        if (_potWall != noone && instance_exists(_potWall)) instance_destroy(_potWall);
        instance_destroy(id);
    }
    with (oItem) {
        if (RoomIndex == _world.inside) instance_destroy(id);
    }
    for (var i = 0; i < array_length(_world.pots); i++) {
        var _recipe = _world.pots[i];
        var _pot = Pot_Create(_world.inside, _recipe.x, _recipe.y, ItemClass.Heart);
        _pot.Index = _recipe.index;
    }

    if (_world.chestOpened) _world.chestGone = true;
    if (_world.chestGone) {
        if (instance_exists(_world.chest)) {
            var _chest = _world.chest;
            if (_chest.WallInst != noone && instance_exists(_chest.WallInst)) instance_destroy(_chest.WallInst);
            instance_destroy(_chest);
        }
        _world.chest = noone;
    } else {
        if (!instance_exists(_world.chest)) NovaZeldaLab_CreateChest();
        else {
            _world.chest.image_index = 0;
            _world.chest.ContentsObj = ItemClass.Lamp;
        }
    }
    _world.entries++;
}

// The ordinary CheckDoors path contains many dungeon interactions. Outside the laboratory house only its
// own already-authored door is live; the other village doors stay visible scenery.
function NovaZeldaLab_CheckHouseDoor() {
    if (!variable_global_exists("ZeldaLabWorld")) return;
    var _world = global.ZeldaLabWorld;
    if (_world == undefined || oCamera.RoomTransition != NONE) return;
    // The generated village woman starts unrelated DoIB chatter as Link passes her. Narrative events
    // belong to a later Zelda Lab phase, so keep that ambient NPC out of the laboratory exterior.
    instance_deactivate_object(oVillager_Woman);
    with (oLink) {
        if (House_Inside || State == LinkState.AutoMove || vy >= 0 || InDoor_BlockItem ||
            (ItemHolding != noone && instance_exists(ItemHolding))) exit;
        var _door = instance_place(x, y + 6, oHouseDoor);
        if (_door != noone && _door == _world.door) {
            House_DoorInst = _door;
            DoorPassage = _door.PassageArea;
            InDoorPassage = rectangle_in_rectangle(bbox_left, bbox_top, bbox_right, bbox_bottom, DoorPassage[0], DoorPassage[1], DoorPassage[2], DoorPassage[3]);
            if (_door.image_index != 2) {
                _door.image_index = 2;
                audio_play_sound(Sound_DoorOpen, 1, false);
            }
            Sword_ResetCharge();
            Link_SetAutoMove(0, -1, 0.4);
            House_RoomIndex = _door.House_RoomIndex;
            House_OldRoomIndex = global.CurrentRoomIndex;
            House_X = _door.House_X;
            House_Y = _door.House_Y;
            House_Entering = true;
            var _song = global.Level.Rooms[House_RoomIndex].RoomSongIndex;
            if (oMusic.SongPlaying_Index != _song) Music_Fade(0, SongFadeLen_House, _song);
            else Music_Fade(0.25, SongFadeLen_House);
            oRender.FadeOut();
        }
    }
}
