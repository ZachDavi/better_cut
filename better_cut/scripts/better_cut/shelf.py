from maya import cmds
from maya import mel


def create_shelf():
    shelf_name = "Better Cut"
    top_shelf = mel.eval("$tmp = $gShelfTopLevel")

    if cmds.shelfLayout(shelf_name, exists=True):
        buttons = cmds.shelfLayout(shelf_name, query=True, childArray=True) or []
        for button in buttons:
            cmds.deleteUI(button)
    else:
        cmds.shelfLayout(shelf_name, parent=top_shelf)

    cmds.shelfButton(
        parent=shelf_name,
        label="Better Cut",
        annotation="Ouvrir Better Cut ",
        image1="better_cut.png",
        imageOverlayLabel="Better Cut",
        command="from better_cut import main; main.show_better_cut()",
        sourceType="python",
    )