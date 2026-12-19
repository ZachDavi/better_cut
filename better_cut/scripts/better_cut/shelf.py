import os
from maya import cmds
from maya import mel

SHELF_NAME = "BetterCut"
ICON_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "icons", "better_cut.png")
)


def create_shelf():
    top_shelf = mel.eval("$tmp = $gShelfTopLevel")

    if cmds.shelfLayout(SHELF_NAME, exists=True):
        buttons = cmds.shelfLayout(SHELF_NAME, query=True, childArray=True) or []
        for button in buttons:
            cmds.deleteUI(button)
    else:
        cmds.shelfLayout(SHELF_NAME, parent=top_shelf)
        # le nom de l'onglet affiché peut contenir une espace
        cmds.shelfTabLayout(top_shelf, edit=True, tabLabel=(SHELF_NAME, "Better Cut"))

    cmds.shelfButton(
        parent=SHELF_NAME,
        label="Better Cut",
        annotation="Ouvrir Better Cut",
        image1=ICON_PATH,
        imageOverlayLabel="Better Cut",
        command="from better_cut import main; main.show_better_cut()",
        sourceType="python",
    )