from PySide6.QtWidgets import QWidget,QSpinBox, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt
from maya import cmds, mel
from cut import Cut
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
        self.create_ready_button()

    #Fonction pour build le ui
    def build_ui(self):
        self.main_layout = QVBoxLayout(self)

    def create_ready_button(self):
        ready_button = QPushButton("Toggle Better Cut")
        self.main_layout.addWidget(ready_button)
        ready_button.clicked.connect(self.cut.activate_multicut)