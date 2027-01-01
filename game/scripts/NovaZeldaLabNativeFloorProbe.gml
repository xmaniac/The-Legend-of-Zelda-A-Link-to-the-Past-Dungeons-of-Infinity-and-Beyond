// Opt-in native renderer probe. Only ZELDA_LAB_NATIVE_FLOOR_PROBE=1 calls it after Link has left the house.
// It feeds the adapter plan into the ordinary DoIB tilemaps. It creates no mesh, shader or depth system.
function NovaZeldaLab_InstallNativeFloorProbe(_world) {
    // Native writes emitted by doib_adapter.py from IR sha256 a540db71a12634e75ef7ec2664d37c330216a9107af6558a909873b08ac2475a.
    // The single native layer is Floor_Lower. Rows are local y=336,344,352,360; columns are local x=384,392,400,408.
    // Earth uses the native (44,34) 2 x 2 pattern and grass the native (94,86) pattern; their GIDs come from doib_adapter.py.
    var _lower = [[5348, 13511, 13510, 13511], [5504, 5505, 13666, 13667], [5348, 5349, 5348, 13511], [5504, 5505, 5504, 5505]];

    var _room = global.Level.Rooms[_world.outside];
    // Same native map clearing pass as a level change, without discarding global.Level.
    for (var _map = 0; _map < array_length(global.TMID); _map++) tilemap_clear(global.TMID[_map], 0);

    // A complete native meadow gives RoomBuilder the surrounding outdoor room. The adapter's exact writes then
    // replace the 4 x 4-cell window with the original earth-and-grass triangle, all on the same native floor layer.
    for (var _y = 0; _y < _room.height; _y += 16) {
        for (var _x = 0; _x < _room.width; _x += 16) {
            DrawTileBlock(global.TMID_Floor_Lower, _room.x + _x, _room.y + _y, 94, 86, 2, 2);
        }
    }
    for (var _row = 0; _row < 4; _row++) {
        for (var _column = 0; _column < 4; _column++) {
            var _nativeX = _room.x + 384 + _column * 8, _nativeY = _room.y + 336 + _row * 8;
            var _floorGid = _lower[_row][_column];
            if (_floorGid <= 0) throw "The generated native floor plan contains an invalid GID.";
            tilemap_set_at_pixel(global.TMID_Floor_Lower, _floorGid, _nativeX, _nativeY);
        }
    }
    with (oWall) instance_destroy(id);
    instance_deactivate_object(oVillager_Woman);
    // View-only placement in this opt-in test so the real 32 x 32 px window lies in frame. It never runs in normal play.
    with (oLink) {
        x = _room.x + 432;
        y = _room.y + 376;
        // The native exit assigns these immediately after this callback and then restores them to x and y.
        House_OldX = x;
        House_OldY = y;
        HitBox.x = x;
        HitBox.y = y;
        FloorLevel = GetFloorLevelID(x, y);
        layer = (FloorLevel == UPPER ? global.LayerID_Objs_Upper : global.LayerID_Objs_Lower);
        UpdateSprites();
    }
    global.ZeldaLabWorld.nativeProbe = true;
}
