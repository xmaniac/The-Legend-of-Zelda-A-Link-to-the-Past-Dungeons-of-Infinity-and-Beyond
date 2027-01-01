// Experimental Zelda vertical slice. This mode borrows DoIB's existing room, objects, physics,
// camera, HD-2D view and input. It is not the Zelda simulation and it never loads or writes its save.

function NovaZeldaLab_Begin() {

    if (global.Users[global.UserIndex].Name == "") {
        var before = global.Users[global.UserIndex].Prefs;
        global.Users[global.UserIndex] = new User_Create();
        global.Users[global.UserIndex].Name = "Link";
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

    var _house = global.Level.Rooms[_targetIndex];
    with (oLink) {
        x = _house.x + 128;
        y = _house.y + 144;
        HitBox.x = x;
        HitBox.y = y;
        FloorLevel = GetFloorLevelID(x, y);
        layer = (FloorLevel == UPPER ? global.LayerID_Objs_Upper : global.LayerID_Objs_Lower);
        House_Inside = true;
        House_RoomIndex = _targetIndex;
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
        _labPots++;
    }
    if (_labPots != 4) throw "Zelda Lab expected four interactive pots, found " + string(_labPots) + ".";

    // Keep the chest in the clear lower-left part of this authored house. DoIB's dining table remains on
    // the right, where the chest would otherwise sit too close to its furniture.
    // A fixed Lamp bypasses DoIB's random treasure selection, curses and limits. The ordinary chest
    // raises the Lamp through ItemSpawn's Float presentation and lets Link collect it through Item_Get.
    var _labChest = Treasure_Create(_targetIndex, _house.x + 40, _house.y + 176, ItemClass.Lamp, true);
    if (_labChest == noone || !_labChest.visible || _labChest.ContentsObj != ItemClass.Lamp || _labChest.image_index != 0)
        throw "Zelda Lab could not create its closed Lamp chest.";

    // The shared house contains an open south passage. Keep it visible and non-interactive in this first contained room.
    var _doorX = _house.x + 120;
    var _doorY = _house.y + 216;
    ClearTileBlock(global.TMID_Walls_Upper, _doorX + 8, _doorY, 2, 2);
    var _doorWall = collision_point(_doorX, _doorY, oWall, false, true);
    if (_doorWall != noone) WallObj_Cutout_H(_doorWall, _doorX + 8, _doorX + 23);
    var _visualDoor = instance_create_layer(_doorX, _doorY, "ObjsDoors_Upper", oDoor);
    _visualDoor.RoomIndex = _targetIndex;
    _visualDoor.FloorLevel = UPPER;
    _visualDoor.Location = "Bottom";
    _visualDoor.Position = 7;
    _visualDoor.ConnectedRoomIndex = -1;

    Music_Play(_house.RoomSongIndex);
    global.ZeldaLabMode = true;
    global.ZeldaLabStart = false;
    oRender.FadeIn();
}
