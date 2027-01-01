# Zelda Lab: Link's house

The Zelda Lab is the contained vertical slice selected from the DoIB home menu. It plays the authored village house 004 from DoIB, rendered with the normal HD-2D room, camera, lighting and HUD. It does not load or write a DoIB adventure save.

## Reused systems

- The four village pots use their existing `oPot` lift, throw, collision and `PickupObj_RevealContents` path. The lab only sets each pot's `ContentsObj` to `ItemClass.Heart`.
- The house chest is created by `Treasure_Create`, which supplies `oItem_Treasure`, its opened/raised sprite frames, its wall, room registration and normal depth sorting.
- Link approaches and opens the chest through the ordinary chest route in `__Link.gml`. `Treasure_Open` opens the lid and calls `ItemSpawn` with `ItemSpawnType.Float`.
- The Lamp uses `oItem_Lamp`, the normal raise animation, `Item_Get` and `Inventory_Add`. It occupies the Lamp slot already defined by DoIB and changes the HUD lamp picture and Link's carried lantern.

## Zelda Lab adaptations

- `NovaZeldaLab_Prepare` creates one chest with the fixed content `ItemClass.Lamp`. Because the content is not `RandomItem`, DoIB does not roll treasure, apply treasure limits or select a curse. The chest's normal `image_index == 0` gate prevents a second opening, and its raised `ItemSpawn` pickup is granted only once.
- The chest is in the clear lower-left part of the room, beneath the bed area. It is a Zelda Lab placement choice: ALttP puts its chest in the lower-right corner, but placing it beside DoIB's right-hand dining furniture left it visually cramped. The furniture stays on the right and the chest footprint does not touch it.
- The Lab skips the usual DoIB starting sword, tunic, Lamp and inventory bags, so its inventory and equipment slots begin empty. Link starts with three full hearts, as in ALttP.

## Differences from A Link to the Past

- DoIB's small chest is a 16-pixel object raised through `oItem_Treasure`; it is not a tile for tile copy of ALttP's chest. The room, furniture and the four pots are the authored DoIB house rather than ALttP's pixel room.
- The collectible is DoIB's first `ItemClass.Lamp` tier. DoIB calls that tier a Candle in its item name and pickup message, although its class is `Lamp`; it is the fixed item shown here. The second DoIB tier is called Oil Lamp. The Lab does not rename either tier or replace DoIB's item text.
- DoIB's Lamp is acquired automatically when the raised pickup finishes; ALttP shows Link holding it aloft and then places it in a dedicated action slot. In DoIB the Lamp is always active once owned rather than manually equipped or fed Magic. It still lights Link's surroundings through the normal lighting code and can light nearby torches through normal interaction. The bright village house does not make the darkness effect visible by itself.
- ALttP starts Link with three hearts. Character health uses DoIB's `Heart` and `HeartPiece` resources, so the Lab sets both to three; these are health rather than inventory items. Ordinary DoIB adventures keep their original starting health and kit.
- The Lab has only this contained house. It does not yet implement ALttP's exit, overworld, save flow, or later magic meter, so those parts of the original Lamp behaviour do not apply here.

## Validation

The validation runs used the built Windows program in a headless staging session with a fresh save folder and scripted controller presses:

- At the start Link has three `Heart` and three `HeartPiece` points. All inventory slots are empty; `Sword`, `Tunic` and `Lamp` have no owned index, and attack and defence are zero.
- The chest is closed, visible and has `ContentsObj = ItemClass.Lamp` at room coordinates `48, 192` (the footprint occupies the clear cell from `40, 176`). Link walks down and left with the D-pad, faces up under it and sees the normal `A Open` prompt.
- Pressing A changes Link to `TreasureOpening`, changes the chest from frame 0 to frame 1 and creates one `oItem_Lamp` with `Class = ItemClass.Lamp`, `Index = 0`, `Spawning = true` and `SpawnType.Float`. Its height rises from `z = 0.25` through `2.50` and `6.25` to `8`; the HD-2D frame zooms on the open chest and shows the rising flame and its light beams.
- When the float finishes, the Lamp leaves the world, Link receives DoIB's normal pickup message and the Lamp is owned at index 0 in gear slot 0. After dismissing the message Link stands again and visibly carries the lit lamp at his belt; the chest remains open. Pressing A at the open chest repeatedly creates no new pickup and does not change the single owned Lamp.
- The pot regression lifts a pot with the ordinary A interaction while the inventory is reset. Exactly one of the four pots changes to `PickedUp`, its `ContentsObj` changes from `ItemClass.Heart` to `-1`, the other three keep their hearts, and a Heart pickup appears from the normal reveal path.
- The title and in-game staging captures show the full title lettering, `PRESS ANY KEY`, the room name, button labels, `Status`, the `A Open` prompt and the complete pickup message. The native `test_draw_letters` regression passes 5 checks with a CRLF sheet.
