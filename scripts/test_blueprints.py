"""Exercise compiled Whisker Clear functions on temporary editor objects only."""

import unreal as u


def cdo(name):
    path = name if name.startswith("/") else "/Script/ProjectArco." + name
    return u.get_default_object(u.load_class(None, path))


def get(obj, name):
    return obj.get_editor_property(name)


def put(obj, name, value):
    obj.set_editor_property(name, value)


def attach(obj, name, value):
    library.call_method("SetObjectPropertyByName", args=(obj, name, value))


def check(name):
    u.log("CLEARTEST " + name + " passed")


library = u.get_default_object(u.SystemLibrary)
mod = cdo("/Game/Mods/WhiskerClear/BP_MapLoad.BP_MapLoad_C")
panel_class = "/Game/Mods/WhiskerClear/WBP_Clear.WBP_Clear_C"
panel = cdo(panel_class)
# A bound delegate alone is insufficient. An empty UOverlay button at its
# default Left/Top alignment receives almost none of the player's clicks.
surface_template = u.find_object(None, panel_class + ":WidgetTree.Surface")
marks_template = u.find_object(None, panel_class + ":WidgetTree.Marks")
frame_template = u.find_object(None, panel_class + ":WidgetTree.Frame")
root = surface_template.get_parent()
assert list(root.get_all_children()) == [surface_template, marks_template, frame_template]
assert root.get_visibility() == u.SlateVisibility.SELF_HIT_TEST_INVISIBLE
assert surface_template.get_visibility() == u.SlateVisibility.VISIBLE
assert marks_template.get_visibility() == u.SlateVisibility.HIT_TEST_INVISIBLE
for layer in (surface_template, marks_template):
    slot = get(layer, "Slot")
    assert get(slot, "HorizontalAlignment") == u.HorizontalAlignment.H_ALIGN_FILL
    assert get(slot, "VerticalAlignment") == u.VerticalAlignment.V_ALIGN_FILL
edges = get(get(surface_template, "Slot"), "Padding")
assert (edges.left, edges.top, edges.right, edges.bottom) == (72, 82, 72, 108)
edges = get(get(marks_template, "Slot"), "Padding")
assert (edges.left, edges.top, edges.right, edges.bottom) == (0, 0, 0, 0)
check("map hit area and marker canvas fill their slots below the confirmation controls")

for name in ("Close", "Surface", "ConfirmBtn", "TerrainTab", "WildTab"):
    button = u.find_object(None, f"{panel_class}:WidgetTree.{name}")
    assert button and not get(button, "IsFocusable"), name
    attach(panel, name, u.new_object(u.Button))
assert not get(panel, "bIsFocusable")
for name in ("Title", "Instruction", "Status", "ExitText", "WildLabel", "TerrainLabel"):
    attach(panel, name, u.new_object(u.TextBlock))
marks = u.new_object(u.CanvasPanel)
attach(panel, "Marks", marks)
attach(mod, "Panel", panel)
controller = cdo("/Game/Code/UnrealComponents/BP_PlayerController_Play.BP_PlayerController_Play_C")
attach(mod, "Player", controller)
toggle_class = "/Game/Mods/WhiskerClear/WBP_ClearToggle.WBP_ClearToggle_C"
toggle = cdo(toggle_class)
hud_control = u.new_object(u.Button)
attach(toggle, "Toggle", hud_control)
hover = u.new_object(u.TextBlock)
attach(toggle, "HoverTitle", hover)
attach(mod, "HudButton", toggle)
mod.call_method("BindControls")
assert hud_control.on_clicked.is_bound()
assert all(get(panel, n).on_clicked.is_bound() for n in ("Close", "Surface", "ConfirmBtn", "TerrainTab", "WildTab"))
put(mod, "Enabled", True)
hud_control.on_clicked.broadcast()
assert get(mod, "Active")
assert panel.get_visibility() == u.SlateVisibility.SELF_HIT_TEST_INVISIBLE
confirm = get(panel, "ConfirmBtn")
assert confirm.get_visibility() == u.SlateVisibility.COLLAPSED
assert not u.find_object(None, f"{panel_class}:WidgetTree.BuildingBtn")
assert not u.find_object(None, f"{panel_class}:WidgetTree.BlockBtn")
check("single Clear button opens selection with no destructive tools or initial confirmation")

systems = cdo("ArcoSystems")
attach(mod, "Sys", systems)
terrain = get(systems, "m_terrain")
terrain.import_text(
    "(Origin=(X=-3,Y=5,Z=-1),Extent=(X=4,Y=2,Z=2),Cells=("
    "(TypesAndFlags=129,Health=5,Nutrients=34),(TypesAndFlags=2,Health=8),"
    "(TypesAndFlags=4,Health=4),(TypesAndFlags=160,Health=23,Rocks=8),"
    "(TypesAndFlags=1,Health=5),(TypesAndFlags=32,Health=4),"
    "(TypesAndFlags=6,Health=10),(TypesAndFlags=0,Health=0),"
    "(TypesAndFlags=64,Rocks=2),(TypesAndFlags=5,Rocks=2),"
    "(TypesAndFlags=7),(TypesAndFlags=0,Rocks=6),"
    "(TypesAndFlags=1,Health=5),(TypesAndFlags=1,Health=8),"
    "(TypesAndFlags=2,Health=3),(TypesAndFlags=0)),"
    "FarmCells=((CellIndex=4,FieldIndex=0)))")
cells = get(terrain, "Cells")
farm = cells[4]
put(farm, "FarmCellIndex", 0)
cells[4] = farm


def call(name, *args):
    return mod.call_method(name, args=args)


def pos(i):
    return u.IntVector(i % 4 - 3, (i // 4) % 2 + 5, i // 8 - 1)


for i in range(16):
    assert call("Index", pos(i)) == i
    xyz = call("DataPos", i)
    assert (xyz.x, xyz.y, xyz.z) == (i % 4, (i // 4) % 2, i // 8), (i, xyz)
for bad in (u.IntVector(-4, 5, -1), u.IntVector(1, 5, -1), u.IntVector(0, 7, 0), pos(16)):
    assert call("Index", bad) == -1
check("grid origin, edges and render slices")

kinds = [call("GroundKind", i) for i in range(16)]
assert kinds == [1, 2, 4, 8, 0, 0, 0, 0, 0, 0, 0, 8, 1, 1, 2, 0], kinds
for i in (-1, 4, 5, 6, 7, 8, 9, 10, 16):
    assert not call("ApplyGround", i, 1)
assert not call("ApplyGround", 0, 2)
assert not call("ApplyGround", 7, 0)
check("farm crops, solid blocks, stale targets, blockers and bounds rejected")

def current():
    return list(get(mod, "Targets"))


# Deliver the real button event through Pick, including the controller's
# native cursor state. No local viewport is needed before the next marker tick.
player_state = get(controller, "m_state")
surface = get(panel, "Surface")


def click_map(response, floor, plant=-1):
    ground = pos(floor)
    leaf = pos(plant)
    assert player_state.import_text(
        f"(m_cursorCastInfo=(terrainResponse={response},gridPos_terrain=(X={ground.x},Y={ground.y},Z={ground.z}),"
        f"gridPos_vegetation=(X={leaf.x},Y={leaf.y},Z={leaf.z}),worldPos_atCollision=(X=145,Y=209,Z=40)))")
    assert f"terrainResponse={response}," in player_state.export_text()
    surface.on_clicked.broadcast()


wild_tab = get(panel, "WildTab")
terrain_tab = get(panel, "TerrainTab")
assert not get(mod, "WildMode")
click_map("VegetationAndTerrain", 3, 1)
assert not current() and "Wild Resources" in str(get(panel, "Status").get_text())
wild_tab.on_clicked.broadcast()
assert get(mod, "WildMode")
click_map("VegetationAndTerrain", 3, 1)
assert current() == [1] and list(get(mod, "Kinds")) == [2], str(get(panel, "Status").get_text())
assert "berry bush?" in str(get(panel, "Title").get_text())
assert confirm.get_visibility() == u.SlateVisibility.VISIBLE
assert get(mod, "Points")[0].x == 145
assert get(cells[1], "Health") == 8
click_map("Vegetation", 3, 0)
assert current() == [0] and "wild tree?" in str(get(panel, "Title").get_text())
click_map("Terrain", 3)
assert current() == [3] and "surface rocks?" in str(get(panel, "Title").get_text())
click_map("Terrain", 16)
assert not current() and "outside" in str(get(panel, "Status").get_text())
assert confirm.get_visibility() == u.SlateVisibility.COLLAPSED
click_map("Vegetation", 3, 14)
assert current() == [14] and call("GroundKind", 14) == 2
call("CancelKey")
assert not get(mod, "Active") and not current()
call("ConfirmKey")
assert call("GroundKind", 14) == 2
hud_control.on_clicked.broadcast()
call("ConfirmKey")
assert not current() and get(mod, "Active")
click_map("Vegetation", 3, 14)
call("ConfirmKey")
assert not current() and call("GroundKind", 14) == 0 and get(cells[14], "Health") == 0
assert call("GroundKind", 1) == 2 and call("GroundKind", 3) == 8
check("surface clicks select berries, trees and rocks, Escape cancels and Enter confirms only pending selections")


def select(i, kind, multi=False):
    if call("RecordTarget", i, kind, u.Vector(i, 2, 3), multi):
        # Only object selections use dots. Terrain uses projected wireframes.
        if kind != 32:
            marks.add_child_to_canvas(u.new_object(u.Button))
        call("RefreshPrompt", "")
    assert len(current()) == len(get(mod, "Kinds")) == len(get(mod, "Points"))
    assert sum(kind != 32 for kind in get(mod, "Kinds")) == marks.get_children_count()


select(0, 1)
assert current() == [0] and "wild tree?" in str(get(panel, "Title").get_text())
assert confirm.get_visibility() == u.SlateVisibility.VISIBLE
select(1, 2, True)
select(2, 4, True)
select(1, 2, True)
assert current() == [0, 2]
assert list(get(mod, "Kinds")) == [1, 4]
assert get(mod, "Points")[1].x == 2
assert "2 selected" in str(get(panel, "Title").get_text())
select(3, 8)
assert current() == [3]
select(3, 8, True)
assert current() == [] and confirm.get_visibility() == u.SlateVisibility.COLLAPSED
select(0, 1)
get(panel, "Close").on_clicked.broadcast()
assert not get(mod, "Active") and not current() and not marks.get_children_count()
confirm.on_clicked.broadcast()
assert call("GroundKind", 0) == 1
check("normal click, additive Shift-click, toggle, marker indices and cancellation")

hud_control.on_clicked.broadcast()
select(0, 1)
select(1, 2, True)
old_health = get(cells[1], "Health")
stale = cells[1]
put(stale, "TypesAndFlags", 32)
cells[1] = stale
confirm.on_clicked.broadcast()
assert call("GroundKind", 0) == 1 and not current()
assert "Nothing cleared" in str(get(panel, "Status").get_text())
put(stale, "TypesAndFlags", 2)
cells[1] = stale
assert get(cells[1], "Health") == old_health
check("a changed target cancels the batch before any mutation")

for i in (0, 1, 2, 3, 11):
    select(i, kinds[i], True)
    assert call("GroundKind", i) == kinds[i]
assert current() == [0, 1, 2, 3, 11]
confirm.on_clicked.broadcast()
assert not current() and not marks.get_children_count()
for i in (0, 1, 2, 3, 11):
    assert call("GroundKind", i) == 0
assert get(cells[0], "TypesAndFlags") == 128
assert get(cells[0], "Nutrients") == 34
assert get(cells[0], "Health") == 0
assert get(cells[3], "Health") == 23 and get(cells[3], "TypesAndFlags") == 160
assert get(cells[3], "Rocks") == 0
assert get(cells[4], "Health") == 5 and get(cells[5], "Health") == 4
assert get(terrain, "bRequiresNavigationUpdate")
check("wild tree, berries, flax and surface rocks without terrain damage")

actor = cdo("GridActor")
get(actor, "liveFootprint").import_text("(rootPosition=(X=-3,Y=6,Z=0))")
job = u.new_object(u.load_class(None, "/Script/ProjectArco.Choppable"), outer=actor)
select(13, 1)
select(12, 1, True)
assert current() == [13, 12]
get(get(systems, "m_worldMeta"), "harvestableComponents").add(job)
assert call("HasWork", 12) and not call("HasWork", 13)
confirm.on_clicked.broadcast()
assert not current() and call("GroundKind", 13) == 1
select(12, 1)
assert not current() and get(cells[12], "Health") == 5
assert not call("StillValid", 12, 10) and not call("StillValid", 12, 11)
call("PickCell", 4, pos(13), pos(13), u.Vector(), False)
assert not current()
check("harvesting reservation cancels entire batch, actors and building modes excluded")

assert not call("HidePart", None, 0)
assert call("MaskTimbers", -1, True) == 0
assert call("MaskTimbers", 12, True) == 0
mesh = u.new_object(u.InstancedStaticMeshComponent)
mesh.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube.Cube"))
mesh.add_instance(u.Transform(location=[10, 0, 0]))
mesh.add_instance(u.Transform(location=[20, 0, 0]))
assert not call("HidePart", mesh, -1)
assert not call("HidePart", mesh, 2)
assert call("HidePart", mesh, 1)
assert mesh.get_instance_count() == 2
assert mesh.get_instance_transform(0).translation.x == 10
assert mesh.get_instance_transform(1).scale3d.x == 0
check("render slot update preserves instance IDs and neighbors")

view = cdo("/Script/SystemCore.TiledBlockTerrain")
attach(systems, "m_tiledTerrain", view)
slices = get(view, "Slices")
get(view, "Slices").resize(2)
slice_data = slices[1]
cube = u.load_asset("/Engine/BasicShapes/Cube.Cube")


def register(group, key, slot):
    meshes = get(group, "Meshes")
    if not len(meshes):
        group.import_text('(Meshes=(("/Engine/BasicShapes/Cube.Cube",())))')
    ref = get(group, "Meshes")[cube]
    put(ref, "Meshes", mesh)
    get(group, "Meshes")[cube] = ref
    group.import_text('(Locations=(((X=%s,Y=%s,Z=%s),(Mesh="/Engine/BasicShapes/Cube.Cube",Index=%s))))' % (*key, slot))


register(get(slice_data, "MineMeshes"), (1, 2, 1), 0)
slices[1] = slice_data
assert call("MaskTimbers", 4, False) == 0
assert call("MaskTimbers", 15, False) == 0
assert call("MaskTimbers", 12, False) == 1
assert mesh.get_instance_transform(0).translation.x == 10
assert call("MaskTimbers", 12, True) == 1
assert mesh.get_instance_transform(0).scale3d.x == 0
assert call("MaskTimbers", 12, False) == 0
check("adjacent mine post, half-grid coordinates and layer isolation")

get(slice_data, "PlantMeshes").resize(1)
part = get(slice_data, "PlantMeshes")[0]
mesh.add_instance(u.Transform(location=[30, 0, 0]))
register(part, (1, 1, 1), 2)
get(slice_data, "PlantMeshes")[0] = part
slices[1] = slice_data
call("HideGround", 14, 2)
assert mesh.get_instance_transform(2).translation.x == 30
assert call("ApplyGround", 13, 1)
assert mesh.get_instance_transform(2).scale3d.x == 0
check("selected plant part and adjacent plant isolation")


# Props use PropResolution times the X, Y and Z cell coordinates. Include
# both the last point on the tile and the first point on its neighbor.
put(get(view, "config"), "PropResolution", 3)
mesh.add_instance(u.Transform(location=[40, 0, 0]))
mesh.add_instance(u.Transform(location=[50, 0, 0]))
register(get(slice_data, "RockPropMeshes"), (11, 2, 3), 3)
register(get(slice_data, "RockPropWithShadowMeshes"), (8, 2, 3), 4)
slices[1] = slice_data
call("HideGround", 11, 8)
assert mesh.get_instance_transform(3).scale3d.x == 0
assert mesh.get_instance_transform(4).translation.x == 50
call("HideGround", 10, 8)
assert mesh.get_instance_transform(4).scale3d.x == 0
check("subdivided rock coordinates, both render layers and neighbor isolation")


def mod_class(name):
    return f"/Game/Mods/WhiskerClear/{name}.{name}_C"


def key(name):
    result = u.Key()
    result.import_text(name)
    assert result.export_text() == name, result.export_text()
    return result


hud = get(controller, "m_playHudClass")
toolbar = u.find_object(None, hud.get_path_name() + ":WidgetTree.toolbar")
assert toolbar and toolbar.get_class().get_name() == "BottomToolbar_C"
rows = u.find_object(None, toolbar.get_class().get_path_name() + ":WidgetTree.ToolbarEntries")
assert isinstance(rows, u.UniformGridPanel)
row_class = "/Game/UI/ToolbarRow.ToolbarRow_C"
item_class = "/Game/UI/DebugUI_Components/ToolbarItem.ToolbarItem_C"
cdo(row_class)
cdo(item_class)
assert isinstance(u.find_object(None, row_class + ":WidgetTree.toolbarButtonsRow"), u.HorizontalBox)
holder = u.find_object(None, item_class + ":WidgetTree.ButtonOverlay")
icon = u.find_object(None, item_class + ":WidgetTree.Icon")
assert isinstance(holder.get_parent(), u.Overlay)
assert isinstance(icon, u.Image) and not call("IsBulldoze", icon)
definition = u.load_object(None, "/Game/Data/ToolbarDefinitions.ToolbarDefinitions")
assert definition and "main" in [str(k) for k in definition.get_row_names()]
trash = u.load_object(None, "/Game/Assets/Icons/icons8-trash-can-64.icons8-trash-can-64")
image = u.new_object(u.Image)
image.set_brush_from_texture(trash)
assert call("IsBulldoze", image)
overlay = u.new_object(u.Overlay)
original = u.new_object(u.Overlay)
extra = u.new_object(u.Button)
overlay.add_child(original)
call("PlaceBesideBulldoze", overlay, original, extra)
assert overlay.get_children_count() == 2 and overlay.get_child_at(0) == original
slot = get(extra, "Slot")
assert get(slot, "Padding").left == 80
assert get(get(original, "Slot"), "HorizontalAlignment") == u.HorizontalAlignment.H_ALIGN_LEFT
assert get(slot, "HorizontalAlignment") == u.HorizontalAlignment.H_ALIGN_LEFT
assert get(slot, "VerticalAlignment") == u.VerticalAlignment.V_ALIGN_CENTER
check("bottom toolbar row, original trash icon and adjacent Clear button")

toggle_class = mod_class("WBP_ClearToggle")
assert not get(toggle, "bIsFocusable")
assert not get(u.find_object(None, toggle_class + ":WidgetTree.Toggle"), "IsFocusable")
button = u.find_object(None, toggle_class + ":WidgetTree.Toggle")
tile = u.find_object(None, toggle_class + ":WidgetTree.Frame")
glyph = u.find_object(None, toggle_class + ":WidgetTree.Glyph")
clean = u.find_object(None, toggle_class + ":WidgetTree.CleanIcon")
assert not u.find_object(None, toggle_class + ":WidgetTree.Caption")
assert not u.find_object(None, toggle_class + ":WidgetTree.Label")
assert get(tile, "WidthOverride") == get(tile, "HeightOverride") == 64
assert get(glyph, "WidthOverride") == get(glyph, "HeightOverride") == 45
assert get(get(clean, "Brush"), "ResourceObject").get_name() == "icons8-clean-100"
assert get(get(clean, "Brush"), "TintColor").export_text() == get(get(icon, "Brush"), "TintColor").export_text()
back = u.find_object(None, item_class + ":WidgetTree.bgIcon")
stone = get(back, "Brush")
for state in ("Normal", "Hovered", "Pressed"):
    brush = get(get(button, "WidgetStyle"), state)
    assert get(brush, "ResourceObject") == get(stone, "ResourceObject"), state
    if state == "Normal":
        assert get(brush, "TintColor").export_text() == get(stone, "TintColor").export_text()
title = u.find_object(None, toggle_class + ":WidgetTree.HoverTitle")
native = u.find_object(None, item_class + ":WidgetTree.LabelDisplay")
assert title.get_visibility() == u.SlateVisibility.COLLAPSED
assert str(title.get_text()) == "Whisker Clear" and not str(get(button, "ToolTipText"))
assert get(title, "Justification") == get(native, "Justification")
for field in ("Font", "ColorAndOpacity"):
    a, b = get(title, field).export_text(), get(native, field).export_text()
    assert a == b, (a, b)
layout = get(get(title, "Slot"), "LayoutData")
assert layout.anchors.minimum.x == layout.anchors.maximum.x == 0.5
assert layout.alignment.x == 0.5 and layout.alignment.y == 1 and layout.offsets.top == -20
hud_control.on_hovered.broadcast()
assert hover.get_visibility() == u.SlateVisibility.HIT_TEST_INVISIBLE
hud_control.on_unhovered.broadcast()
assert hover.get_visibility() == u.SlateVisibility.COLLAPSED
check("hover label matches the original toolbar text style and hides on mouse leave")
assert not call("Available", key("Enter"), key("B"))
assert not call("Available", key("Escape"), key("B"))
assert call("Available", key("F7"), key("B"))
assert call("Available", key("K"), key("B"))
assert not call("Available", key("B"), key("B"))
assert not call("Available", key("K"), key("K"))
assert not call("Available", key("Delete"), key("B"))
assert not call("Available", u.Key(), key("B"))
check("native icon and frame, input focus and reserved shortcut handling")

settings = "/Game/UI/ArcoViews/SettingsView.SettingsView_C"
cdo(settings)
entries = u.find_object(None, settings + ":WidgetTree.keybindEntries")
assert entries and isinstance(entries.get_parent(), u.ScrollBox)
assert entries.get_parent().get_parent().get_name() == "keybindTab"
binding = cdo(mod_class("WBP_ClearBinding"))
assert get(binding, "OptionId") == "settings.keybind.WhiskerClear"
assert u.find_object(None, mod_class("WBP_ClearBinding") + ":WidgetTree.Rebind")
assert cdo(mod_class("BP_Startup")) and cdo(mod_class("BP_MainMenuLoad"))
check("game Keybindings scroll host, settings row and mod entry points")

assert cdo(mod_class("WBP_ClearMark"))
put(mod, "CanUseShortcut", True)
call("CheckShortcut", True, True)
assert not get(mod, "Active")
call("CheckShortcut", True, False)
assert not get(mod, "Active")
call("CheckShortcut", False, False)
call("CheckShortcut", False, True)
assert get(mod, "Active")
put(mod, "CanUseShortcut", False)
call("CheckShortcut", True, True)
assert get(mod, "Active")
check("shortcut press, hold, quick tap and disabled shortcut")
put(mod, "CanUseShortcut", True)
call("CheckAltClear", False, False, False)
call("CheckAltClear", True, True, False)
assert not get(mod, "Active")
call("CheckAltClear", True, False, False)
call("CheckAltClear", False, False, False)
call("CheckAltClear", True, True, True)
call("CheckAltClear", True, False, False)
assert not get(mod, "Active")
call("CheckAltClear", False, False, False)
call("CheckAltClear", False, True, False)
assert get(mod, "Active")
put(mod, "CanUseShortcut", False)
check("Alt+C toggle, hold, extra modifiers and quick tap")
terrain_tab.on_clicked.broadcast()
assert not get(mod, "WildMode") and not current()
# An unmarked, exposed block at the center of a 3 x 3 x 4 grid. Exercise
# the real game prefab and use transient actors for the occupancy checks.
mine_template = cdo("/Game/GridActors/Mine/MineIndicator.MineIndicator_C")
component_template = u.find_object(None, mine_template.get_class().get_path_name() + ":Choppable_GEN_VARIABLE")
assert get(component_template, "bMineable")
terrain.import_text("(Origin=(X=-2,Y=10,Z=-1),Extent=(X=3,Y=3,Z=4))")
cells = get(terrain, "Cells")
cells.resize(36)
for i in range(36):
    cell = cells[i]
    cell.import_text("(TypesAndFlags=0,Health=0,WaterHeight=0,Rocks=0)")
    put(cell, "DecayCellIndex", -1)
    put(cell, "FarmCellIndex", -1)
    if i < 18:
        put(cell, "TypesAndFlags", 160)
        put(cell, "Health", 42)
    cells[i] = cell


def change_cell(i, **fields):
    cell = cells[i]
    for field, value in fields.items():
        put(cell, field, value)
    cells[i] = cell


def grid_actor(key, x=-1, y=11, z=0):
    result = u.new_object(u.load_class(None, "/Script/ProjectArco.GridActor"))
    get(result, "PrefabInfo").import_text(f'(prefabKey="{key}")')
    get(result, "liveFootprint").import_text(f"(Cells=(),IsRelative=False,rootPosition=(X={x},Y={y},Z={z}))")
    return result


def mining_job(owner):
    result = u.new_object(u.load_class(None, "/Script/ProjectArco.Choppable"), outer=owner)
    put(result, "bMineable", True)
    return result


columns = get(terrain, "Cells2D")
columns.resize(9)
for i in range(len(columns)):
    column = columns[i]
    for name, val in dict(SurfaceHeight=1, NutrientLimit=i + 40, NutrientLimitOverflow=3,
                          Beach=0, WaterEnclosureIndex=-1, Salinity=0, WaterDepth=0, Fish=0,
                          FishLimit=6, DesalinationCellIndex=-1, ModifiedFishLimit=4).items():
        put(column, name, val)
    columns[i] = column
assert call("SurfaceMatches", 13)

# One rectangle over two elevations. Wild plants live above solid cells.
wild_tab.on_clicked.broadcast()
assert not get(mod, "ClearNativeReady")
call("PickCell", 2, pos(0), call("WorldCell", 13), u.Vector(), False)
assert not current()
for i, flag in ((18, 129), (19, 130), (21, 132), (22, 160), (31, 129), (23, 134)):
    change_cell(i, TypesAndFlags=flag, Health=5)
column = columns[4]
put(column, "SurfaceHeight", 2)
columns[4] = column
# During capture the controller may still report the press. Drive the
# same ray and endpoint code as TrackStroke, before any release callback.
put(get(view, "config"), "Scale", 0.5)
put(get(view, "config"), "Offset", u.Vector(25, 25, 25))
def ray(x, y, z=200, dx=0, dy=0, dz=-1):
    return call("RayColumn", u.Vector(x, y, z), u.Vector(dx, dy, dz))
assert ray(-75, 525) == 9
assert ray(25, 575) == 14
assert ray(-25, 575) == 22
assert ray(-110, 525) == -1 and ray(-75, 525, dz=0) == -1
assert ray(-75, 525, dx=0.5) == 10
assert ray(25, 525, dx=-0.5) == 10
assert ray(-75, 575, dx=0.45) == 22  # side of higher neighbor
assert ray(-75, 475, dy=0.5) == 9
assert ray(-75, 625, dy=-0.5) == 12
for key, value in dict(StrokeHeld=True, StrokeMoved=True, StrokeStart=9, StrokeEnd=-1,
                       StrokeKeep=0, StrokeDepth=127).items():
    put(mod, key, value)
call("PreviewEndpoint", ray(-25, 525))
assert current() == [18, 19] and get(mod, "WiresDirty")
call("PreviewEndpoint", ray(25, 575))
assert current() == [18, 19, 21, 31] and get(mod, "StrokeHeld")
call("PreviewEndpoint", ray(-75, 525))
assert current() == [18]
call("PreviewEndpoint", ray(25, 575))
put(mod, "StrokeHeld", False)
put(mod, "StrokeMoved", False)
check("held pointer changes selection before release across slopes and negative grid origins")
assert current() == [18, 19, 21, 31], current()
assert not len(get(mod, "BlockStamps"))
assert list(get(mod, "Kinds")) == [1, 2, 4, 1]
for key, value in dict(StrokeStart=9, StrokeEnd=14, StrokeDepth=127, StrokeKeep=0, CanAdjustDepth=True).items():
    put(mod, key, value)
call("AdjustStrokeDepth", -1)
assert current() == [18, 19, 21], current()
call("AdjustStrokeDepth", 1)
assert current() == [18, 19, 21, 31]
call("PreviewStroke", 14, 9, 127, 0)
assert current() == [18, 19, 21, 31]
call("PreviewStroke", 9, 10, 127, 0)
call("PreviewStroke", 10, 13, 127, 2)
assert current() == [18, 19, 31], current()
terrain_tab.on_clicked.broadcast()
assert not current() and not get(mod, "CanAdjustDepth")
assert confirm.get_visibility() == u.SlateVisibility.COLLAPSED
call("ConfirmKey")
assert call("GroundKind", 18) == 1
wild_tab.on_clicked.broadcast()
busy = grid_actor("harvest", -1, 10, 1)
reserved = u.new_object(u.load_class(None, "/Script/ProjectArco.Choppable"), outer=busy)
jobs = get(get(systems, "m_worldMeta"), "harvestableComponents")
jobs.add(reserved)
call("PreviewStroke", 9, 14, 127, 0)
assert current() == [18, 21, 31], current()
change_cell(21, TypesAndFlags=128)
call("ConfirmKey")
assert not current() and call("GroundKind", 18) == 1
change_cell(21, TypesAndFlags=132)
call("PreviewStroke", 9, 14, 127, 0)
call("ConfirmKey")
assert not current() and all(call("GroundKind", i) == 0 for i in (18, 21, 31))
assert call("GroundKind", 19) == 2 and get(cells[22], "TypesAndFlags") == 160
assert get(columns[4], "SurfaceHeight") == 2 and get(cells[23], "TypesAndFlags") == 134
jobs.discard(reserved)
for i in (18, 19, 21, 22, 31, 23):
    change_cell(i, TypesAndFlags=0, Health=0)
put(column, "SurfaceHeight", 1)
columns[4] = column
terrain_tab.on_clicked.broadcast()
check("wild tab, rectangle, elevation wheel, Shift overlap, reservation and terrain isolation")
column = columns[4]
for z in (0, 2, 32, 63, 255):
    put(column, "SurfaceHeight", z)
    columns[4] = column
    assert not call("Exposed", 13)
put(column, "SurfaceHeight", 1)
put(column, "WaterDepth", 1)
columns[4] = column
assert not call("Exposed", 13)
put(column, "WaterDepth", 0)
columns[4] = column
assert call("SurfaceMatches", 13)
check("stale column heights and standing water rejected")

meta = get(systems, "m_worldMeta")
orders = get(meta, "mineHarvestables")
ladders = get(meta, "ladders")
indicator = grid_actor("MineIndicator")
mine = mining_job(indicator)
initial_time = get(mine, "currentChopTimeRemaining")
point = call("WorldCell", 13)
assert (point.x, point.y, point.z) == (-1, 11, 0)
assert call("Exposed", 13)
for invalid in (-1, 4, 22, 31, 36):
    assert not call("Exposed", invalid)
for i, field, value in ((4, "TypesAndFlags", 0), (22, "TypesAndFlags", 32),
                         (31, "TypesAndFlags", 32), (22, "TypesAndFlags", 5),
                         (22, "TypesAndFlags", 1), (13, "TypesAndFlags", 96),
                         (13, "Rocks", 2), (13, "Health", 0), (22, "WaterHeight", 1),
                         (13, "WaterHeight", 1)):
    original = get(cells[i], field)
    change_cell(i, **{field: value})
    assert not call("Exposed", 13), (i, field, value)
    change_cell(i, **{field: original})
assert call("Exposed", 13)
check("only exposed dry blocks with a solid base and a clear column are eligible")

put(get(view, "config"), "Scale", 0.5)
for key, value in dict(StrokeHeld=True, StrokeMoved=True, StrokeStart=12, StrokeEnd=-1,
                       StrokeKeep=0, StrokeDepth=1).items():
    put(mod, key, value)
call("PreviewEndpoint", ray(-25, 575))
assert current() == [12, 13] and get(mod, "StrokeHeld")
call("PreviewEndpoint", ray(25, 575))
put(mod, "StrokeHeld", False)
put(mod, "StrokeMoved", False)
assert current() == [12, 13, 14], current()
call("PreviewStroke", 12, 13, 1, 0)
assert current() == [12, 13], current()
call("PreviewStroke", 14, 12, 1, 2)
assert current() == [12, 13, 14], current()
call("CancelPending")
check("horizontal preview fills the middle, retracts and preserves Shift selections")

orders.add(mine)
select(13, 32)
assert not current() and get(cells[13], "Health") == 42
assert "Mine order" in str(get(panel, "Status").get_text())
orders.discard(mine)
# Check a real terrain click routed through the map surface. There is no
# Mine order and the game has no live viewport in the editor commandlet.
assert player_state.import_text(
    "(m_cursorCastInfo=(terrainResponse=Terrain,gridPos_terrain=(X=-1,Y=11,Z=0),"
    "worldPos_atCollision=(X=-25,Y=575,Z=50)))")
surface.on_clicked.broadcast()
assert current() == [13] and "terrain block" in str(get(panel, "Title").get_text()), (
    current(), str(get(panel, "Title").get_text()), str(get(panel, "Status").get_text()))
assert "TEST SAVE ONLY" in str(get(panel, "Status").get_text())
call("RefreshPrompt", "Another target is not valid.")
assert "TEST SAVE ONLY" in str(get(panel, "Status").get_text())
call("CancelKey")
assert not current() and get(cells[13], "Health") == 42 and not len(get(mod, "BlockStamps"))
hud_control.on_clicked.broadcast()
select(13, 32)
orders.add(mine)
call("ConfirmBatch", [], [], 50.0)
assert not current() and not len(get(mod, "BlockStamps"))
assert get(cells[13], "Health") == 42 and get(mine, "currentChopTimeRemaining") == initial_time
orders.discard(mine)
check("an unmarked block uses normal selection and warning, Escape and new orders cancel safely")

ladder = grid_actor("miningLadder", -2, 11, 1)
child = grid_actor("miningladder_child", -1, 12, 0)
far = grid_actor("miningLadder", 5, 11, 1)
ladders.add(far)
assert call("Exposed", 13)
worker = u.new_object(u.load_class(None, "/Script/ProjectArco.Prototype_Agent"))
get(worker, "m_state").import_text("(position=(X=-25,Y=575,Z=50))")
assert not call("AreaClear", 13, [far], [worker], 50.0)
get(worker, "m_state").import_text("(position=(X=215,Y=575,Z=50))")
assert call("AreaClear", 13, [far], [worker], 50.0)
assert not call("AreaClear", 13, [child], [worker], 50.0)
assert not call("AreaClear", 13, [grid_actor("warehouse", -1, 11, 1)], [worker], 50.0)
assert not call("AreaClear", 13, [indicator], [worker], 50.0)
assert not call("AreaClear", 13, [far], [], 50.0)
select(13, 32)
ladders.add(ladder)
assert not call("Exposed", 13)
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and get(cells[13], "Health") == 42
ladders.discard(ladder)
select(13, 32)
change_cell(13, Health=41)
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and get(cells[13], "Health") == 41
change_cell(13, Health=42)
check("ladder proximity, changed blocks, structures and Whiskers protect the target")


def snapshot():
    return [c.export_text() for c in cells], [c.export_text() + f";z={get(c, 'SurfaceHeight')}" for c in columns]


def changed(before, after):
    return [[i for i, pair in enumerate(zip(x, y)) if pair[0] != pair[1]]
            for x, y in zip(before, after)]


put(terrain, "bRequiresNavigationUpdate", False)
before = snapshot()
select(13, 32)
select(12, 32, True)
assert current() == [13, 12]
call("ConfirmBatch", [grid_actor("house", -2, 11, 1)], [worker], 50.0)
assert not current() and snapshot() == before and not get(terrain, "bRequiresNavigationUpdate")
assert get(mod, "ClearCutSequence") == get(mod, "ClearCutAck") == 0 and not list(get(mod, "ClearCutCells"))
select(13, 32)
assert snapshot() == before
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and not len(get(mod, "BlockStamps"))
assert get(terrain, "bRequiresNavigationUpdate") and "reload" in str(get(panel, "Status").get_text()).lower()
assert changed(before, snapshot()) == [[13], [4]], changed(before, snapshot())
assert get(mod, "ClearCutSequence") == 1 and list(get(mod, "ClearCutCells")) == [13]
assert get(cells[13], "TypesAndFlags") == 152 and get(cells[13], "Health") == 0
assert get(cells[13], "FarmCellIndex") == get(cells[13], "PollutionCellIndex") == -1
decays = get(terrain, "DecayCells")
assert len(decays) == 1 and get(cells[13], "DecayCellIndex") == 0
assert get(decays[0], "CellIndex") == 13 and get(decays[0], "MineAge") == 255
location = get(decays[0], "DataLocation")
assert (location.x, location.y, location.z) == (1, 1, 1), location
assert get(columns[4], "SurfaceHeight") == 0
assert get(columns[4], "WaterEnclosureIndex") == get(columns[4], "DesalinationCellIndex") == -1
assert columns[4].export_text() == before[1][4].split(";z=")[0].replace("SurfaceHeight=1,", "SurfaceHeight=0,")
assert not call("Exposed", 13)
assert len(ladders) == 1 and far in ladders
check("direct deletion changes one cell and its surface height only, blocked batches are atomic")

before = snapshot()
select(12, 32)
select(14, 32, True)
call("ConfirmBatch", [far], [worker], 50.0)
assert changed(before, snapshot()) == [[12, 14], [3, 5]]
assert not current() and not len(get(mod, "BlockStamps"))
assert get(mod, "ClearCutSequence") == 2 and list(get(mod, "ClearCutCells")) == [13, 12, 14]
put(mod, "ClearCutAck", 2)
select(11, 32)
call("ConfirmBatch", [far], [worker], 50.0)
assert get(mod, "ClearCutSequence") == 3 and list(get(mod, "ClearCutCells")) == [11]
get(mod, "ClearCutCells").resize(1024)
select(15, 32)
call("ConfirmBatch", [far], [worker], 50.0)
assert get(mod, "ClearCutSequence") == 4 and list(get(mod, "ClearCutCells")) == [15]
check("terrain signal preserves unacknowledged batches and resets after acknowledgement or backlog limit")
select(10, 32)
assert current() == [10]
call("OptionChanged", "WhiskerClear.Enabled", "Off")
assert not len(get(mod, "BlockStamps")) and get(cells[10], "Health") == 42
assert get(mod, "ClearCutSequence") == 4 and list(get(mod, "ClearCutCells")) == [15]
check("Shift-selected columns independently lower by one, disabling cancels pending edits")


put(mod, "Enabled", True)
hud_control.on_clicked.broadcast()
# Raise one column of the same 3 x 3 grid. A cut must include its cap
# before its next layer, including when another column is interleaved.
change_cell(28, Nutrients=117)
change_cell(19, TypesAndFlags=160, Health=42)
column = columns[1]
put(column, "SurfaceHeight", 2)
columns[1] = column
assert call("ColumnTop", 10) == 19 and not call("Exposed", 10)
side = call("WorldCell", 10)
call("PickCell", 2, side, side, u.Vector(), False)
assert current() == [19], current()
call("CancelPending")
select(19, 32)
select(10, 32, True)
assert current() == [19], "depth must require the companion"
put(mod, "ClearNativeReady", True)
select(9, 32, True)
select(10, 32, True)
assert current() == [19, 9, 10]
select(19, 32, True)
assert current() == [9] and len(get(mod, "BlockStamps")) == 1
select(19, 32)
select(10, 32, True)
change_cell(10, WaterHeight=1)
before = snapshot()
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and snapshot() == before and get(mod, "ClearCutSequence") == 4
change_cell(10, WaterHeight=0)
select(19, 32)
select(10, 32, True)
assert current() == [19, 10]
put(mod, "ClearNativeReady", False)
before = snapshot()
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and snapshot() == before
put(mod, "ClearNativeReady", True)
put(mod, "ClearCutAck", 4)
call("PreviewStroke", 19, 19, 2, 0)
assert current() == [19, 10], current()
call("ConfirmBatch", [far], [worker], 50.0)
assert changed(before, snapshot()) == [[10, 19], [1]]
assert [get(cells[i], "Nutrients") for i in (28, 19, 10)] == [117, 0, 0]
assert len(decays) == 7, len(decays)
for i in (13, 12, 14, 11, 15, 19, 10):
    record = decays[get(cells[i], "DecayCellIndex")]
    assert get(record, "CellIndex") == i and get(record, "MineAge") == 255
assert get(columns[1], "SurfaceHeight") == 0 and not current()
assert get(mod, "ClearCutSequence") == 5 and list(get(mod, "ClearCutCells")) == [19, 10]
assert str(get(panel, "Status").get_text()) == "Cleared 2."
put(mod, "ClearNativeReady", False)
check("top-down cuts preserve neighbors, prune dependent selections, and reject stale water or missing companion")
# Two deposits like those above the test ledge. Clear only immediate surface
# rocks, never a higher object, and require the preview count to still match.
put(mod, "ClearNativeReady", True)
change_cell(18, Rocks=2)
change_cell(25, Rocks=7)
change_cell(27, Rocks=1)
assert not call("Exposed", 9)
change_cell(27, Rocks=0)
select(9, 32)
assert current() == [9] and "surface rocks" in str(get(panel, "Title").get_text())
change_cell(18, Rocks=3)
before = snapshot()
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and snapshot() == before
select(9, 32)
select(25, 8, True)
select(16, 32, True)
assert current() == [9, 25, 16]
call("ConfirmBatch", [far], [worker], 50.0)
assert changed(before, snapshot()) == [[9, 16, 18, 25], [0, 7]]
assert get(cells[18], "Rocks") == get(cells[25], "Rocks") == 0
assert "Cleared 3." in str(get(panel, "Status").get_text())
put(mod, "ClearNativeReady", False)
check("surface rocks are disclosed, revalidated, and cleared alongside terrain and explicit selections")

# Rebuild two complete rows two levels high with solid support on layer zero.
decays.clear()
for col_idx in range(6):
    for z in (1, 2):
        change_cell(col_idx + z * 9, TypesAndFlags=160, Health=42, DecayCellIndex=-1)
    column = columns[col_idx]
    put(column, "SurfaceHeight", 2)
    columns[col_idx] = column
rectangle = [21, 12, 22, 13, 23, 14]
before = snapshot()
call("PreviewStroke", 21, 23, 2, 0)
assert not current(), "rectangles require native refresh"
put(mod, "ClearNativeReady", True)
volume = [18, 9, 19, 10, 20, 11] + rectangle
call("PreviewStroke", 18, 23, 1, 0)
assert current() == volume[::2], current()
for field, value in dict(StrokeStart=18, StrokeEnd=23, StrokeKeep=0, StrokeDepth=1, CanAdjustDepth=True).items():
    put(mod, field, value)
call("AdjustStrokeDepth", 1)
assert get(mod, "StrokeDepth") == 2 and current() == volume, current()
assert "3 x 2 x 2" in str(get(panel, "Instruction").get_text())
assert "12 selected" in str(get(panel, "Title").get_text())
call("AdjustStrokeDepth", -1)
assert get(mod, "StrokeDepth") == 1 and current() == volume[::2], current()
call("AdjustStrokeDepth", -1)
assert get(mod, "StrokeDepth") == 1 and current() == volume[::2], current()
call("PreviewStroke", 23, 18, 2, 0)
assert current() == [23, 14, 22, 13, 21, 12, 20, 11, 19, 10, 18, 9], current()
call("PreviewStroke", 18, 21, 1, 0)
assert current() == [18, 21], current()
call("CancelPending")
call("AdjustStrokeDepth", 1)
assert not current() and snapshot() == before
check("3x2 surface fills every column, depth grows and shrinks, reverse drag and cancellation")
call("PreviewStroke", 21, 23, 2, 0)
assert current() == rectangle, current()
assert len(get(mod, "Points")) == len(get(mod, "BlockStamps")) == 6
call("PreviewStroke", 21, 22, 2, 0)
assert current() == rectangle[:4] and len(get(mod, "BlockStamps")) == 4
call("PreviewStroke", 21, 23, 1, 0)
assert current() == [21, 22, 23]
call("PreviewStroke", 23, 21, 2, 0)
assert current() == [23, 14, 22, 13, 21, 12], current()
call("CancelPending")
assert snapshot() == before
select(17, 32)
call("PreviewStroke", 21, 23, 2, 1)
assert current() == [17] + rectangle
call("PreviewStroke", 21, 22, 2, 1)
assert current() == [17] + rectangle[:4]
change_cell(13, WaterHeight=1)
call("PreviewStroke", 21, 23, 2, 1)
assert current() == [17, 21, 12, 23, 14] and len(get(mod, "BlockStamps")) == 5, current()
assert list(get(mod, "SkippedColumns")) == [13]
assert get(mod, "StrokeBlocked") == 13
call("CancelPending")
assert get(mod, "StrokeBlocked") == -1
change_cell(13, WaterHeight=0)
assert snapshot() == before
check("rectangles preview both ways, retract, keep Shift targets and reject partial cuts")

# A lowered cap follows the surface. A cut through its base must be rejected.
change_cell(22, TypesAndFlags=152, Health=0)
column = columns[4]
put(column, "SurfaceHeight", 1)
columns[4] = column
call("PreviewStroke", 18, 23, 1, 0)
assert current() == [18, 19, 20, 21, 13, 23], current()
call("PreviewStroke", 18, 23, 2, 0)
assert current() == [18, 9, 19, 10, 20, 11, 21, 12, 23, 14], current()
assert list(get(mod, "SkippedColumns")) == [4]
call("CancelPending")
put(column, "SurfaceHeight", 2)
columns[4] = column
change_cell(22, TypesAndFlags=160, Health=42)
assert snapshot() == before
check("uneven terrain follows each surface and rejects excavation through the map base")

sequence = get(mod, "ClearCutSequence")
put(mod, "ClearCutAck", sequence)
call("PreviewStroke", 18, 23, 2, 0)
change_cell(14, Health=41)
stale_rectangle = snapshot()
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and snapshot() == stale_rectangle and get(mod, "ClearCutSequence") == sequence
change_cell(14, Health=42)
call("PreviewStroke", 18, 23, 2, 0)
call("ConfirmBatch", [far], [worker], 50.0)
assert not current() and changed(before, snapshot()) == [sorted(volume), list(range(6))]
assert all(get(columns[i], "SurfaceHeight") == 0 for i in range(6))
assert list(get(mod, "ClearCutCells")) == volume and get(mod, "ClearCutSequence") == sequence + 1
assert str(get(panel, "Status").get_text()) == "Cleared 12."
check("native terrain status reports completed edits without a persistent refresh message")
put(mod, "ClearNativeReady", False)
check("stale 3D selection cancels atomically and confirmed 3x2x2 changes only twelve blocks in six columns")

# Observed Stonewrap trees have three empty terrain colliders above a root.
# Reproduce the old root-only deletion and verify the recovery is deferred.
decays.clear()
put(terrain, "Extent", u.IntVector(3, 3, 7))
cells.resize(63)
for i in range(36, 63):
    change_cell(i, TypesAndFlags=128, Health=0, Rocks=0, WaterHeight=0, FarmCellIndex=-1)
for col in (3, 4, 5):
    saved_column = columns[col]
    put(saved_column, "SurfaceHeight", 1)
    columns[col] = saved_column
    change_cell(col+9, TypesAndFlags=160, Health=2, DecayCellIndex=-1)
    change_cell(col+18, TypesAndFlags=129, Health=5, Rocks=0, FarmCellIndex=-1)
    for level in (3, 4, 5):
        change_cell(col+9*level, TypesAndFlags=134, Health=0, Rocks=0, WaterHeight=0)
assert call("ApplyGround", 21, 1)
assert [get(cells[i], "TypesAndFlags") for i in (21,30,39,48)] == [128]*4
assert call("Exposed", 12)
change_cell(22, TypesAndFlags=128, Health=0)
assert call("Exposed", 13)
for flag in (128, 133, 198):
    change_cell(40, TypesAndFlags=flag)
    assert not call("Exposed", 13)
change_cell(40, TypesAndFlags=134)
change_cell(58, TypesAndFlags=134)
assert not call("Exposed", 13)
change_cell(58, TypesAndFlags=128)
change_cell(23, TypesAndFlags=130, Health=8)
assert call("ApplyGround", 23, 2)
# Standard bush columns have no colliders. A single unrelated collider stays protected.
change_cell(41, TypesAndFlags=128)
change_cell(50, TypesAndFlags=128)
assert not call("Exposed", 14)
before = snapshot()
call("PreviewStroke", 14, 12, 1, 0)
assert current() == [13, 12] and list(get(mod, "SkippedColumns")) == [14], current()
assert snapshot() == before
call("ConfirmBatch", [grid_actor("warehouse", -1, 11, 1)], [worker], 50.0)
assert not current() and snapshot() == before
put(mod, "ClearNativeReady", True)
call("PreviewStroke", 14, 12, 1, 0)
call("ConfirmBatch", [far], [worker], 50.0)
assert changed(before, snapshot()) == [[12, 13, 31, 40, 49], [3, 4]], changed(before, snapshot())
assert get(cells[32], "TypesAndFlags") == 134
change_cell(32, TypesAndFlags=128)
assert call("Exposed", 14)
put(mod, "ClearNativeReady", False)
put(terrain, "Extent", u.IntVector(3, 3, 4))
cells.resize(36)
check("tree collider removal, old orphan recovery only on confirmation and protected neighbor isolation")

change_cell(14, TypesAndFlags=2, Health=2)
select(14, 2)
assert current() == [14]
call("OptionChanged", "OtherMod.Enabled", "Off")
assert get(mod, "Enabled") and get(mod, "Active")
call("OptionChanged", "WhiskerClear.Enabled", "Off")
assert not get(mod, "Enabled") and not get(mod, "Active")
assert not current() and not marks.get_children_count()
assert panel.get_visibility() == u.SlateVisibility.COLLAPSED
assert toggle.get_visibility() == u.SlateVisibility.COLLAPSED
hud_control.on_clicked.broadcast()
assert not get(mod, "Active")
check("disable closes and hides Clear, cancels pending batch and blocks reopening")


def mapped_keys(action):
    inputs = u.InputSettings.get_input_settings()
    return [get(m, "Key").export_text() for m in inputs.get_action_mapping_by_name(action)]


# Use the same runtime-only action registration as the mod. A second
# registration should leave the input settings unchanged.
startup = cdo(mod_class("BP_Startup"))
prior = mapped_keys("BulldozeTool")
assert "B" in prior, prior
startup.call_method("RegisterShortcut")
startup.call_method("RegisterShortcut")
assert mapped_keys("WhiskerClear") == ["F7"], mapped_keys("WhiskerClear")
assert mapped_keys("BulldozeTool") == prior
check("native F7 default and preserved Bulldoze mapping")


# Exercise the live visual path with a transient actor in the editor world.
# The game modkit stubs do not implement ModAPI.LoadCdoOfClass, so supply
# the exact tile set referenced by the stock terrain actor.
configured = cdo("/Game/Code/Systems/TiledBlockTerrain_Configured_BP.TiledBlockTerrain_Configured_BP_C")
tiles = u.get_default_object(get(configured, "TerrainTiles"))
parts = get(get(tiles, "Blocks")[0], "Parts")
assert len(parts) == 16
for i in range(1, 16):
    for style in ("Top", "Full"):
        assert get(parts[i], style).get_name().endswith(f"{i:04b}")
for bit, axis, sign in ((1, "x", -1), (2, "y", 1), (4, "x", 1), (8, "y", -1)):
    bounds = get(parts[bit], "Top").get_bounding_box()
    assert sign * getattr(bounds.min, axis) > 0 and sign * getattr(bounds.max, axis) > 0
check("native terrain tile set and directional cliff faces")

put(get(view, "config"), "Scale", 0.5)
put(get(view, "config"), "Offset", u.Vector(25, 25, 25))
for i in range(18):
    change_cell(i, TypesAndFlags=160, Health=42)
assert call("OpenFaces", 13) == 16 and call("OpenFaces", 4) == 0
for i, bit in ((12, 1), (16, 2), (14, 4), (10, 8)):
    change_cell(i, TypesAndFlags=152)
    assert call("OpenFaces", 13) == 16 + bit
    change_cell(i, TypesAndFlags=160)
change_cell(11, TypesAndFlags=152)
assert call("OpenFaces", 12) == 16  # no wrap at the left edge
change_cell(11, TypesAndFlags=160)
assert call("OpenFaces", 0) == 0 and call("OpenFaces", -1) == 0
location = call("FaceTransform", 13)
assert location.translation == u.Vector(-25, 575, 25) and location.scale3d == u.Vector(0.5, 0.5, 0.5)
check("adjacency mask, boundary isolation and terrain scale with negative grid origin")

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
live = actors.spawn_actor_from_class(mod.get_class(), u.Vector(), transient=True)
assert live
attach(live, "Sys", systems)
attach(live, "Tiles", tiles)
attach(live, "Panel", panel)


def render_call(name, *args):
    return live.call_method(name, args=args)


def patches():
    return dict(get(live, "Patches"))


def faces():
    return {idx: get(patch, "Faces") for idx, patch in patches().items() if get(patch, "Faces")}


def floors():
    return {idx for idx, patch in patches().items() if get(get(patch, "Ground"), "StaticMesh")}


def cut(*indices):
    render_call("CancelPending")
    for idx in indices:
        get(live, "Targets").append(idx)
        get(live, "Kinds").append(32)
        render_call("ClearBlock", idx)
    assert render_call("RefreshCut")


try:
    # Real stock snow/ground mesh. Neighboring bounds can overlap a query
    # even though their centers, elevations or dimensions do not match.
    snow = u.new_object(u.InstancedStaticMeshComponent)
    snow.set_static_mesh(get(parts[0], "Cover"))
    for idx in (13, 12, 4, 22, 14):
        snow.add_instance(call("FaceTransform", idx))
    snow.add_instance(u.Transform(location=[-25, 575, 25], scale=[0.25] * 3))
    snow.add_instance(u.Transform(location=[-17, 575, 25], scale=[0.5] * 3))
    original = [snow.get_instance_transform(i) for i in range(snow.get_instance_count())]
    # Loom array parameters also come back as out parameters in editor Python.
    assert render_call("InspectGround", 13, [snow])[0] == 3
    assert snow.get_instance_transform(0).scale3d.x == 0
    assert snow.get_instance_count() == len(original)
    for i in range(1, len(original)):
        assert snow.get_instance_transform(i) == original[i]
    assert render_call("InspectGround", 13, [snow])[0] == 2
    check("instance matching removes only the old surface and detects an existing lower floor")

    terrain_actor = actors.spawn_actor_from_class(configured.get_class(), u.Vector(), transient=True)
    try:
        edge = u.new_object(u.InstancedStaticMeshComponent, outer=terrain_actor)
        edge.set_static_mesh(get(parts[1], "Cover"))
        cliff_wall = u.new_object(u.InstancedStaticMeshComponent, outer=terrain_actor)
        cliff_wall.set_static_mesh(get(parts[1], "Top"))
        for group in (edge, cliff_wall):
            group.add_instance(call("FaceTransform", 13))
        groups = render_call("GroundMeshes", terrain_actor)
        assert list(groups) == [edge]
        assert render_call("InspectGround", 13, groups)[0] == 1
        assert edge.get_instance_transform(0).scale3d.x == 0
        assert cliff_wall.get_instance_transform(0).scale3d.x == 0.5
    finally:
        actors.destroy_actor(terrain_actor)
    check("terrain component lookup recognizes the cliff-top cover and leaves the wall alone")

    # Initialize two stock instances. One is outside the cut.
    for value in (60, 70, 80):
        mesh.add_instance(u.Transform(location=[value, 0, 0]))
    top_layer = slices[1]
    register(get(top_layer, "CliffMeshes"), (1, 1, 1), 5)
    register(get(top_layer, "GrassPropMeshes"), (5, 5, 3), 6)
    slices[1] = top_layer
    cut(13)
    assert faces() == {12: 4, 14: 1, 10: 2, 16: 8}, faces()
    assert floors() == {4}
    assert render_call("RefreshCell", 13, [snow])[0]
    assert not floors()
    assert mesh.get_instance_count() == 8 and mesh.get_instance_transform(7).translation.x == 80
    assert all(mesh.get_instance_transform(i).scale3d.x == 0 for i in (5, 6))
    for i, patch in patches().items():
        wall = get(patch, "Wall")
        assert not patch.get_actor_enable_collision()
        assert all(component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
                   for component in patch.get_components_by_class(u.StaticMeshComponent))
        assert patch.get_actor_location() == call("FaceTransform", i).translation
        assert get(wall, "StaticMesh") == get(parts[faces()[i]], "Top")
    check("native lower ground wins, obsolete grass hidden and walls nonblocking")
    cut(12, 10)
    assert faces() == {9: 6, 11: 1, 15: 8, 14: 1, 16: 8}, faces()
    assert len(get(live, "PatchCells")) == len(patches())
    assert get(get(patches()[9], "Wall"), "StaticMesh") == get(parts[6], "Top")
    # A native renderer update takes ownership of this wall.
    top_layer = slices[1]
    register(get(top_layer, "CliffMeshes"), (0, 0, 1), 7)
    slices[1] = top_layer
    render_call("CheckFaces")
    assert 9 not in faces()
    # Backfill one tile and mine another after closing the tool.
    change_cell(13, TypesAndFlags=160)
    change_cell(14, TypesAndFlags=152)
    for _ in range(2):
        render_call("CheckFaces")
    assert faces() == {11: 1, 15: 8}, faces()
    check("corner sharing, existing patch removal, native handoff and backfill")

    # Local height patterns from the edited areas of the Stonewrap test
    # colony. No save files or live game state are needed to run the tests.
    def cliff(rows):
        for idx in patches():
            render_call("RemovePatch", idx)
        depth = len(rows) + 1
        terrain.import_text(f"(Extent=(X={len(rows[0][0])},Y={len(rows[0])},Z={depth}))")
        layer = len(rows[0][0]) * len(rows[0])
        data = get(terrain, "Cells")
        data.resize(depth * layer)
        get(terrain, "Cells2D").resize(layer)
        slices.resize(depth)
        for z in range(depth):
            # No stock meshes in this fixture.
            empty = slices[z]
            empty.import_text("(CliffMeshes=(Locations=()),GrassPropMeshes=(Locations=()),State=BelowSlice)")
            slices[z] = empty
            row = "".join(rows[z]) if z < depth - 1 else "." * layer
            for j, char in enumerate(row):
                tile = data[z * layer + j]
                put(tile, "TypesAndFlags", 160 if char == "#" else 128)
                data[z * layer + j] = tile
        return layer

    ledge = ("####", ".###", ".###", "..##", "....")
    layer = cliff([ledge, ledge])
    cut(*[layer + j for j in (5, 6, 9, 10, 14)])
    expected = {21: 2, 22: 2, 27: 1, 31: 1, 35: 1}
    assert faces() == expected, faces()
    for _ in range(3):
        render_call("CheckFaces")
    assert faces() == expected
    assert floors() == {5, 6, 9, 10, 14}
    check("five adjacent ledge deletions back only uncovered lower cells")

    # Follow-up test save, x=133..137 and y=246..250. Three blocks were
    # deleted in an L on an already cut ledge. No backing should be left
    # at the deleted elevation, including after patch maintenance.
    base = ("#####", "#####", "#####", ".####", ".....")
    rim = ("#####", "..###", "..###", "..###", ".....")
    for batch in (True, False):
        layer = cliff([base, rim])
        positions = [layer + j for j in (12, 17, 18)]
        if batch:
            cut(*positions)
        else:
            for location in positions:
                cut(location)
        render_call("CheckFaces")
        assert faces() == {32: 2, 38: 3, 44: 1}, faces()
        assert floors() == {12, 17, 18}
        for i, patch in patches().items():
            if i in faces():
                assert get(get(patch, "Wall"), "StaticMesh") == get(parts[faces()[i]], "Top")
            if i in floors():
                assert get(patch, "Ground").get_world_location().z < call("FaceTransform", i).translation.z
    check("three-block snowy cut backs the lower layer for separate and Shift-selected cuts")

    # The next winter save had fifteen top cuts beside a cliff and a
    # second cut at (136,248). Several new floors also need vertical sides.
    terraces = ("########", "########", ".#######", ".#######", "..#####.", "........")
    layer = cliff([terraces] * 3)
    top = {(x - 132) + 8 * (y - 245)
           for y, xs in [(246, [133, 134, 135]), (247, [133, 134, 136]),
                         (248, range(133, 137)), (249, range(134, 139))]
           for x in xs}
    deeper = 4 + 8 * 3
    cut(*(2 * layer + i for i in sorted(top)))
    assert floors() == {layer + i for i in top}
    cut(layer + deeper)
    for _ in range(6):
        render_call("CheckFaces")
    assert floors() == {layer + i for i in top - {deeper}} | {deeper}
    for j in (-1, 1, -8, 8):
        assert layer + deeper + j in faces()
    for i in floors():
        ground = get(patches()[i], "Ground")
        shape = render_call("OpenFaces", i) & 15
        assert get(ground, "StaticMesh") == get(parts[shape], "Cover")
        assert ground.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    check("winter terrace and deeper center cut retain one floor per column and all four new sides")

    pillar = ("...", ".#.", "###")
    layer = cliff([("###",) * 3] + [pillar] * 5)
    for z in range(5, 0, -1):
        cut(z * layer + 4)
        assert faces() == {k * layer + 7: 8 for k in range(z, 6)}
        assert floors() == {(z - 1) * layer + 4}
    assert get(get(patches()[52], "Wall"), "StaticMesh") == get(parts[8], "Top")
    assert get(get(patches()[43], "Wall"), "StaticMesh") == get(parts[8], "Full")
    section = slices[5]
    section.import_text("(State=AboveSlice)")
    slices[5] = section
    render_call("CheckFaces")
    assert get(patches()[52], "Concealed") and not get(patches()[43], "Concealed")
    section.import_text("(State=BelowSlice)")
    slices[5] = section
    render_call("CheckFaces")
    assert not get(patches()[52], "Concealed")
    cut(52)
    assert 52 not in patches() and get(get(patches()[43], "Wall"), "StaticMesh") == get(parts[8], "Top")
    check("successive drops update lower walls and follow cutaway visibility")
finally:
    for patch in patches().values():
        actors.destroy_actor(patch)
    actors.destroy_actor(live)
