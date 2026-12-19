from PySide6.QtWidgets import QWidget,QCheckBox, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QSlider, QDoubleSpinBox
from PySide6.QtCore import Qt, QTimer
from maya import cmds, mel
from cut import Cut
import importlib
import maya.api.OpenMaya as om
import maya.OpenMayaUI as omui
from shiboken6 import wrapInstance


#Fait que la window est devant maya en tout temps
def main_maya_window():
    pointer = omui.MQtUtil.mainWindow()
    return wrapInstance(int(pointer), QWidget)

#Classe intié
class BetterCutUI(QWidget):

    def __init__(self):
        super().__init__(main_maya_window())
        self.setWindowTitle("Better Cut Tool")
        self.setWindowFlags(Qt.Window)
        self.cut = Cut(self)
        self.build_ui()

    #Fonction pour build le ui
    def build_ui(self):
        #Main Layout
        self.main_layout = QVBoxLayout(self)
        self.create_label("Selected Geometry")
        self.create_select_object_combo_box()

        #Ajout des autres layout
        self.checkbox_layout = self.add_sub_layout()
        self.button_layout = self.add_sub_layout()
        self.offset_layout = self.add_sub_layout()
        
        #Checkbox Layout Widgets
        self.fill_checkbox = self.create_checkbox("Fill Hole ?",)
        self.offset_checkbox = self.create_checkbox("Want Offset ?")
        self.poke_checkbox = self.create_checkbox("Poke Hole ?")
        self.delete_checkbox = self.create_checkbox("Delete new Part?")
        self.delete_checkbox.setChecked(False)
        self.create_big_or_small_combo()
        
        #Button Layout Widgets
        self.create_button("Toggle Super Cut", self.cut.activate_multicut)
        self.create_button("Back to Cursor", self.cut.set_cursor)
        self.create_button("Reset Offset", self.reset_offset)
        #Offset Layout Widgets
        self.create_offset_doublespinbox()
        self.create_offset_slider()
        self.offset_slider.setEnabled(False)
        self.offset_doublespinbox.setEnabled(False)

        #Disable widget
        self.disable_widgets()
        self.delete_checkbox.toggled.connect(self.disable_widgets)

    #Fonction pour ajouter un layout
    def add_sub_layout(self):
        layout = QHBoxLayout()
        self.main_layout.addLayout(layout)
        return layout
        
    #Fonction pour faire la double spinbox de l'offset
    def create_offset_doublespinbox(self):
        self.offset_doublespinbox = QDoubleSpinBox()
        self.offset_doublespinbox.setRange(0,200)
        self.offset_doublespinbox.valueChanged.connect(self.send_value_spinbox_to_slider) #Quand la value change on l'envoie a la fonction
        self.offset_layout.addWidget(self.offset_doublespinbox)

    #Fonction qui lie les valeurs du spinbox vers la offset bar
    def send_value_spinbox_to_slider(self):
        cmds.undoInfo(openChunk=True, chunkName="Spinbox Value")
        try:
            current_value = self.offset_doublespinbox.value() #On prend la value
            self.offset_slider.setValue(int(current_value)) # On met la value dans la bar
        finally:
            cmds.undoInfo(closeChunk=True, chunkName="Spinbox Value")

    #Créer un label
    def create_label(self,text):
        self.label = QLabel(f"{text}")
        self.main_layout.addWidget(self.label)

    #Combo box pour choisir petit ou gros morceau
    def create_big_or_small_combo(self):
        self.choose_size_combo = QComboBox()
        self.choose_size_combo.addItems(["Small Chunk", "Big Chunk"])
        self.checkbox_layout.addWidget(self.choose_size_combo)

    #Fonction pour disable des widgets dépendemment des checkbox coché
    def disable_widgets(self):
        if self.delete_checkbox.isChecked():
            self.choose_size_combo.setVisible(True)
            self.action_on_checkbox(self.offset_checkbox,False)
        else:
            self.offset_checkbox.setEnabled(True)
            self.choose_size_combo.setVisible(False)
    
    #Fonction qui facilite le choix de enable ou disable une checkbox
    def action_on_checkbox(self, checkbox, condition):
        checkbox.setChecked(condition)
        checkbox.setEnabled(condition)


    #Reset l'offset du slider
    def reset_offset(self):
        self.offset_slider.setValue(0)

    #Créer une checkbox
    def create_checkbox(self,text):
        checkbox = QCheckBox(f"{text}")
        checkbox.setCheckState(Qt.CheckState.Checked)
        self.checkbox_layout.addWidget(checkbox)
        return checkbox

    #Créer un bouton
    def create_button(self,text,func):
        button = QPushButton(f"{text}")
        button.clicked.connect(func)
        self.button_layout.addWidget(button)

    #Créer la combo box qui selecte les objets
    def create_select_object_combo_box(self):
        self.select_combo_box = QComboBox()

        #Scriptjob : vérifie en temps réelle  ce qui se passe dans maya
        self.check_for_new_object = cmds.scriptJob(event=["DagObjectCreated", self.add_object_combo]) #Envoie un signal si un objet est créé
        self.check_for_selected_object = cmds.scriptJob(event=["SelectionChanged", self.sync_combo_to_selection]) #Envoie un signal si un objet est séléctionné
        
        self.fill_combo() #Fonction qui ajoute les items
        self.main_layout.addWidget(self.select_combo_box)
        self.select_combo_box.activated.connect(self.select_objet) #Quand un objet est sélectionner dans la combo box envoie le signal

        #Ajout de Timer pour changer en temps l'objet highlité
        self.check_for_hilite = QTimer(self)
        self.check_for_hilite.timeout.connect(self.sync_combo_to_selection) #Quand le temps est finit envoie un signal
        self.check_for_hilite.start(300) #Timer de 300ms

    def fill_combo(self):
        self.select_combo_box.clear() #On clear la combo
        for shape in cmds.ls(geometry=True): #Pour tout les shapes qui sont présent
            transform = cmds.listRelatives(shape,parent=True)[0] #On get le parent (L'objet)
            self.select_combo_box.addItem(transform) #On ajoute l'item

    def sync_spinbox_to_bar(self):
        current_value = self.offset_slider.value()
        self.offset_doublespinbox.blockSignals(True)
        self.offset_doublespinbox.setValue(current_value)
        self.offset_doublespinbox.blockSignals(False)

    #Fonction qui sync le combo de sélection avec la vrai sélection
    def sync_combo_to_selection(self):
        selection = cmds.ls(selection=True, objectsOnly=True) 
        if not selection: #Si le joueur select pas un objet
            selection = cmds.ls(hilite=True) #La selection devient hilite
        if not selection: #S'il ne select pas d'objet sort de la fonction
            return

        transform = cmds.listRelatives(selection, parent=True) #On va chercher le parent de notre selection
        
        if transform: #Si transform retourne quelque chose
            name = transform[0]
        else:
            name = selection[0] #Sinon on garde notre selection


        index = self.select_combo_box.findText(name) #On cherche l'index avec le même nom que notre objet

        if index >= 0: #Si l'index existe 
            self.select_combo_box.blockSignals(True) #Pour éviter qu'il y est d'autre signal recu
            self.select_combo_box.setCurrentIndex(index) #On met l'index par rapport à ce qui est sélectionné
            self.select_combo_box.blockSignals(False)


    #Fonction qui sélectionne l'objet de la combo box
    def select_objet(self,object): #on utilise index parce que c'est déja envoyé par le .activated
        object_name = self.select_combo_box.itemText(object) #Stock le nom de l'objet de la combo box
        cmds.select(object_name, replace = True) #On sélectionne

        self.cut.remove_callback() #On enleve le callback au cas
        cmds.setToolTo("selectSuperContext") #Mode sélection
        cmds.selectMode(object=True)
        cmds.select(object_name, replace=True) #Sélect l'objet

        cmds.evalDeferred(self.cut.activate_multicut) #Active le multicut automatiquement

    def add_object_combo(self):
        #On prend l'objet du début
        current = self.select_combo_box.currentText()

        self.fill_combo() #On rajoute les nouveaux objets

        #Garde la selection de l'utilisateur
        index = self.select_combo_box.findText(current) #On cherche ou se trouve l'ancien objet sélectionné
        if index >= 0: #Si il existe
            self.select_combo_box.setCurrentIndex(index) #On met l'index

    #Création du slider d'offset
    def create_offset_slider(self):
        self.pieces = [] #Initiation de la liste

        self.offset_slider = QSlider(Qt.Orientation.Horizontal)
        self.offset_slider.setRange(0,200)
        self.offset_layout.addWidget(self.offset_slider)

        self.offset_slider.valueChanged.connect(self.apply_offset)
        self.offset_slider.valueChanged.connect(self.sync_spinbox_to_bar)
        self.offset_slider.sliderPressed.connect(self.start_offset_undo)
        self.offset_slider.sliderReleased.connect(self.end_offset_undo)

        self.offset_slider.setEnabled(True)

    #Création de l'offset
    def setup_offset(self, pieces,base_center):
        self.pieces = pieces # On utilise les pieces de cut
        self.base_center = base_center #On va utiliser le centre de l'objet créé dans cut

        #Pour chaque piece on va get le translate
        for piece in pieces:
            cmds.makeIdentity(piece, apply=True, translate=True)
        self.offset_slider.setValue(0)


    #On applique le offset aux objets
    def apply_offset(self, value):
        amount = value / 100 #On divise parce que sinon ca va trop loin

        #Pour chaque piece
        for piece in self.pieces:
            center = cmds.objectCenter(piece, local=True)  # centre sans le déplacement
            #On bouge les axes par rapport au centre de l'objet séparé et le centre de l'objet initial
            
            x = (center[0] - self.base_center[0]) * amount 
            y = (center[1] - self.base_center[1]) * amount
            z = (center[2] - self.base_center[2]) * amount
            cmds.setAttr(f"{piece}.translate", x, y, z)

    def start_offset_undo(self):
        cmds.undoInfo(openChunk=True, chunkName="Offset")

    def end_offset_undo(self):
        cmds.undoInfo(closeChunk=True)


    def kill_script_job(self,name):
        cmds.scriptJob(kill=name, force=True)

    #Quand la fenetre ce ferme
    def closeEvent(self,event):
        self.cut.remove_callback()
        cmds.setToolTo("selectSuperContext")

        #Kill les scripts job
        self.kill_script_job(self.check_for_new_object)
        self.kill_script_job(self.check_for_selected_object)
        #Stop le timer
        self.check_for_hilite.stop()
        super().closeEvent(event)