"""Generate the modkit's primary asset label inside the isolated cook project."""

import unreal as u


folder = "/Game/Mods/WhiskerClear"
name = "PAL_WhiskerClear"
asset_path = f"{folder}/{name}"
if not u.EditorAssetLibrary.does_asset_exist(asset_path):
    factory = u.DataAssetFactory()
    factory.set_editor_property("data_asset_class", u.PrimaryAssetLabel)
    label = u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, u.PrimaryAssetLabel, factory)
    assert label
    rules = label.get_editor_property("rules")
    rules.set_editor_property("chunk_id", 1)
    rules.set_editor_property("cook_rule", u.PrimaryAssetCookRule.ALWAYS_COOK)
    label.set_editor_property("rules", rules)
    label.set_editor_property("label_assets_in_my_directory", True)
    assert u.EditorAssetLibrary.save_loaded_asset(label, only_if_is_dirty=False)
u.log("Whisker Clear label ready")
