world = [[], [], []]  # 0: 배경, 1: 오브젝트, 2: UI
collision_pairs = {}

def add_object(o, depth=1):
    world[depth].append(o)


# Keep the misspelled name used by earlier lecture files working.
add_oject = add_object

def add_objects(ol, depth=1):
    world[depth] += ol

def remove_object(o):
    for layer in world:
        if o in layer:
            layer.remove(o)
            remove_collision_object(o)
            return
    raise ValueError('Cannot delete non-existing object')

def update():
    for layer in world:
        for o in layer[:]:
            o.update()

def render():
    for layer in world:
        for o in layer[:]:
            o.draw()


def collide(a, b):
    left_a, bottom_a, right_a, top_a = a.get_bb()
    left_b, bottom_b, right_b, top_b = b.get_bb()
    if left_a > right_b:
        return False
    if right_a < left_b:
        return False
    if top_a < bottom_b:
        return False
    if bottom_a > top_b:
        return False
    return True


def add_collision_pair(group, a, b):
    if group not in collision_pairs:
        collision_pairs[group] = [[], []]
    if a is not None:
        collision_pairs[group][0].append(a)
    if b is not None:
        collision_pairs[group][1].append(b)


def remove_collision_object(o):
    for pair in collision_pairs.values():
        for objects in pair:
            if o in objects:
                objects.remove(o)


def handle_collisions():
    for group, pair in collision_pairs.items():
        for a in pair[0][:]:
            for b in pair[1][:]:
                if collide(a, b):
                    a.handle_collision(group, b)
                    b.handle_collision(group, a)




def clear():
    for layer in world:
        layer.clear()
    collision_pairs.clear()
