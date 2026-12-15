import bpy, math, os
POLE = math.radians(float(os.environ.get('POLE','-90')))
APOLE = math.radians(float(os.environ.get('APOLE','0')))
from mathutils import Vector, Matrix
def load_bike(bike_glb='/tmp/bl/sport-bike.glb', fig_glb='/tmp/bl/figure.glb', suit=(0.42,0.012,0.006), helmet=(0.01,0.012,0.015)):
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=bike_glb)
    bike = [o for o in bpy.data.objects if o not in before and o.name.startswith('sport-bike')][0]
    wheels = {o.name.split('.')[0]: o for o in bike.children}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fig_glb)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]
    for o in new:
        n = o.name.split('.')[0]
        if n in ('kit', 'shoes', 'Icosphere', 'cap', 'cap-mesh', 'road_helmet', 'road_helmet-mesh'):
            o.hide_render = True; o.hide_viewport = True
    # Rider's hips at the bike's seat (game rider.at (0,0.92,0.22) -> Blender (0,-0.22,0.92)).
    arm.parent = bike; arm.location = (0, -0.22, 0.92)
    bpy.context.view_layer.update()
    pb = arm.pose.bones
    def turn(name, ang):
        b = pb[name]; bpy.context.view_layer.update()
        h = b.head.copy()
        M = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Translation(-h)
        b.matrix = M @ b.matrix
        bpy.context.view_layer.update()
    lean = 1.2
    turn('spine', -lean * 0.55); turn('chest', -lean * 0.45); turn('neck', lean * 0.7)
    # IK targets in the bike's frame.
    def tgt(name, p):
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = bike; e.location = p; return e
    for s, n in ((-1, 'L'), (1, 'R')):
        hand = tgt('hand_'+n, (s * 0.3, 0.42, 0.9)); knee = tgt('knee_'+n, (s * 0.30, 0.45, 0.80)); foot = tgt('foot_'+n, (s * 0.17, -0.18, 0.42))
        elbow = tgt('elbow_'+n, (s * 0.5, -0.1, 0.9))
        c = pb['forearm_'+n].constraints.new('IK'); c.target = hand; c.chain_count = 2; c.pole_target = elbow; c.pole_angle = APOLE
        c = pb['shin_'+n].constraints.new('IK'); c.target = foot; c.chain_count = 2; c.pole_target = knee; c.pole_angle = POLE
    bpy.context.view_layer.update()
    # Colours: suit red, helmet black, visor dark.
    for o in new:
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            b = m.node_tree.nodes.get('Principled BSDF')
            if not b: continue
            nm = m.name.split('.')[0]
            if nm in ('suit', 'helmet'):
                for l in list(m.node_tree.links):
                    if l.to_node == b and l.to_socket.name == 'Base Color': m.node_tree.links.remove(l)
            if nm == 'suit': b.inputs['Base Color'].default_value = (*suit, 1); b.inputs['Roughness'].default_value = 0.45; b.inputs['Coat Weight'].default_value = 0.3
            if nm == 'helmet': b.inputs['Base Color'].default_value = (*helmet, 1); b.inputs['Roughness'].default_value = 0.15; b.inputs['Coat Weight'].default_value = 1.0
    # Helmet/visor ride on the head bone: rest pose relation carried to the posed head.
    bpy.context.view_layer.update()
    hb = arm.pose.bones['head']; rest = arm.data.bones['head'].matrix_local
    for o in new:
        if o.name.split('.')[0] in ('helmet', 'visor') and o.type == 'EMPTY':
            local = o.matrix_world.copy()          # armature-space (armature was at origin when imported)
            w = arm.matrix_world @ hb.matrix @ rest.inverted() @ local
            o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'head'
            bpy.context.view_layer.update()
            o.matrix_world = w
    return bike, wheels, arm
