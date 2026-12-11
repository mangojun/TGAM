from ursina import *
from ursina.shaders import lit_with_shadows_shader
from ursina import Texture
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import serial
import threading
from collections import deque
from PIL import Image

## 뇌파 부분
ser = serial.Serial("COM8", 57600, timeout=0.01)

latest_attention = 0
latest_meditation = 0

buffer = bytearray()

def read_eeg():
    global latest_attention, latest_meditation

    while True:
        data = ser.read(ser.in_waiting or 1)
        buffer.extend(data)

        while len(buffer) >= 4:
            if not (buffer[0] == 0xAA and buffer[1] == 0xAA):
                del buffer[0]
                continue

            length = buffer[2]

            if length > 169:
                del buffer[0]
                continue

            total = length + 4

            if len(buffer) < total:
                break

            payload = buffer[3:3 + length]
            checksum = buffer[3 + length]

            if checksum != ((~sum(payload)) & 0xFF):
                del buffer[0]
                continue

            i = 0

            while i < length:
                code = payload[i]
                i += 1

                if code >= 0x80:
                    if i >= length:
                        break

                    n = payload[i]
                    i += 1 + n

                else:
                    if i >= length:
                        break

                    value = payload[i]
                    i += 1

                    if code == 0x04:
                        latest_attention = value

                    elif code == 0x05:
                        latest_meditation = value

            del buffer[:total]


eeg_thread = threading.Thread(target=read_eeg, daemon=True)
eeg_thread.start()

## 그래프
MAX_POINTS = 100

attention_history = deque(maxlen=MAX_POINTS)
meditation_history = deque(maxlen=MAX_POINTS)

graph_timer = 0

fig = Figure(figsize=(4, 2.5), dpi=100)
ax = fig.add_subplot(111)

fig.patch.set_facecolor("#202530")
ax.set_facecolor("#202530")

ax.set_ylim(0, 100)
ax.set_xlim(0, MAX_POINTS - 1)

ax.set_title("EEG REAL-TIME", color="white")
ax.set_ylabel("Value", color="white")

ax.tick_params(colors="white")
ax.grid(alpha=0.2)

for spine in ax.spines.values():
    spine.set_color("#64748b")

line_attention, = ax.plot(
    [], [],
    color="#60a5fa",
    label="Attention"
)

line_meditation, = ax.plot(
    [], [],
    color="#fbbf24",
    label="Meditation"
)

ax.legend(
    facecolor="#202530",
    labelcolor="white",
    fontsize=8
)

canvas = FigureCanvasAgg(fig)

graph_image = Image.new("RGBA", (400, 250), (32, 37, 48, 255))
graph_texture = Texture(graph_image)

graph_ui = Entity(
    parent=camera.ui,
    model="quad",
    texture=graph_texture,
    scale=(0.4, 0.25),
    position=(0.55, 0.32),
    color=color.white
)

def update_graph():
    global graph_texture

    attention_history.append(latest_attention)
    meditation_history.append(latest_meditation)

    x = list(range(len(attention_history)))

    line_attention.set_data(
        x,
        list(attention_history)
    )

    line_meditation.set_data(
        x,
        list(meditation_history)
    )

    canvas.draw()

    graph_image = Image.fromarray(
        __import__('numpy').asarray(canvas.buffer_rgba()).copy()
    )

    graph_texture = Texture(graph_image)

    graph_ui.texture = graph_texture

## 게임 부분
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
restart_btn = Button(parent=menu, text='RESTART', scale=(0.3, 0.1), position=(0, -0.1))
menu.enabled = True

def restart():
    global car_vector, car_w

    car_vector = Vec3(0, 0, 0)
    car_w = 0
    car.position = (0, 0.5, 0)
    car.rotation = (0, 0, 0)

    menu.enabled = False

restart_btn.on_click = restart

def update():
    global car_vector, car_w

    if latest_attention > latest_meditation:
        car_vector += time.dt * car.forward / 4

    elif latest_attention < latest_meditation:
        car_w -= time.dt

    if held_keys['w']:
        car.position += car.forward / 4

    if held_keys['s']:
        car.position -= car.forward / 4

    if held_keys['a']:
        car_w -= time.dt

    if held_keys['d']:
        car_w += time.dt

    if held_keys['p']:
        restart()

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

    # 카메라 이동
    camera.position = car.position + Vec3(0, 10, 0) - CAMERA_DIST * car.forward / 4
    camera.rotation_y = car.rotation_y

    car_vector *= 0.9 ** (time.dt * 60)
    car_w *= 0.9 ** (time.dt * 60)

    # 그래프 갱신
    global graph_timer

    graph_timer += time.dt

    if graph_timer >= 0.1:
        update_graph()
        graph_timer = 0

app.run()