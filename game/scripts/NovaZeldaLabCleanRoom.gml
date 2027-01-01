// Opt-in native terrain laboratory. This runs during the initial room setup, before the HD-2D view has built
// a model, and appends a room of its own to the generated level. It never changes an authored room's data.

function NovaZeldaLab_CleanRoomAdd() {
    var _sourceIndex = global.CurrentRoomIndex;
    if (_sourceIndex < 0 || _sourceIndex >= array_length(global.Level.Rooms))
        throw "Zelda Lab clean room needs the generated starting room as a layout reference.";

    var _source = global.Level.Rooms[_sourceIndex];
    var _clean = {};
    var _names = variable_struct_get_names(_source);
    for (var _nameIndex = 0; _nameIndex < array_length(_names); _nameIndex++) {
        var _name = _names[_nameIndex];
        _clean[$ _name] = _source[$ _name];
    }

    // Reuse only the dimensions and outdoor classification of the generated shell. Identity, state and
    // activation data belong to this new room, and none of the generated room's instances lie in it.
    _clean.TemplateName = "ZeldaLabCleanRoom";
    _clean.Visited = true;
    _clean.Secret = -1;
    _clean.Water = false;
    _clean.Sand = false;
    _clean.Heat = false;
    _clean.Lighting = false;
    _clean.FairyOrGemPond = false;
    array_push(global.Level.Rooms, _clean);
    global.Level.RoomCount = array_length(global.Level.Rooms);
    return global.Level.RoomCount - 1;
}

function NovaZeldaLab_CleanRoomFillEarth(_room) {
    for (var _y = 0; _y < _room.height; _y += 16) {
        for (var _x = 0; _x < _room.width; _x += 16) {
            DrawTileBlock(global.TMID_Floor_Lower, _room.x + _x, _room.y + _y, 44, 34, 2, 2);
        }
    }
}

function NovaZeldaLab_CleanRoomFillGrass(_room) {
    for (var _y = 0; _y < _room.height; _y += 16) {
        for (var _x = 0; _x < _room.width; _x += 16) {
            DrawTileBlock(global.TMID_Floor_Lower, _room.x + _x, _room.y + _y, 94, 86, 2, 2);
        }
    }
}

function NovaZeldaLab_CleanRoomPastePathFamily(_room, _left, _top, _atX, _atY) {
    for (var _row = 0; _row < 5; _row++) {
        for (var _column = 0; _column < 5; _column++) {
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_left + _column, _top + _row),
                _room.x + _atX + _column * 8, _room.y + _atY + _row * 8);
        }
    }
}

function NovaZeldaLab_CleanRoomTileAtlas(_room, _left, _top) {
    for (var _row = 0; _row < 5; _row++) {
        for (var _column = 0; _column < 5; _column++) {
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_left + _column, _top + _row),
                _room.x + 64 + _column * 40, _room.y + 64 + _row * 40);
        }
    }
}

function NovaZeldaLab_CleanRoomPathGallery(_room, _columns, _rows) {
    for (var _index = 0; _index < array_length(_columns); _index++) {
        tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_columns[_index], _rows[_index]),
            _room.x + 48 + (_index mod 3) * 64, _room.y + 48 + (_index div 3) * 48);
    }
}

function NovaZeldaLab_CleanRoomPathCore(_room) {
    // The nine interior variants selected by TemplateObjGID.Dirt in __Dungeon_Draw_FloorObjs.gml.
    var _columns = [37, 37, 36, 38, 37, 35, 39, 35, 39];
    var _rows =    [78, 77, 78, 78, 79, 76, 76, 77, 77];
    for (var _row = 0; _row < 10; _row++) {
        for (var _column = 0; _column < 16; _column++) {
            var _variant = (_column + _row * 2) mod 9;
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_columns[_variant], _rows[_variant]),
                _room.x + 128 + _column * 8, _room.y + 120 + _row * 8);
        }
    }
}

function NovaZeldaLab_CleanRoomPathPadEdge3(_room) {
    var _interiorX = [37, 37, 36, 38, 37, 35, 39, 35, 39];
    var _interiorY = [78, 77, 78, 78, 79, 76, 76, 77, 77];
    for (var _row = 0; _row < 10; _row++) {
        for (var _column = 0; _column < 16; _column++) {
            var _gid;
            if (_row == 0 && _column == 0) _gid = GetTileID(38, 80);
            else if (_row == 0 && _column == 15) _gid = GetTileID(36, 80);
            else if (_row == 9 && _column == 0) _gid = GetTileID(38, 76);
            else if (_row == 9 && _column == 15) _gid = GetTileID(36, 76);
            else if (_row == 0) _gid = GetTileID(37, 76);
            else if (_row == 9) _gid = GetTileID(37, 80);
            else if (_column == 0) _gid = GetTileID(35, 78);
            else if (_column == 15) _gid = GetTileID(39, 78);
            else {
                var _variant = (_column + _row * 2) mod 9;
                _gid = GetTileID(_interiorX[_variant], _interiorY[_variant]);
            }
            tilemap_set_at_pixel(global.TMID_Water_Lower, _gid, _room.x + 128 + _column * 8, _room.y + 120 + _row * 8);
        }
    }
}

function NovaZeldaLab_CleanRoomPathOccupied(_shape, _x, _y) {
    if (_x < 0 || _y < 0 || _x >= 64 || _y >= 64) return false;
    if (_shape == "cross") {
        return (_y >= 18 && _y <= 22 && _x >= 16 && _x <= 45) || (_x >= 26 && _x <= 30 && _y >= 10 && _y <= 30);
    }
    return (_y >= 19 && _y <= 23 && _x >= 16 && _x <= 41) || (_x >= 16 && _x <= 20 && _y >= 9 && _y <= 23);
}

function NovaZeldaLab_CleanRoomPathUnion(_room, _shape, _family) {
    var _interiorX = [37, 37, 36, 38, 37, 35, 39, 35, 39];
    var _interiorY = [78, 77, 78, 78, 79, 76, 76, 77, 77];
    for (var _y = 0; _y < 64; _y++) {
        for (var _x = 0; _x < 64; _x++) {
            if (!NovaZeldaLab_CleanRoomPathOccupied(_shape, _x, _y)) continue;
            var _n = NovaZeldaLab_CleanRoomPathOccupied(_shape, _x, _y - 1);
            var _e = NovaZeldaLab_CleanRoomPathOccupied(_shape, _x + 1, _y);
            var _s = NovaZeldaLab_CleanRoomPathOccupied(_shape, _x, _y + 1);
            var _w = NovaZeldaLab_CleanRoomPathOccupied(_shape, _x - 1, _y);
            var _missing = (!_n) + (!_e) + (!_s) + (!_w);
            var _column, _row;
            if (_missing == 0) {
                var _variant = (_x + _y * 2) mod 9;
                _column = _interiorX[_variant];
                _row = _interiorY[_variant];
            } else if (_missing == 1) {
                if (_family == 35) {
                    if (!_n) { _column = 37; _row = 76; }
                    else if (!_e) { _column = 39; _row = 78; }
                    else if (!_s) { _column = 37; _row = 80; }
                    else { _column = 35; _row = 78; }
                } else {
                    if (!_n) { _column = 90; _row = 76; }
                    else if (!_e) { _column = 92; _row = 78; }
                    else if (!_s) { _column = 90; _row = 80; }
                    else { _column = 88; _row = 78; }
                }
            } else if (_missing == 2) {
                if (_family == 35) {
                    if (!_n && !_w) { _column = 38; _row = 80; }
                    else if (!_n && !_e) { _column = 36; _row = 80; }
                    else if (!_s && !_w) { _column = 38; _row = 76; }
                    else if (!_s && !_e) { _column = 36; _row = 76; }
                    else throw "Zelda Lab path union reached an unresolved opposite-edge case at " + string(_x) + "," + string(_y) + ".";
                } else {
                    if (!_n && !_w) { _column = 91; _row = 80; }
                    else if (!_n && !_e) { _column = 89; _row = 80; }
                    else if (!_s && !_w) { _column = 91; _row = 76; }
                    else if (!_s && !_e) { _column = 89; _row = 76; }
                    else throw "Zelda Lab path union reached an unresolved opposite-edge case at " + string(_x) + "," + string(_y) + ".";
                }
            } else {
                throw "Zelda Lab path union reached an unresolved tip case at " + string(_x) + "," + string(_y) + ".";
            }
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_column, _row), _room.x + _x * 8, _room.y + _y * 8);
        }
    }
}

function NovaZeldaLab_BeginCleanRoom(_scenario) {
    var _previous = global.CurrentRoomIndex;
    if (_previous >= 0) Dungeon_RoomDeActivate(_previous);

    var _index = NovaZeldaLab_CleanRoomAdd();
    var _room = global.Level.Rooms[_index];

    for (var _map = 0; _map < array_length(global.TMID); _map++) tilemap_clear(global.TMID[_map], 0);
    if (_scenario == "earth" || _scenario == "path-l-earth35" || _scenario == "path-l-earth88") NovaZeldaLab_CleanRoomFillEarth(_room);
    else NovaZeldaLab_CleanRoomFillGrass(_room);

    if (_scenario == "paths35") NovaZeldaLab_CleanRoomPastePathFamily(_room, 35, 76, 64, 64);
    if (_scenario == "paths88") NovaZeldaLab_CleanRoomPastePathFamily(_room, 88, 76, 64, 64);
    if (_scenario == "atlas35") NovaZeldaLab_CleanRoomTileAtlas(_room, 35, 76);
    if (_scenario == "atlas88") NovaZeldaLab_CleanRoomTileAtlas(_room, 88, 76);
    if (_scenario == "edges35") NovaZeldaLab_CleanRoomPathGallery(_room,
        [36, 38, 36, 38, 36, 38, 36, 38, 37, 39, 35, 37], [77, 77, 79, 79, 76, 76, 80, 80, 76, 78, 78, 80]);
    if (_scenario == "edges88") NovaZeldaLab_CleanRoomPathGallery(_room,
        [89, 91, 89, 91, 89, 91, 89, 91, 90, 92, 88, 90], [77, 77, 79, 79, 76, 76, 80, 80, 76, 78, 78, 80]);
    if (_scenario == "path-core35") NovaZeldaLab_CleanRoomPathCore(_room);
    if (_scenario == "path-pad35") NovaZeldaLab_CleanRoomPathPadEdge3(_room);
    if (_scenario == "path-cross35") NovaZeldaLab_CleanRoomPathUnion(_room, "cross", 35);
    if (_scenario == "path-l35") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 35);
    if (_scenario == "path-l88") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 88);
    if (_scenario == "path-l-earth35") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 35);
    if (_scenario == "path-l-earth88") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 88);
    if (_scenario == "paths-both") {
        NovaZeldaLab_CleanRoomPastePathFamily(_room, 35, 76, 64, 64);
        NovaZeldaLab_CleanRoomPastePathFamily(_room, 88, 76, 192, 64);
    }

    global.CurrentRoomIndex = _index;
    global.TransitionRoomIndex = -1;
    global.CurrentRoom = _room;
    global.CurrentRoomX = _room.x;
    global.CurrentRoomY = _room.y;
    global.CurrentRoomW = _room.width;
    global.CurrentRoomH = _room.height;

    // Deactivating the generated starting room also hides Link, who becomes the observer of the empty room.
    instance_activate_object(oLink);
    with (oLink) {
        x = _room.x + 256;
        y = _room.y + 256;
        House_OldX = x;
        House_OldY = y;
        HitBox.x = x;
        HitBox.y = y;
        House_Inside = false;
        House_RoomIndex = -1;
        House_OldRoomIndex = -1;
        FloorLevel = GetFloorLevelID(x, y);
        layer = (FloorLevel == UPPER ? global.LayerID_Objs_Upper : global.LayerID_Objs_Lower);
        UpdateSprites();
    }
    with (oCamera) {
        X = _room.x;
        Y = _room.y;
        X2 = X + CAM_W - 1;
        Y2 = Y + CAM_H - 1;
    }
    NovaZeldaLab_ExteriorLook();
    global.ZeldaLabMode = true;
    global.ZeldaLabStart = false;
    global.ZeldaLabCleanRoom = _index;
    oRender.FadeIn();
}
