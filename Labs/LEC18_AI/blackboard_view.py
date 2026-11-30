from pico2d import load_image, load_font, get_canvas_height
import py_trees


class BlackboardView:
    """게임 블랙보드의 target 값을 왼쪽 위 칠판에 표시한다."""

    def __init__(self):
        self.image = load_image('blackboard.png')
        self.font = load_font('ENCR10B.TTF', 20)
        self.blackboard = py_trees.blackboard.Client(name='BlackboardView')
        self.blackboard.register_key(key='target', access=py_trees.common.Access.READ)

    def update(self):
        pass

    def draw(self):
        width, height = self.image.w, self.image.h
        x, y = width // 2 + 20, get_canvas_height() - height // 2 - 20
        self.image.draw(x, y)
        try:
            tx, ty = self.blackboard.target
            text = f'target: ({tx:.0f}, {ty:.0f})'
        except AttributeError:
            text = 'target: (none)'
        self.font.draw(x - width // 2 + 22, y + 8, text, (255, 255, 255))
