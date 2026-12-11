from ursina import *
from ursina.shaders import lit_with_shadows_shader

app = Ursina()

# 바닥
ground = Entity(
    model='plane',
    scale=500,
    color=color.white,
    texture='assets/track.png',
    shader=lit_with_shadows_shader
)

# 벽
with open('assets/track.txt') as track:
    WALLS = [tuple(map(float, line.strip().split(','))) for line in track.readlines()]
for w in WALLS:
    Entity(
        model='cube',
        color=color.gray,
        scale=w[3:],
        position=w[:3],
        texture = 'white_cube',
        shader=lit_with_shadows_shader,
        collider='box'
    )


# 자동차
car = Entity(
    model='cube',
    color=color.white,
    scale=(2, 1, 4),
    position=(0, 0.5, 0),
    texture='white_cube',
    shader=lit_with_shadows_shader,
    collider='box'
)
car_vector = Vec3(0, 0, 0)
car_w = 0
CAR_A = 600

# 카메라
camera.position = (0, 25, -18)
camera.rotation_x = 20
camera.rotation_y = 0
camera.rotation_z = 0
camera.fov = 90
CAMERA_DIST = 20

# 하늘
Sky()

# 그림자
sun = DirectionalLight(
    shadows=True,
    shadow_map_resolution=(4096, 4096)
)
sun.look_at(Vec3(1, -1, -1))

# UI
menu = Entity(parent=camera.ui)
Text(parent=menu, text='BRAIN ACCEL CLEAR', scale=5, position=(-0.6, 0.1), color=color.blue)
clear_time = Text(parent=menu, text='0.0', scale=3, position=(-0.6, 0.2), color=color.blue)
restart_btn = Button(parent=menu, text='RESTART', scale=(0.3, 0.1), position=(0, -0.1))
menu.enabled = False

start_time = time.time()
is_clear = False

def restart():
    global car_vector, car_w, start_time, is_clear

    car_vector = Vec3(0, 0, 0)
    car_w = 0
    car.position = (0, 0.5, 0)
    car.rotation = (0, 0, 0)

    menu.enabled = False
    start_time = time.time()
    is_clear = False

restart_btn.on_click = restart

def update():
    global car_vector, car_w, is_clear

    if held_keys['w']:
        car_vector += time.dt * car.forward / 4

    if held_keys['s']:
        car_vector -= time.dt * car.forward / 4

    if held_keys['a']:
        car_w -= time.dt

    if held_keys['d']:
        car_w += time.dt

    if held_keys['p']:
        print(car.position)

    # 자동차 충돌
    RAYS = 16

    for i in range(RAYS):
        angle = math.radians(i * 360 / RAYS)

        direction = (
            car.right * math.sin(angle)
            + car.forward * math.cos(angle)
        )

        hit = raycast(
            origin=car.world_position,
            direction=direction,
            distance=3,
            ignore=[car]
        )

        if hit.hit:
            normal = hit.normal.normalized()

            if car_vector.dot(normal) < 0:
                car_vector -= normal * car_vector.dot(normal)

    # 자동차 이동
    car.position += time.dt * CAR_A * car_vector
    car.rotation_y += time.dt * CAR_A * car_w

    if -230 < car.position.x < -210 and 210 < car.position.z < 230:
        menu.enabled = True
        if not is_clear: clear_time.text = time.time() - start_time
        is_clear = True

    # 카메라 이동
    camera.position = car.position + Vec3(0, 10, 0) - CAMERA_DIST * car.forward / 4
    camera.rotation_y = car.rotation_y

    car_vector *= 0.9 ** (time.dt * 60)
    car_w *= 0.9 ** (time.dt * 60)

app.run()