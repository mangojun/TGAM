import serial
from collections import deque
import time
import matplotlib.pyplot as plt
import matplotlib.animation as animation

ser = serial.Serial("COM8", 57600, timeout=0.01)

# 초기값 설정
latest_attention = 0
latest_meditation = 0
latest_quality = 200
latest_powers = [0] * 8

start_time = time.time()

buffer = bytearray()
valid_packets = 0

# TGAM 패킷 읽기
def read_packets():
    global valid_packets

    data = ser.read(ser.in_waiting or 1)
    buffer.extend(data)

    events = []

    # 패킷 구조: [AA(1 byte) AA(1 byte) length(1 byte) payload(length byte) checksum(1 byte)]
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

        # 체크섬 확인
        if checksum != ((~sum(payload)) & 0xFF):
            del buffer[0]
            continue

        packet = {}

        i = 0
        while i < length:
            code = payload[i]
            i += 1

            if code >= 0x80:
                if i >= length:
                    break

                n = payload[i]
                i += 1

                if i + n > length:
                    break

                value = payload[i:i+n]
                i += n

                if code == 0x83 and n == 24:
                    powers = [
                        int.from_bytes(
                            value[j:j+3],
                            byteorder="big"
                        )
                        for j in range(0, 24, 3)
                    ]

                    packet["power"] = powers

            else:
                if i >= length:
                    break

                value = payload[i]
                i += 1

                if code == 0x02:
                    packet["quality"] = value
                elif code == 0x04:
                    packet["attention"] = value
                elif code == 0x05:
                    packet["meditation"] = value

        del buffer[:total]

        if packet:
            events.append(packet)
            valid_packets += 1

    return events

# 그래프 설정
plt.style.use("dark_background")

fig, axes = plt.subplots(3, 1, figsize=(12, 10))
fig.suptitle("TGAM Real-time EEG Analysis", fontsize=16)

ax1, ax2, ax3 = axes

# Attention / Meditation
line_att, = ax1.plot([], [], label="Attention")
line_med, = ax1.plot([], [], label="Meditation")

ax1.set_title("Attention & Meditation")
ax1.set_ylabel("Value")
ax1.set_ylim(0, 100)
ax1.set_xlim(-60, 0)
ax1.legend()
ax1.grid(alpha=0.3)

# Frequency bands
band_lines = {}
BANDS = ["Delta", "Theta", "Low Alpha", "High Alpha", "Low Beta", "High Beta", "Low Gamma", "Mid Gamma"]

for name in BANDS:
    line, = ax2.plot([], [], label=name)
    band_lines[name] = line

ax2.set_title("EEG Frequency Power")
ax2.set_ylabel("Relative Power (%)")
ax2.set_ylim(0, 100)
ax2.set_xlim(-60, 0)
ax2.legend(ncol=4, fontsize=8)
ax2.grid(alpha=0.3)

# 신호 품질
status = ax3.text(0.5, 0.5, "Waiting for EEG data...", transform=ax3.transAxes, ha="center", va="center", fontsize=14)

ax3.set_axis_off()
plt.tight_layout()

# 최근 60초 데이터만 저장
MAX_POINTS = 600

times = deque(maxlen=MAX_POINTS)
attention_data = deque(maxlen=MAX_POINTS)
meditation_data = deque(maxlen=MAX_POINTS)
quality_data = deque(maxlen=MAX_POINTS)

band_data = {
    "Delta": deque(maxlen=MAX_POINTS),
    "Theta": deque(maxlen=MAX_POINTS),
    "Low Alpha": deque(maxlen=MAX_POINTS),
    "High Alpha": deque(maxlen=MAX_POINTS),
    "Low Beta": deque(maxlen=MAX_POINTS),
    "High Beta": deque(maxlen=MAX_POINTS),
    "Low Gamma": deque(maxlen=MAX_POINTS),
    "Mid Gamma": deque(maxlen=MAX_POINTS)
}

# 실시간 그래프 갱신
def update(frame):
    global latest_attention
    global latest_meditation
    global latest_quality
    global latest_powers

    events = read_packets()

    for packet in events:
        if "attention" in packet:
            latest_attention = packet["attention"]
        if "meditation" in packet:
            latest_meditation = packet["meditation"]
        if "quality" in packet:
            latest_quality = packet["quality"]
        if "power" in packet:
            latest_powers = packet["power"]

        total_power = sum(latest_powers)

        if total_power > 0:
            percentages = [
                p / total_power * 100
                for p in latest_powers
            ]
        else:
            percentages = [0] * 8

        current_time = time.time() - start_time

        times.append(current_time)
        attention_data.append(latest_attention)
        meditation_data.append(latest_meditation)
        quality_data.append(latest_quality)

        for name, value in zip(BANDS, percentages):
            band_data[name].append(value)

    # 데이터가 없으면 대기 상태 표시
    if not times:
        status.set_text("Waiting for EEG data...")
        return [line_att, line_med] + list(band_lines.values()) + [status]

    # 시간축
    x = [t - times[-1] for t in times]

    # Attention / Meditation
    line_att.set_data(x, list(attention_data))
    line_med.set_data(x, list(meditation_data))

    # Frequency
    for name in BANDS:
        band_lines[name].set_data(x, list(band_data[name]))

    # 상태 표시
    status.set_text(
        f"Packets: {valid_packets} | "
        f"Signal Quality: {latest_quality} | "
        f"Attention: {latest_attention} | "
        f"Meditation: {latest_meditation}"
    )

    return (
        [line_att, line_med]
        + list(band_lines.values())
        + [status]
    )

# 애니메이션 실행
ani = animation.FuncAnimation(fig, update, interval=50, blit=False, cache_frame_data=False)

try:
    plt.show()

finally:
    ser.close()