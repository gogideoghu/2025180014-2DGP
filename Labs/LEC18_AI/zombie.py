import random
import math

from pico2d import load_image, load_font, draw_rectangle, get_canvas_width, get_canvas_height
import py_trees

import game_framework
import game_world
import common

# 좀비 달리기 속력: km/h -> 픽셀/초
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)

# 좀비 애니메이션 속도: 0.5초에 10프레임
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10

ANIMATION_NAMES = ['Walk', 'Idle']
METERS_TO_PIXELS = PIXEL_PER_METER
BOY_DETECTION_RANGE = 7.0 * METERS_TO_PIXELS


class SetTargetLocation(py_trees.behaviour.Behaviour):
    """Copy the blackboard target to the zombie's current destination."""

    def __init__(self, zombie):
        super().__init__(name='SetTargetLocation')
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(key='target', access=py_trees.common.Access.READ)

    def update(self):
        target = self.blackboard.target
        self.zombie.tx, self.zombie.ty = target
        return py_trees.common.Status.SUCCESS


class SetRandomLocation(py_trees.behaviour.Behaviour):
    """Choose a new in-bounds destination and publish it to the blackboard."""

    def __init__(self, zombie):
        super().__init__(name='SetRandomLocation')
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(key='target', access=py_trees.common.Access.WRITE)

    def update(self):
        self.zombie.tx = random.randint(100, get_canvas_width() - 100)
        self.zombie.ty = random.randint(100, get_canvas_height() - 100)
        self.blackboard.target = (self.zombie.tx, self.zombie.ty)
        return py_trees.common.Status.SUCCESS


class SetPatrolLocation(py_trees.behaviour.Behaviour):
    """Publish the patrol point currently selected by ``patrol_index``."""

    def __init__(self, zombie):
        super().__init__(name='SetPatrolLocation')
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(key='target', access=py_trees.common.Access.WRITE)

    def update(self):
        self.zombie.tx, self.zombie.ty = self.zombie.patrol_locations[self.zombie.patrol_index]
        self.blackboard.target = (self.zombie.tx, self.zombie.ty)
        return py_trees.common.Status.SUCCESS


class AdvancePatrolLocation(py_trees.behaviour.Behaviour):
    """Advance only after MoveTo succeeds, so interrupted patrols resume correctly."""

    def __init__(self, zombie):
        super().__init__(name='AdvancePatrolLocation')
        self.zombie = zombie

    def update(self):
        self.zombie.patrol_index = (self.zombie.patrol_index + 1) % len(self.zombie.patrol_locations)
        return py_trees.common.Status.SUCCESS


class MoveTo(py_trees.behaviour.Behaviour):
    """Move toward ``zombie.tx, zombie.ty`` until the destination is reached."""

    ARRIVAL_DISTANCE = 5.0

    def __init__(self, zombie, name='MoveTo'):
        super().__init__(name=name)
        self.zombie = zombie

    def update(self):
        dx = self.zombie.tx - self.zombie.x
        dy = self.zombie.ty - self.zombie.y
        distance = math.hypot(dx, dy)

        if distance <= self.ARRIVAL_DISTANCE:
            self.zombie.x, self.zombie.y = self.zombie.tx, self.zombie.ty
            self.zombie.speed = 0.0
            self.zombie.state = 'Idle'
            return py_trees.common.Status.SUCCESS

        self.zombie.dir = math.atan2(dy, dx)
        self.zombie.speed = RUN_SPEED_PPS
        self.zombie.state = 'Walk'
        step = min(self.zombie.speed * game_framework.frame_time, distance)
        self.zombie.x += math.cos(self.zombie.dir) * step
        self.zombie.y += math.sin(self.zombie.dir) * step
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status):
        if new_status != py_trees.common.Status.RUNNING:
            self.zombie.speed = 0.0
            self.zombie.state = 'Idle'


class IsBoyWithinSevenMeters(py_trees.behaviour.Behaviour):
    """Succeed only while the shared boy is close enough to pursue."""

    def __init__(self, zombie):
        super().__init__(name='IsBoyWithinSevenMeters')
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(key='target', access=py_trees.common.Access.WRITE)

    def update(self):
        boy = common.boy
        if boy is None:
            self.zombie.speed = 0.0
            self.zombie.state = 'Idle'
            return py_trees.common.Status.FAILURE

        distance = math.hypot(boy.x - self.zombie.x, boy.y - self.zombie.y)
        if distance > BOY_DETECTION_RANGE:
            self.zombie.speed = 0.0
            self.zombie.state = 'Idle'
            return py_trees.common.Status.FAILURE

        # 갱신된 소년 위치를 매 프레임 목적지와 블랙보드에 기록한다.
        self.zombie.tx, self.zombie.ty = boy.x, boy.y
        self.blackboard.target = (self.zombie.tx, self.zombie.ty)
        return py_trees.common.Status.SUCCESS


class Zombie:
    images = None
    font = None
    marker_image = None

    def load_images(self):
        if Zombie.images is None:
            Zombie.images = {
                name: [load_image(f'./zombie/{name} ({i}).png') for i in range(1, 11)]
                for name in ANIMATION_NAMES
            }
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')

    def __init__(self, x=None, y=None):
        self.load_images()
        self.x = x if x is not None else random.randint(100, get_canvas_width() - 100)
        self.y = y if y is not None else random.randint(100, get_canvas_height() - 100)
        self.dir = 0.0  # 이동 방향 (라디안)
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0  # 주운 공의 개수

        self.tx, self.ty = 1000, 1000  # 목표 위치
        self.patrol_locations = [
            (43, 274), (1118, 274), (1050, 494), (575, 804),
            (235, 991), (575, 804), (1050, 494), (1118, 274),
        ]
        self.patrol_index = 0
        self.blackboard = py_trees.blackboard.Client(name='Zombie')
        self.blackboard.register_key(key='target', access=py_trees.common.Access.WRITE)
        self.blackboard.target = (self.tx, self.ty)

        # SetRandomLocation은 재사용 가능한 임의 목적지 리프 노드로 남겨 둔다.
        # 실제 기본 이동은 지정된 순찰 지점을 순서대로 돈다.
        self.patrol_tree = py_trees.composites.Sequence(
            name='Patrol', memory=True,
            children=[
                SetPatrolLocation(self),
                MoveTo(self, name='MoveToPatrol'),
                AdvancePatrolLocation(self),
            ],
        )
        self.chase_tree = py_trees.composites.Sequence(
            name='ChaseBoy', memory=False,
            children=[IsBoyWithinSevenMeters(self), MoveTo(self, name='MoveToBoy')],
        )
        # Selector의 첫 자식(추적)이 성공/실행 중이면 순찰을 즉시 중단한다.
        # 소년이 범위를 벗어난 뒤 Patrol은 아직 증가하지 않은 patrol_index를 다시 쓴다.
        self.behavior_tree = py_trees.trees.BehaviourTree(
            py_trees.composites.Selector(
                name='ChaseOrPatrol', memory=False,
                children=[self.chase_tree, self.patrol_tree],
            )
        )

    def update(self):
        dt = game_framework.frame_time
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * dt) % FRAMES_PER_ACTION
        self.behavior_tree.tick()
        print(f'[Zombie Tree] {self.behavior_tree.root.status.name}')

    def draw(self):
        image = Zombie.images[self.state][int(self.frame)]
        if math.cos(self.dir) < 0:  # 왼쪽을 향하고 있으면 좌우 반전
            image.composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            image.draw(self.x, self.y, 100, 100)
        Zombie.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        Zombie.marker_image.draw(self.tx + 25, self.ty - 25)  # 목표 위치 표시
        draw_rectangle(*self.get_bb())

    # 바운딩 박스: (left, bottom, right, top)
    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1
