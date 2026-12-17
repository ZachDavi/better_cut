from PySide6.QtWidgets import QWidget,QCheckBox, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QSlider
from PySide6.QtCore import Qt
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
        self.main_layout = QVBoxLayout(self)
        self.checkbox_layout = QHBoxLayout(self)
        self.button_layout = QHBoxLayout(self)
        self.create_select_object_combo_box()
        self.main_layout.addLayout(self.checkbox_layout)
        self.main_layout.addLayout(self.button_layout)
        self.fill_checkbox = self.create_checkbox("Fill Hole ?",)
        self.offset_checkbox = self.create_checkbox("Want Offset ?")
        self.poke_checkbox = self.create_checkbox("Poke Hole ?")
        self.delete_checkbox = self.create_checkbox("Delete new Part?")
        self.create_big_or_small_combo()
        self.create_button("Toggle Super Cut", self.cut.activate_multicut)
        self.create_button("Back to Cursor", self.cut.set_cursor)
        self.create_offset_slider()
        self.offset_slider.setEnabled(False)
        self.disable_widgets()
        self.delete_checkbox.toggled.connect(self.disable_widgets)


    def create_big_or_small_combo(self):
        self.choose_size_combo = QComboBox()
        self.choose_size_combo.addItems(["Small Chunk", "Big Chunk"])
        self.checkbox_layout.addWidget(self.choose_size_combo)

    def disable_widgets(self):
        if self.delete_checkbox.isChecked():
            self.choose_size_combo.setVisible(True)
            self.action_on_checkbox(self.offset_checkbox,False)
        else:
            self.offset_checkbox.setEnabled(True)
            self.choose_size_combo.setVisible(False)
    
    
    def action_on_checkbox(self, checkbox, condition):
        checkbox.setChecked(condition)
        checkbox.setEnabled(condition)
    
    
    def create_checkbox(self,text):
        checkbox = QCheckBox(f"{text}")
        checkbox.setCheckState(Qt.CheckState.Checked)
        self.checkbox_layout.addWidget(checkbox)
        return checkbox
    
    def create_button(self,text,func):
        button = QPushButton(f"{text}")
        button.clicked.connect(func)
        self.button_layout.addWidget(button)

    def create_select_object_combo_box(self):
        self.select_combo_box = QComboBox()
        self.check_for_new_object = cmds.scriptJob(event=["DagObjectCreated", self.add_object_combo])
        self.select_combo_box.addItems(cmds.ls(geometry=True))
        self.main_layout.addWidget(self.select_combo_box)
        self.select_combo_box.activated.connect(self.select_objet)

    def select_objet(self,index): #on utilise index parce que c'est déja envoyé par le .activated
        object_name = self.select_combo_box.itemText(index)
        cmds.select(object_name, replace = True)
        self.cut.activate_multicut()

        self.cut.remove_callback()
        cmds.setToolTo("selectSuperContext")
        cmds.selectMode(object=True)
        cmds.select(object_name, replace=True)

        cmds.evalDeferred(self.cut.activate_multicut)

    def add_object_combo(self):
        current = self.select_combo_box.currentText()

        self.select_combo_box.clear()
        self.select_combo_box.addItems(cmds.ls(geometry=True))

        #Garde la selection de l'utilisateur
        index = self.select_combo_box.findText(current)
        if index >= 0:
            self.select_combo_box.setCurrentIndex(index)

    def closeEvent(self,event):
        print("Closed")
        self.cut.remove_callback()
        cmds.setToolTo("selectSuperContext")

        cmds.scriptJob(kill=self.check_for_new_object, force=True)
        super().closeEvent(event)

    def create_offset_slider(self):
        self.pieces = []

        self.offset_slider = QSlider(Qt.Orientation.Horizontal)
        self.offset_slider.setRange(0,500)
        self.main_layout.addWidget(self.offset_slider)

        self.offset_slider.valueChanged.connect(self.apply_offset)
        self.offset_slider.sliderPressed.connect(self.start_offset_undo)
        self.offset_slider.sliderReleased.connect(self.end_offset_undo)

        self.offset_slider.setEnabled(True)

    def setup_offset(self, pieces,base_center):
        self.pieces = pieces
        self.base_center = base_center

        for piece in pieces:
            cmds.makeIdentity(piece, apply=True, translate=True)
        self.offset_slider.setValue(0)

    def get_selected(self):
        objects = []
        for obj in cmds.ls(selection=True, objectsOnly=True):
            objects.append(obj)

        return objects

    def apply_offset(self, value):
        amount = value / 100

        for piece in self.pieces:
            center = cmds.objectCenter(piece, local=True)  # centre sans le déplacement
            x = (center[0] - self.base_center[0]) * amount
            y = (center[1] - self.base_center[1]) * amount
            z = (center[2] - self.base_center[2]) * amount
            cmds.setAttr(f"{piece}.translate", x, y, z)

    def start_offset_undo(self):
        cmds.undoInfo(openChunk=True, chunkName="Offset")

    def end_offset_undo(self):
        cmds.undoInfo(closeChunk=True)

