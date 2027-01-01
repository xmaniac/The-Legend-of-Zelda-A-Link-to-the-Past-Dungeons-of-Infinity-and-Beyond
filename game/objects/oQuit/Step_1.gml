if(global.NovaOpenGame != undefined && !NovaOpen_Depart()) exit;

var _LabRestart = global.ZeldaLabMode && QuitTo == 0; // the laboratory starts its own contained run again

audio_stop_all();
if(!_LabRestart) NovaTell_Quit(QuitTo);
NovaStream_Clear();

if(QuitTo == 0 && !_LabRestart) User_DelSaveData(); //another run begins
if(!_LabRestart && (QuitTo == 0 || !NovaTrail_Kept())){
	NovaStairs_End(, NovaSaved_IsOnlyHere(global.UserIndex));
	User_SaveStats();
}

Inventory_ClearAll();

Dungeon_Clear();

Dungeon_DestroyLevel();

TreasureLimiter_Reset();

instance_destroy(self);

gc_collect();

global.SaveLevel = false;
if(global.NovaOpenGame != undefined) NovaOpen_Finish();
if(_LabRestart){
	global.ZeldaLabStart = true;
	global.Continue = false;
}

switch(QuitTo){
	case 0:
		room_goto(Room_Dungeon);
		break;
	case 1:
		if(global.NovaOpenReturn != "") room_goto(Room_Menu);
		else NovaTitle_Return();
		break;
	case 2:
		game_end();
		break;

}
