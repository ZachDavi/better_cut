from maya import cmds

def _init_better_cut():
    from better_cut import shelf
    shelf.create_shelf()

if not cmds.about(batch=True):
    cmds.evalDeferred(_init_better_cut)