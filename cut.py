from maya import cmds, mel
import maya.api.OpenMaya as om

class Cut():

    def __init__(self, ui):
        self.ui = ui
        self.callback_id = None   # aucun callback pour l'instant
        self.cut_pending = False
    
    
    def activate_multicut(self):
        selection = cmds.ls(selection=True, objectsOnly=True)
        objet = cmds.ls(selection, dag=True, type="mesh", noIntermediate=True)
        if not objet:
            cmds.warning("Sélectionner un mesh.")
            return

        self.remove_callback()  # évite d'en avoir deux
        self.mesh = objet[0]
        get_mesh = om.MSelectionList().add(self.mesh).getDependNode(0)
        self.old_vertex_count = cmds.polyEvaluate(self.mesh, vertex = True)
        self.old_edge_count = cmds.polyEvaluate(self.mesh, edge = True)

        self.callback_id = om.MPolyMessage.addPolyTopologyChangedCallback(get_mesh, self.on_topology_changed)
        self.cut_pending = False
        cmds.select(self.mesh)

        mel.eval("dR_multiCutTool;")

    def on_topology_changed(self, *args):
        # Maya est encore en train de modifier le mesh : on attend qu'il ait fini
        if not self.cut_pending:
            self.cut_pending = True
            cmds.evalDeferred(self.on_cut_done)


    def get_cut_edges(self):
        dag_path = om.MSelectionList().add(self.mesh).getDagPath(0)
        mesh_fn = om.MFnMesh(dag_path)
        cut_edges = []

        # les nouveaux edges sont numérotés après les anciens
        for i in range(self.old_edge_count, mesh_fn.numEdges):
            a, b = mesh_fn.getEdgeVertices(i)
            # un nouveau vertex relié à un ancien = moitié d'un edge divisé
            if (a >= self.old_vertex_count) == (b >= self.old_vertex_count):
                cut_edges.append(f"{self.mesh}.e[{i}]")

        return cut_edges


    def on_cut_done(self):
        self.remove_callback()
        edges = self.get_cut_edges()
        if not edges:
            cmds.warning("Aucun nouvel edge trouvé.")
            return

        cmds.setToolTo("selectSuperContext")  # quitte le Multi-Cut
        cmds.selectMode(component=True)
        cmds.selectType(edge=True)
        cmds.select(edges, replace=True)

    def remove_callback(self):
        if self.callback_id != None:
            om.MMessage.removeCallback(self.callback_id)
            self.callback_id = None