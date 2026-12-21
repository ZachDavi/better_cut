from maya import cmds, mel
from PySide6.QtWidgets import QMessageBox
import maya.api.OpenMaya as om

class Cut():

    def __init__(self, ui):
        self.mesh = None
        self.ui = ui
        self.callback_id = None   # Initialise callback a None parce que sinon maya donne une erreur
        self.cut_pending = False    #Même chose pour une variable que j'ai créé.


    #Change le curseur pour le mode sélection
    def set_cursor(self):
        cmds.setToolTo("selectSuperContext")
        cmds.selectMode(object=True)
    
    #Fonction pour la selection du mesh
    def select_meshes(self):
        selection = cmds.ls(selection=True, objectsOnly=True) #On met la selection
        objet = cmds.ls(selection, dag=True, type="mesh", noIntermediate=True) # On stock selection dans objet pour changer sont type
        if not objet:  #Si c'est pas un objet
            selection_warning = QMessageBox.warning(self.ui, "Better Cut", "Sélectionner un mesh en mode object.") #Envoie Warning
            return
        return objet

    #Main logic pour le multicut (Ce qui est activé quand le bouton est appuyé)
    
    def activate_multicut(self):
        meshes = self.select_meshes() #On call la fonction pour sélectionner nos mesh
        if not meshes:
            return
        self.remove_callback()  # évite d'en avoir deux
        self.mesh = meshes[0] #On sélectionne juste le premier objet sélectionné
        get_mesh = om.MSelectionList().add(self.mesh).getDependNode(0) #On transforme l'objet maya pour qu'il soit lu et utiliser par les fonctions om
        self.old_vertex_count = cmds.polyEvaluate(self.mesh, vertex = True) #Stock le nombre de vertex
        self.old_edge_count = cmds.polyEvaluate(self.mesh, edge = True) #Stock le nombre de edges

        self.callback_id = om.MPolyMessage.addPolyTopologyChangedCallback(get_mesh, self.on_topology_changed) #Si la topologie change ca va envoie un appel la fonction
        self.cut_pending = False #On remet cut a false
        cmds.select(self.mesh) #On selectione le mesh

        #Juste pour éviter de sélectionner le multicut 2 fois
        if cmds.currentCtx() != "nexMultiCutCtx1":
            mel.eval("dR_multiCutTool;")

    #Fonction appelé quand la topologie change
    def on_topology_changed(self, *args):
        # Maya est encore en train de modifier le mesh : on attend qu'il ait fini
        if not self.cut_pending:
            self.cut_pending = True
            cmds.evalDeferred(self.on_cut_done) #fonction qui attend que maya finisse l'opération en cours pour activer la fonction.


    def get_cut_edges(self):
        path_objet = om.MSelectionList().add(self.mesh).getDagPath(0) #On va chercher le chemin du mesh selectionner
        mesh_modifiable = om.MFnMesh(path_objet) #On le transforme en mesh modifiable 
        cut_edges = [] #Liste vide de départ

        # On fait une for loop a partir du dernier vieux edge jusqu'au dernier nouveau edges 
        for i in range(self.old_edge_count, mesh_modifiable.numEdges):
            first_vertice, last_vertice = mesh_modifiable.getEdgeVertices(i) #On get les vertice des edges du mesh
            if (first_vertice >= self.old_vertex_count) == (last_vertice >= self.old_vertex_count): #Donc si il y'a eu une coupe
                cut_edges.append(f"{self.mesh}.e[{i}]") #On rajoute a la liste les nouveaux edges. 

        return cut_edges #On retourne cut_edges

    #Fonction qui coche ou non l'offset
    def toggle_offset(self):

        if self.ui.offset_checkbox.isChecked():
            self.ui.offset_slider.setEnabled(True)
            self.ui.offset_doublespinbox.setEnabled(True)

        else:
            self.ui.offset_slider.setEnabled(False)
            self.ui.offset_doublespinbox.setEnabled(False)
            self.ui.offset_slider.setValue(0)
            self.ui.offset_doublespinbox.setValue(0)


    #Logique pour quand la coupe à été fait
    def on_cut_done(self):
        self.toggle_offset() #On regarde si on offset
        self.remove_callback() #On enleve le callback
        if not self.mesh or not cmds.objExists(self.mesh):

            self.cut_pending = False
            return
        
        edges = self.get_cut_edges() #On regarde nos edges
        
        if not edges: #Si edges retourne rien on evite le crash
            edge_warning = QMessageBox.warning(self.ui, "Better Cut", "Aucun nouvel edge trouvé.")
            return

        cmds.setToolTo("selectSuperContext") #Quitte le multi cut
        cmds.undoInfo(openChunk=True) #Commence le block ctrl z
        try:
            base_center = cmds.objectCenter(self.mesh) #On set le center pour le offset 
            pieces = self.separate_mesh(edges) #On inities pieces avec ce que separate mesh retourne

        finally:
            cmds.undoInfo(closeChunk=True)


        #Évite le crash si une personne ne coute pas l'objet en deux
        if not pieces:
            cmds.evalDeferred(self.activate_multicut)
            return

        selected_piece = pieces[-1]
        self.ui.setup_offset([selected_piece], base_center)
        cmds.selectMode(object=True)
        cmds.select(selected_piece, replace=True)
        cmds.evalDeferred(self.activate_multicut)

    #Fonction qui s'occupes de séparer le mesh
    def separate_mesh(self,edges):
        cmds.polySplitEdge(edges) #On divise le mesh en deux avec les nouveaux edges

        #Si le mesh a été séparé
        if cmds.polyEvaluate(self.mesh, shell=True) >= 2:
            result = cmds.polySeparate(self.mesh) #On stock le résultat de la séparation dans result
            #On stock les meshes créé dans pieces - On créé la liste pour le selectionné direct après
            pieces = []
            #Pour les pièces créé par le separate on run la fonction et on rajoute a la liste
            for piece in result[:-1]: #-1 important sinon get aussi le separate
                pieces.append(self.modify_half_mesh(piece)) #On rajoute le morceau dans la liste
            
            #Si le delete est checked et y'a plus qu'un morceau
            if self.ui.delete_checkbox.isChecked() and len(pieces) > 1:
                petit_morceau = min(pieces,key=self.get_area) 
                gros_morceau = max(pieces,key=self.get_area) 

                #On check si l'utilisateur a small chunk de selectisonner
                if self.ui.choose_size_combo.currentText() == "Small Chunk":
                    pieces.remove(petit_morceau)    # Enleve morceau de la liste
                    cmds.delete(petit_morceau)      # Delete le morceau
                else:
                    #Même chose mais gros morceau
                    pieces.remove(gros_morceau)
                    cmds.delete(gros_morceau)
            return pieces
        else:
            full_cut_warning = QMessageBox.warning(self.ui, "Better Cut", "Couper le mesh en 2") #Sinon coupe le mesh en 2

    def get_area(self,piece):
        return cmds.polyEvaluate(piece, worldArea=True) #On regarde la taille
        
    #Fonction appelé pour chaque morceau apres le separate
    def modify_half_mesh(self,piece):
        if self.ui.fill_checkbox.isChecked(): #Si remplir la forme est coché
            old_face_count = cmds.polyEvaluate(piece, face=True) #Ancien nombre de face avant le fill
            cmds.select(piece, replace=True) #Select la piece
            cmds.polyCloseBorder() #Fill

            new_face_count = cmds.polyEvaluate(piece, face=True) #Nouveau face count
            if self.ui.poke_checkbox.isChecked(): #Si poke est coché
                if new_face_count > old_face_count: #Si le nombre de face est plus haut qu'avant
                    new_faces = f"{piece}.f[{old_face_count}:{new_face_count - 1}]" #Nouvelles faces sont stockés dans objet.face[1er nouvelle a la derniere]
                    cmds.polyPoke(new_faces) #Poke les faces
        piece = cmds.parent(piece, world=True)[0] #On prend les parents des pieces
        cmds.delete(piece, constructionHistory=True) #On delete l'history pour dégroupé
        return piece #Retourne piece


    #Fonction pour éviter d'avoir plusieurs callback_id
    def remove_callback(self):
        if self.callback_id != None:
            om.MMessage.removeCallback(self.callback_id)
            self.callback_id = None