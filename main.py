from maya import cmds
import importlib
import ui, cut

# Recharge les modules à chaque exécution pour prendre en compte les modifications
importlib.reload(ui)
importlib.reload(cut)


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