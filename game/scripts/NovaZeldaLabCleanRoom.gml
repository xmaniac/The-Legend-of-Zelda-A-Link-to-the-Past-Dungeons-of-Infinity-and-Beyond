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
    var _templateId = "ZeldaLabCleanRoom";
    _clean.TemplateName = _templateId;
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

// One controlled campaign for the six blue-liquid looks that remain. The engine chooses a look from Level::floor()
// (global.Level.Index) and room.is_outdoors (TemplateClass == Village && TemplateSubClass == outdoors). Setting only
// the floor would therefore be insufficient. Each fresh process creates one scenario and one clean room; the table
// names the native lower-floor block from Dungeon_Draw_Floors. Floor 0, the start floor, uses its own 94,86 block.
// kind=0 and sort=0 make the copied room non-Village/interior. Lighting stays the laboratory's neutral setting.
function NovaZeldaLab_CleanRoomStyle(_scenario) {
    var _geometry = string_copy(_scenario, 7, 5) == "geom-";
    if (string_copy(_scenario, 1, 12) != "water-style-" && !_geometry) return undefined;
    var _floor, _column, _row, _lighting_off = true;
    if (string_pos("pool", _scenario) > 0) { _floor = 1; _column = 44; _row = 4; }
    else if (string_pos("temple", _scenario) > 0) { _floor = 9; _column = 44; _row = 52; }
    else if (string_pos("sewer", _scenario) > 0) { _floor = 5; _column = 44; _row = 28; }
    else if (string_pos("prison", _scenario) > 0) { _floor = 3; _column = 44; _row = 16; }
    else if (string_pos("moat", _scenario) > 0) { _floor = 0; _column = 94; _row = 86; }
    else if (string_pos("lair", _scenario) > 0) { _floor = 11; _column = 44; _row = 64; }
    else return undefined;
    var _shape = "rect";
    if (_geometry) {
        if (string_pos("-square-", _scenario) > 0) _shape = "square";
        else if (string_pos("-irregular-", _scenario) > 0) _shape = "lake";
        else if (string_pos("-tips-", _scenario) > 0) _shape = "tips";
        else if (string_pos("-inlets-", _scenario) > 0) _shape = "inlets";
        else if (string_pos("-islands-", _scenario) > 0) _shape = "islands";
        else if (string_pos("-corners-", _scenario) > 0) _shape = "corners";
        else if (string_pos("-puddles-", _scenario) > 0) _shape = "puddles";
        else if (string_pos("-separate-", _scenario) > 0) _shape = "separate";
        else if (string_pos("-linked-", _scenario) > 0) _shape = "linked";
        else if (string_pos("-river-h-", _scenario) > 0) _shape = "river-h";
        else if (string_pos("-river-v-", _scenario) > 0) _shape = "river-v";
        else if (string_pos("-river-diag-", _scenario) > 0) _shape = "river-diag";
        else if (string_pos("-canal-narrow-", _scenario) > 0) _shape = "canal-narrow";
        else if (string_pos("-canal-wide-", _scenario) > 0) _shape = "canal-wide";
        else if (string_pos("-curve-", _scenario) > 0) _shape = "curve";
        else if (string_pos("-fork-", _scenario) > 0) _shape = "fork";
        else if (string_pos("-confluence-", _scenario) > 0) _shape = "confluence";
        else if (string_pos("-terminations-", _scenario) > 0) _shape = "terminations";
        else if (string_pos("-width-change-", _scenario) > 0) _shape = "width-change";
        else if (string_pos("-rect-", _scenario) <= 0) throw "Zelda Lab water geometry is not in the campaign table.";
        if (string_pos("-shared-", _scenario) > 0) { _column = 44; _row = 16; }
    }
    if (!_geometry && string_pos("-water", _scenario) <= 0 && string_pos("-control", _scenario) <= 0)
        throw "Zelda Lab water style needs a -control or -water scenario.";
    return {floor: _floor, column: _column, row: _row, kind: 0, sort: 0, lighting_off: _lighting_off,
            water: _geometry || string_pos("-water", _scenario) > 0, shape: _shape};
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
            if (_row == 0 && _column == 0) _gid = GetTileID(36, 77);
            else if (_row == 0 && _column == 15) _gid = GetTileID(38, 77);
            else if (_row == 9 && _column == 0) _gid = GetTileID(36, 79);
            else if (_row == 9 && _column == 15) _gid = GetTileID(38, 79);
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
    if (_shape == "diag") {
        for (var _step = 0; _step < 12; _step++) {
            if (_y == 10 + _step && _x >= 20 + _step && _x <= 22 + _step) return true;
        }
        return false;
    }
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
                    if (!_n && !_w) { _column = 36; _row = 77; }
                    else if (!_n && !_e) { _column = 38; _row = 77; }
                    else if (!_s && !_w) { _column = 36; _row = 79; }
                    else if (!_s && !_e) { _column = 38; _row = 79; }
                    else throw "Zelda Lab path union reached an unresolved opposite-edge case at " + string(_x) + "," + string(_y) + ".";
                } else {
                    if (!_n && !_w) { _column = 89; _row = 77; }
                    else if (!_n && !_e) { _column = 91; _row = 77; }
                    else if (!_s && !_w) { _column = 89; _row = 79; }
                    else if (!_s && !_e) { _column = 91; _row = 79; }
                    else throw "Zelda Lab path union reached an unresolved opposite-edge case at " + string(_x) + "," + string(_y) + ".";
                }
            } else if (_shape == "diag" && _missing == 3 && (_e || _w)) {
                // Closed ends of the diagonal strip: the only neighbour points into a straight side.
                if (_family == 35) { _column = _e ? 35 : 39; _row = 78; }
                else { _column = _e ? 88 : 92; _row = 78; }
            } else {
                throw "Zelda Lab path union reached an unresolved tip case at " + string(_x) + "," + string(_y) + ".";
            }
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_column, _row), _room.x + _x * 8, _room.y + _y * 8);
        }
    }
}

function NovaZeldaLab_CleanRoomPathSingleCore(_room) {
    var _interiorX = [37, 37, 36, 38, 37, 35, 39, 35, 39];
    var _interiorY = [78, 77, 78, 78, 79, 76, 76, 77, 77];
    for (var _row = 10; _row <= 25; _row++) {
        var _variant = (26 + _row * 2) mod 9;
        tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_interiorX[_variant], _interiorY[_variant]),
            _room.x + 26 * 8, _room.y + _row * 8);
    }
}

function NovaZeldaLab_CleanRoomPathCapTwo(_room, _family) {
    // A two-cell-wide vertical path. Edge2 is the near-vertical rounded cap: its inward normal is
    // SSE/NNE on the left and SSW/NNW on the right. Edge3 carries the straight sides.
    var _topLeft = _family == 35 ? GetTileID(36, 76) : GetTileID(89, 76);
    var _topRight = _family == 35 ? GetTileID(38, 76) : GetTileID(91, 76);
    var _bottomLeft = _family == 35 ? GetTileID(36, 80) : GetTileID(89, 80);
    var _bottomRight = _family == 35 ? GetTileID(38, 80) : GetTileID(91, 80);
    var _left = _family == 35 ? GetTileID(35, 78) : GetTileID(88, 78);
    var _right = _family == 35 ? GetTileID(39, 78) : GetTileID(92, 78);
    for (var _row = 10; _row <= 25; _row++) {
        for (var _column = 26; _column <= 27; _column++) {
            var _gid;
            if (_row == 10) _gid = _column == 26 ? _topLeft : _topRight;
            else if (_row == 25) _gid = _column == 26 ? _bottomLeft : _bottomRight;
            else _gid = _column == 26 ? _left : _right;
            tilemap_set_at_pixel(global.TMID_Water_Lower, _gid, _room.x + _column * 8, _room.y + _row * 8);
        }
    }
}

function NovaZeldaLab_CleanRoomPathCapThree(_room, _family) {
    var _interiorX = [37, 37, 36, 38, 37, 35, 39, 35, 39];
    var _interiorY = [78, 77, 78, 78, 79, 76, 76, 77, 77];
    for (var _row = 10; _row <= 25; _row++) {
        for (var _column = 25; _column <= 27; _column++) {
            var _local = _column - 25;
            var _columnGid, _rowGid;
            if (_row == 10) {
                if (_family == 35) { _columnGid = 36 + _local; _rowGid = 76; }
                else { _columnGid = 89 + _local; _rowGid = 76; }
            } else if (_row == 25) {
                if (_family == 35) { _columnGid = 36 + _local; _rowGid = 80; }
                else { _columnGid = 89 + _local; _rowGid = 80; }
            } else if (_local == 0) {
                _columnGid = _family == 35 ? 35 : 88; _rowGid = 78;
            } else if (_local == 2) {
                _columnGid = _family == 35 ? 39 : 92; _rowGid = 78;
            } else {
                var _variant = (_column + _row * 2) mod 9;
                _columnGid = _interiorX[_variant]; _rowGid = _interiorY[_variant];
            }
            tilemap_set_at_pixel(global.TMID_Water_Lower, GetTileID(_columnGid, _rowGid), _room.x + _column * 8, _room.y + _row * 8);
        }
    }
}

// The masks below only describe where a test puts water. The twelve border choices are copied in order from
// Dungeon_Draw_Water_Borders: a later interior-corner case may replace an earlier side or convex corner.
function NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x, _y) {
    if (_x < 0 || _y < 0 || _x >= 64 || _y >= 64) return false;
    if (_shape == "uniform") return true;
    if (_shape == "rect") return _x >= 8 && _x <= 23 && _y >= 6 && _y <= 19;
    if (_shape == "lake") {
        return point_distance(_x, _y, 15, 14) <= 8 || point_distance(_x, _y, 9, 12) <= 5 ||
            point_distance(_x, _y, 21, 11) <= 4 || point_distance(_x, _y, 16, 18) <= 4;
    }
    if (_shape == "channel-h") return _y >= 14 && _y <= 15 && _x >= 3 && _x <= 29;
    if (_shape == "channel-v") return _x >= 14 && _x <= 15 && _y >= 3 && _y <= 25;
    if (_shape == "bend") return (_y >= 14 && _y <= 15 && _x >= 5 && _x <= 22) || (_x >= 20 && _x <= 21 && _y >= 14 && _y <= 25);
    if (_shape == "branch") return (_y >= 15 && _y <= 16 && _x >= 3 && _x <= 29) || (_x >= 13 && _x <= 14 && _y >= 5 && _y <= 24);
    if (_shape == "narrow") return _y == 14 && _x >= 4 && _x <= 27;
    if (_shape == "square") return _x >= 10 && _x <= 21 && _y >= 8 && _y <= 19;
    if (_shape == "tips") return (_x >= 10 && _x <= 19 && _y >= 10 && _y <= 19) ||
        (_x >= 13 && _x <= 14 && _y >= 6 && _y <= 9) || (_x >= 20 && _x <= 23 && _y >= 12 && _y <= 15) ||
        (_x >= 6 && _x <= 9 && _y >= 14 && _y <= 16) || (_x >= 15 && _x <= 17 && _y >= 20 && _y <= 23);
    if (_shape == "inlets") return _x >= 6 && _x <= 25 && _y >= 6 && _y <= 23 &&
        !(_x >= 13 && _x <= 16 && _y <= 10) && !(_x >= 22 && _y >= 13 && _y <= 15) &&
        !(_x >= 10 && _x <= 11 && _y >= 19) && !(_x <= 8 && _y >= 9 && _y <= 10);
    if (_shape == "islands") return _x >= 6 && _x <= 25 && _y >= 6 && _y <= 21 &&
        point_distance(_x, _y, 12, 11) > 1.8 && point_distance(_x, _y, 19, 16) > 2.1;
    if (_shape == "corners") return (_x >= 5 && _x <= 15 && _y >= 8 && _y <= 14) ||
        (_x >= 11 && _x <= 22 && _y >= 11 && _y <= 18) || (_x >= 18 && _x <= 27 && _y >= 16 && _y <= 22);
    if (_shape == "puddles") return (_x >= 8 && _x <= 10 && _y >= 8 && _y <= 10) ||
        point_distance(_x, _y, 17, 10) <= 2.2 || (_x >= 25 && _x <= 26 && _y >= 10 && _y <= 11) || (_x == 11 && _y == 19);
    if (_shape == "separate") return (_x >= 4 && _x <= 12 && _y >= 9 && _y <= 18) || (_x >= 20 && _x <= 28 && _y >= 10 && _y <= 18);
    if (_shape == "linked") return (_x >= 4 && _x <= 11 && _y >= 10 && _y <= 17) ||
        (_x >= 20 && _x <= 27 && _y >= 10 && _y <= 17) || (_x >= 11 && _x <= 21 && _y >= 13 && _y <= 14);
    if (_shape == "river-h") return _x >= 3 && _x <= 29 && _y >= 12 && _y <= 15;
    if (_shape == "river-v") return _x >= 13 && _x <= 16 && _y >= 2 && _y <= 25;
    if (_shape == "river-diag") return _x >= 3 && _x <= 28 && _y >= 3 && _y <= 25 && abs((_x - 2) - (_y - 2)) <= 2;
    if (_shape == "canal-narrow") return _x >= 4 && _x <= 27 && _y == 14;
    if (_shape == "canal-wide") return _x >= 4 && _x <= 27 && _y >= 11 && _y <= 16;
    if (_shape == "curve") return (_x >= 4 && _x <= 18 && _y >= 13 && _y <= 16) || (_x >= 15 && _x <= 18 && _y >= 13 && _y <= 24);
    if (_shape == "fork") return (_x >= 4 && _x <= 27 && _y >= 10 && _y <= 13) || (_x >= 13 && _x <= 16 && _y >= 10 && _y <= 24);
    if (_shape == "confluence") return (_x >= 3 && _x <= 17 && _y >= 8 && _y <= 10) ||
        (_x >= 3 && _x <= 17 && _y >= 19 && _y <= 21) || (_x >= 14 && _x <= 17 && _y >= 8 && _y <= 21) ||
        (_x >= 17 && _x <= 29 && _y >= 13 && _y <= 16);
    if (_shape == "terminations") return (_x >= 7 && _x <= 24 && _y >= 11 && _y <= 15) ||
        point_distance(_x, _y, 7, 13) <= 2.3 || point_distance(_x, _y, 24, 13) <= 2.3;
    if (_shape == "width-change") return (_x >= 4 && _x <= 14 && _y >= 8 && _y <= 20) || (_x >= 14 && _x <= 28 && _y >= 13 && _y <= 15);
    return false;
}

function NovaZeldaLab_CleanRoomWaterTile(_room, _shape, _x, _y) {
    var _t = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x, _y - 1);
    var _l = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x - 1, _y);
    var _r = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x + 1, _y);
    var _b = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x, _y + 1);
    var _tl = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x - 1, _y - 1);
    var _tr = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x + 1, _y - 1);
    var _bl = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x - 1, _y + 1);
    var _br = NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x + 1, _y + 1);
    var _case = 0;
    if (!_l && !_t) _case = 1;
    if (!_t && _l && _r) _case = 2;
    if (!_t && !_r) _case = 3;
    if (!_l && _t && _b) _case = 4;
    if (!_r && _t && _b) _case = 5;
    if (!_l && !_b) _case = 6;
    if (!_b && _l && _r) _case = 7;
    if (!_r && !_b) _case = 8;
    if (!_tl && _t && _l) _case = 9;
    if (!_tr && _t && _r) _case = 10;
    if (!_bl && _b && _l) _case = 11;
    if (!_br && _b && _r) _case = 12;
    if (_case == 0) return GetTileID(86 + (_x mod 2), (((_room.y div 8) + _y) mod 2));
    switch (_case) {
        case 1: return GetTileID(86, 2);
        case 2: return GetTileID(88, 2);
        case 3: return GetTileID(87, 2);
        case 4: return GetTileID(88, 3);
        case 5: return GetTileID(89, 2);
        case 6: return GetTileID(86, 3);
        case 7: return GetTileID(89, 3);
        case 8: return GetTileID(87, 3);
        case 9: return GetTileID(90, 2);
        case 10: return GetTileID(91, 2);
        case 11: return GetTileID(90, 3);
        default: return GetTileID(91, 3);
    }
}

function NovaZeldaLab_CleanRoomWater(_room, _scenario) {
    if (string_copy(_scenario, 1, 6) != "water-") return;
    if (_scenario == "water-atlas" || _scenario == "water-grass-atlas") {
        var _columns = [86, 87, 86, 87, 86, 88, 87, 88, 89, 86, 89, 87, 90, 91, 90, 91];
        var _rows =    [0,  0,  1,  1,  2,  2,  2,  3,  2,  3,  3,  3,  2,  2,  3,  3];
        for (var _i = 0; _i < 16; _i++) tilemap_set_at_pixel(global.TMID_Water_Lower,
            GetTileID(_columns[_i], _rows[_i]), _room.x + 64 + (_i mod 4) * 40, _room.y + 56 + (_i div 4) * 40);
        return;
    }
    var _shape = _scenario;
    if (string_copy(_shape, 1, 12) == "water-earth-") _shape = string_delete(_shape, 1, 12);
    else if (string_copy(_shape, 1, 12) == "water-grass-") _shape = string_delete(_shape, 1, 12);
    else _shape = string_delete(_shape, 1, 6);
    for (var _y = 0; _y < 64; _y++) for (var _x = 0; _x < 64; _x++) {
        if (!NovaZeldaLab_CleanRoomWaterOccupied(_shape, _x, _y)) continue;
        tilemap_set_at_pixel(global.TMID_Water_Lower, NovaZeldaLab_CleanRoomWaterTile(_room, _shape, _x, _y), _room.x + _x * 8, _room.y + _y * 8);
    }
}

function NovaZeldaLab_BeginCleanRoom(_scenario) {
    var _previous = global.CurrentRoomIndex;
    if (_previous >= 0) Dungeon_RoomDeActivate(_previous);

    var _index = NovaZeldaLab_CleanRoomAdd();
    var _room = global.Level.Rooms[_index];
    var _style = NovaZeldaLab_CleanRoomStyle(_scenario);
    if (_style != undefined) {
        _room.TemplateClass = _style.kind;
        _room.TemplateSubClass = _style.sort;
        _room.Lighting = !_style.lighting_off;
        global.Level.Index = _style.floor;
    }

    for (var _map = 0; _map < array_length(global.TMID); _map++) tilemap_clear(global.TMID[_map], 0);
    if (_style != undefined) {
        for (var _fillY = 0; _fillY < _room.height; _fillY += 16)
            for (var _fillX = 0; _fillX < _room.width; _fillX += 16)
                DrawTileBlock(global.TMID_Floor_Lower, _room.x + _fillX, _room.y + _fillY, _style.column, _style.row, 2, 2);
    }
    else if (_scenario == "earth" || _scenario == "path-l-earth35" || _scenario == "path-l-earth88" || _scenario == "path-cap2-earth35" || _scenario == "path-cap3-earth35" || _scenario == "path-diag-earth35" || _scenario == "path-single-earth35" || _scenario == "path-cross-earth35" || string_pos("water-earth-", _scenario) == 1 || _scenario == "water-atlas") NovaZeldaLab_CleanRoomFillEarth(_room);
    else if (_style == undefined) NovaZeldaLab_CleanRoomFillGrass(_room);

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
    if (_scenario == "path-cross88") NovaZeldaLab_CleanRoomPathUnion(_room, "cross", 88);
    if (_scenario == "path-cross-earth35") NovaZeldaLab_CleanRoomPathUnion(_room, "cross", 35);
    if (_scenario == "path-l35") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 35);
    if (_scenario == "path-l88") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 88);
    if (_scenario == "path-l-earth35") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 35);
    if (_scenario == "path-l-earth88") NovaZeldaLab_CleanRoomPathUnion(_room, "l", 88);
    if (_scenario == "path-cap2-35") NovaZeldaLab_CleanRoomPathCapTwo(_room, 35);
    if (_scenario == "path-cap2-88") NovaZeldaLab_CleanRoomPathCapTwo(_room, 88);
    if (_scenario == "path-cap2-earth35") NovaZeldaLab_CleanRoomPathCapTwo(_room, 35);
    if (_scenario == "path-cap3-35") NovaZeldaLab_CleanRoomPathCapThree(_room, 35);
    if (_scenario == "path-cap3-88") NovaZeldaLab_CleanRoomPathCapThree(_room, 88);
    if (_scenario == "path-cap3-earth35") NovaZeldaLab_CleanRoomPathCapThree(_room, 35);
    if (_scenario == "path-diag88") NovaZeldaLab_CleanRoomPathUnion(_room, "diag", 88);
    if (_scenario == "path-diag-earth35") NovaZeldaLab_CleanRoomPathUnion(_room, "diag", 35);
    if (_scenario == "path-single-35") NovaZeldaLab_CleanRoomPathSingleCore(_room);
    if (_scenario == "path-single-earth35") NovaZeldaLab_CleanRoomPathSingleCore(_room);
    if (_scenario == "paths-both") {
        NovaZeldaLab_CleanRoomPastePathFamily(_room, 35, 76, 64, 64);
        NovaZeldaLab_CleanRoomPastePathFamily(_room, 88, 76, 192, 64);
    }
    NovaZeldaLab_CleanRoomWater(_room, _scenario);
    if (_style != undefined && _style.water) NovaZeldaLab_CleanRoomWater(_room, "water-" + _style.shape);

    global.CurrentRoomIndex = _index;
    global.TransitionRoomIndex = -1;
    global.CurrentRoom = _room;
    global.CurrentRoomX = _room.x;
    global.CurrentRoomY = _room.y;
    global.CurrentRoomW = _room.width;
    global.CurrentRoomH = _room.height;

    // Deactivating the generated starting room also hides Link, who becomes the observer of the empty room.
    instance_activate_object(oLink);
    var _waterFocus = string_copy(_scenario, 1, 6) == "water-";
    var _focusX = _waterFocus ? 128 : 256, _focusY = _waterFocus ? 112 : 256;
    var _waterFrom = environment_get_variable("ZELDA_LAB_WATER_FROM");
    if (_waterFocus && _waterFrom == "left") _focusX = 48;
    if (_waterFocus && _waterFrom == "right") _focusX = 216;
    if (_waterFocus && _waterFrom == "top") _focusY = 32;
    if (_waterFocus && _waterFrom == "bottom") _focusY = 180;
    with (oLink) {
        x = _room.x + _focusX;
        y = _room.y + _focusY;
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
