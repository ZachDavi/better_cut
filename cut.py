from maya import cmds, mel
import maya.api.OpenMaya as om

class Cut():

    def __init__(self, ui):
        self.ui = ui
        self.callback_id = None   # aucun callback pour l'instant
        self.cut_pending = False


    def set_cursor(self):
        cmds.setToolTo("selectSuperContext")
        cmds.selectMode(object=True)
    

    def select_meshes(self):
        selection = cmds.ls(selection=True, objectsOnly=True)
        objet = cmds.ls(selection, dag=True, type="mesh", noIntermediate=True)
        if not objet:
            cmds.warning("Sélectionner un mesh.")
            return
        return objet
    
    def activate_multicut(self):
        meshes = self.select_meshes()
        if not meshes:
            return
        self.remove_callback()  # évite d'en avoir deux
        self.mesh = meshes[0]
        get_mesh = om.MSelectionList().add(self.mesh).getDependNode(0)
        self.old_vertex_count = cmds.polyEvaluate(self.mesh, vertex = True)
        self.old_edge_count = cmds.polyEvaluate(self.mesh, edge = True)

        self.callback_id = om.MPolyMessage.addPolyTopologyChangedCallback(get_mesh, self.on_topology_changed)
        self.cut_pending = False
        cmds.select(self.mesh)

        if cmds.currentCtx() != "nexMultiCutCtx1":
            mel.eval("dR_multiCutTool;")

    def on_topology_changed(self, *args):
        # Maya est encore en train de modifier le mesh : on attend qu'il ait fini
        if not self.cut_pending:
            self.cut_pending = True
            cmds.evalDeferred(self.on_cut_done)


    def get_cut_edges(self):
        path_objet = om.MSelectionList().add(self.mesh).getDagPath(0)
        mesh_modifiable = om.MFnMesh(path_objet)
        cut_edges = []

        # On fait une for loop a partir du dernier vieux edge jusqu'au dernier nouveau edges 
        for i in range(self.old_edge_count, mesh_modifiable.numEdges):
            first_vertice, last_vertice = mesh_modifiable.getEdgeVertices(i)
            if (first_vertice >= self.old_vertex_count) == (last_vertice >= self.old_vertex_count):
                cut_edges.append(f"{self.mesh}.e[{i}]")

        return cut_edges


    def toggle_offset(self):

        if self.ui.offset_checkbox.isChecked():
            self.ui.offset_slider.setEnabled(True)

        else:
            self.ui.offset_slider.setEnabled(False)
            self.ui.offset_slider.setValue(0)


    def on_cut_done(self):
        self.toggle_offset()
        self.remove_callback()
        edges = self.get_cut_edges()
        if not edges:
            cmds.warning("Aucun nouvel edge trouvé.")
            return

        cmds.setToolTo("selectSuperContext") #Quitte le multi cut
        cmds.undoInfo(openChunk=True)
        try:
            base_center = cmds.objectCenter(self.mesh)
            pieces = self.separate_mesh(edges)

        finally:
            cmds.undoInfo(closeChunk=True)

        self.ui.setup_offset(pieces, base_center)
        cmds.selectMode(object=True)
        cmds.select(pieces[-1], replace=True)
        cmds.evalDeferred(self.activate_multicut)

    def separate_mesh(self,edges):
        cmds.polySplitEdge(edges)

        #On stock le resulat de la fonction seperate dans result
        result = cmds.polySeparate(self.mesh)
        #On stock les meshes créé dans pieces - On créé la liste pour le selectionné direct après
        pieces = []
        #Pour les pièces créé par le separate on run la fonction et on rajoute a la liste
        for piece in result[:-1]:
            pieces.append(self.modify_half_mesh(piece))

        if self.ui.delete_checkbox.isChecked() and len(pieces) > 1:
            petit_morceau = min(pieces,key=self.get_area)
            gros_morceau = max(pieces,key=self.get_area)

            if self.ui.choose_size_combo.currentText() == "Small Chunk":
                pieces.remove(petit_morceau)
                cmds.delete(petit_morceau)
            else:
                pieces.remove(gros_morceau)
                cmds.delete(gros_morceau)
        return pieces
            

    def get_area(self,piece):
        return cmds.polyEvaluate(piece, worldArea=True)
        

    def modify_half_mesh(self,piece):
        if self.ui.fill_checkbox.isChecked():
            old_face_count = cmds.polyEvaluate(piece, face=True)
            cmds.select(piece, replace=True)
            cmds.polyCloseBorder()

            new_face_count = cmds.polyEvaluate(piece, face=True)
            if self.ui.poke_checkbox.isChecked():
                print("Poke")
                if new_face_count > old_face_count:
                    new_faces = f"{piece}.f[{old_face_count}:{new_face_count - 1}]"
                    cmds.polyPoke(new_faces)
        piece = cmds.parent(piece, world=True)[0]
        cmds.delete(piece, constructionHistory=True)
        return piece
    
    def remove_callback(self):
        if self.callback_id != None:
            om.MMessage.removeCallback(self.callback_id)
            self.callback_id = None