from maya import cmds
import importlib
from . import cut,ui

# Recharge les modules à chaque exécution pour prendre en compte les modifications
importlib.reload(cut)
importlib.reload(ui)


#Fait apparaître le tool
def show_better_cut():  
    global better_cut
    
    try:
        better_cut.close()  
        better_cut.deleteLater()
    except:
        pass
    
    better_cut = ui.BetterCutUI()
    better_cut.show()
show_better_cut()