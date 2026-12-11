import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk


class MapMaker:
    def __init__(self, root):
        self.root = root
        self.root.title("Track Maker")
        self.root.geometry("1100x750")

        self.rectangles = []
        self.selected = None
        self.file_path = None

        # 배경 이미지
        self.background_image = None
        self.background_photo = None

        # 좌표계: 0~500
        self.scale = 1
        self.offset_x = 250
        self.offset_z = 250

        self.create_ui()

        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Configure>", lambda e: self.draw())

    def create_ui(self):
        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True)

        map_frame = ttk.Frame(main)
        map_frame.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(
            map_frame,
            bg="#252525",
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        panel = ttk.Frame(main, padding=10, width=230)
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)

        ttk.Label(
            panel,
            text="Track Maker",
            font=("Arial", 16, "bold")
        ).pack(pady=10)

        ttk.Button(
            panel,
            text="이미지 불러오기",
            command=self.load_background
        ).pack(fill="x", pady=3)

        ttk.Button(
            panel,
            text="이미지 제거",
            command=self.remove_background
        ).pack(fill="x", pady=3)

        ttk.Separator(panel).pack(fill="x", pady=12)

        ttk.Button(
            panel, text="트랙 열기",
            command=self.load_file
        ).pack(fill="x", pady=3)

        ttk.Button(
            panel, text="트랙 저장",
            command=self.save_file
        ).pack(fill="x", pady=3)

        ttk.Button(
            panel, text="다른 이름으로 저장",
            command=self.save_as
        ).pack(fill="x", pady=3)

        ttk.Separator(panel).pack(fill="x", pady=12)

        ttk.Label(
            panel,
            text="사각형 속성",
            font=("Arial", 11, "bold")
        ).pack(pady=5)

        self.entries = {}

        fields = [
            ("X 좌표", "x"),
            ("Z 좌표", "z"),
            ("X 크기", "sx"),
            ("Z 크기", "sz"),
        ]

        for label, key in fields:
            ttk.Label(panel, text=label).pack(anchor="w")

            entry = ttk.Entry(panel)
            entry.pack(fill="x", pady=(0, 7))

            self.entries[key] = entry

        ttk.Button(
            panel,
            text="속성 적용",
            command=self.apply_changes
        ).pack(fill="x", pady=3)

        ttk.Separator(panel).pack(fill="x", pady=12)

        ttk.Button(
            panel,
            text="사각형 추가",
            command=self.add_rectangle
        ).pack(fill="x", pady=3)

        ttk.Button(
            panel,
            text="사각형 삭제",
            command=self.delete_rectangle
        ).pack(fill="x", pady=3)

        self.info = ttk.Label(
            panel,
            text="사각형을 선택하세요.",
            wraplength=200
        )
        self.info.pack(pady=15)

    # ---------------------------------
    # 배경 이미지
    # ---------------------------------

    def load_background(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg"),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        try:
            image = Image.open(path).convert("RGB")

            # 이미지 크기를 500 x 500으로 통일
            self.background_image = image.resize(
                (500, 500),
                Image.Resampling.LANCZOS
            )

            self.draw()

        except Exception as e:
            messagebox.showerror(
                "이미지 읽기 오류",
                str(e)
            )

    def remove_background(self):
        self.background_image = None
        self.background_photo = None
        self.draw()

    # ---------------------------------
    # 파일 읽기
    # ---------------------------------

    def load_file(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        try:
            rectangles = []

            with open(path, "r") as f:
                for line in f.readlines():
                    if not line.strip():
                        continue

                    values = tuple(
                        map(float, line.strip().split(","))
                    )

                    if len(values) != 6:
                        raise ValueError(
                            "각 행은 숫자 6개여야 합니다."
                        )

                    x, y, z, sx, sy, sz = values

                    rectangles.append({
                        "x": x,
                        "y": y,
                        "z": z,
                        "sx": sx,
                        "sy": sy,
                        "sz": sz
                    })

            self.rectangles = rectangles
            self.file_path = path
            self.selected = None

            self.clear_entries()
            self.draw()

        except Exception as e:
            messagebox.showerror(
                "파일 읽기 오류",
                str(e)
            )

    # ---------------------------------
    # 파일 저장
    # ---------------------------------

    def save_file(self):
        if not self.file_path:
            self.save_as()
            return

        self.write_file(self.file_path)

    def save_as(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )

        if path:
            self.file_path = path
            self.write_file(path)

    def write_file(self, path):
        try:
            with open(path, "w") as f:
                for r in self.rectangles:
                    line = (
                        f'{r["x"]}, {r["y"]}, {r["z"]}, '
                        f'{r["sx"]}, {r["sy"]}, {r["sz"]}\n'
                    )
                    f.write(line)

            messagebox.showinfo(
                "저장 완료",
                "파일을 저장했습니다."
            )

        except Exception as e:
            messagebox.showerror(
                "저장 오류",
                str(e)
            )

    # ---------------------------------
    # 사각형 추가 / 삭제
    # ---------------------------------

    def add_rectangle(self):
        r = {
            "x": 0.0,
            "y": 1.5,
            "z": 0.0,
            "sx": 10.0,
            "sy": 5.0,
            "sz": 10.0
        }

        self.rectangles.append(r)
        self.selected = len(self.rectangles) - 1

        self.update_entries()
        self.draw()

    def delete_rectangle(self):
        if self.selected is None:
            return

        del self.rectangles[self.selected]

        self.selected = None

        self.clear_entries()
        self.draw()

    # ---------------------------------
    # 속성 편집
    # ---------------------------------

    def update_entries(self):
        if self.selected is None:
            return

        r = self.rectangles[self.selected]

        for key, entry in self.entries.items():
            entry.delete(0, tk.END)
            entry.insert(0, str(r[key]))

        self.info.config(
            text=f"선택된 사각형: {self.selected + 1}"
        )

    def clear_entries(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)

        self.info.config(text="사각형을 선택하세요.")

    def apply_changes(self):
        if self.selected is None:
            return

        try:
            r = self.rectangles[self.selected]

            for key, entry in self.entries.items():
                value = float(entry.get())

                if key in ("sx", "sz") and value <= 0:
                    raise ValueError(
                        "크기는 0보다 커야 합니다."
                    )

                r[key] = value

            self.draw()

        except ValueError as e:
            messagebox.showerror(
                "입력 오류",
                str(e)
            )

    # ---------------------------------
    # 좌표 변환
    # ---------------------------------

    def calculate_scale(self):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()

        if cw <= 1 or ch <= 1:
            return

        padding = 30

        # 항상 500 x 500 좌표 기준
        self.scale = min(
            (cw - padding * 2) / 500,
            (ch - padding * 2) / 500
        )

    def world_to_screen(self, x, z):
        cx = self.canvas.winfo_width() / 2
        cy = self.canvas.winfo_height() / 2

        sx = cx + x * self.scale
        sy = cy - z * self.scale

        return sx, sy

    # ---------------------------------
    # 맵 그리기
    # ---------------------------------

    def draw(self):
        self.canvas.delete("all")

        self.calculate_scale()

        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()

        if cw <= 1 or ch <= 1:
            return

        cx, cy = cw / 2, ch / 2

        # 배경 이미지
        if self.background_image is not None:

            size = max(1, int(500 * self.scale))

            resized = self.background_image.resize(
                (size, size),
                Image.Resampling.LANCZOS
            )

            self.background_photo = ImageTk.PhotoImage(
                resized
            )

            self.canvas.create_image(
                cx,
                cy,
                image=self.background_photo,
                anchor="center"
            )

        # 이미지 영역 경계
        left, top = self.world_to_screen(-250, 250)
        right, bottom = self.world_to_screen(250, -250)

        self.canvas.create_rectangle(
            left, top, right, bottom,
            outline="#ffffff",
            width=1
        )

        # 좌표축: X=0, Z=0
        self.canvas.create_line(
            left, bottom, right, bottom,
            fill="#00ccff",
            width=2
        )

        self.canvas.create_line(
            left, top, left, bottom,
            fill="#00ccff",
            width=2
        )

        self.canvas.create_text(
            right - 10,
            bottom + 15,
            text="X (500)",
            fill="white"
        )

        self.canvas.create_text(
            left + 25,
            top + 10,
            text="Z (500)",
            fill="white"
        )

        # 사각형
        for i, r in enumerate(self.rectangles):

            half_x = r["sx"] / 2
            half_z = r["sz"] / 2

            x1, z1 = self.world_to_screen(
                r["x"] - half_x,
                r["z"] + half_z
            )

            x2, z2 = self.world_to_screen(
                r["x"] + half_x,
                r["z"] - half_z
            )

            selected = (i == self.selected)

            color = (
                "#ff9933"
                if selected
                else "#4488cc"
            )

            outline = (
                "#ffffff"
                if selected
                else "#aaccff"
            )

            self.canvas.create_rectangle(
                x1, z1, x2, z2,
                fill=color,
                outline=outline,
                width=2 if selected else 1
            )

            self.canvas.create_text(
                (x1 + x2) / 2,
                (z1 + z2) / 2,
                text=str(i + 1),
                fill="white"
            )

        self.canvas.create_text(
            10, 10,
            anchor="nw",
            text=f"Rectangles: {len(self.rectangles)}",
            fill="white"
        )

    # ---------------------------------
    # 마우스 선택
    # ---------------------------------

    def on_click(self, event):
        self.selected = None

        for i in reversed(range(len(self.rectangles))):
            r = self.rectangles[i]

            x1, z1 = self.world_to_screen(
                r["x"] - r["sx"] / 2,
                r["z"] + r["sz"] / 2
            )

            x2, z2 = self.world_to_screen(
                r["x"] + r["sx"] / 2,
                r["z"] - r["sz"] / 2
            )

            if (
                x1 <= event.x <= x2
                and z1 <= event.y <= z2
            ):
                self.selected = i
                break

        self.update_entries()
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = MapMaker(root)
    root.mainloop()
