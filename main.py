import tkinter as tk
from tkinter import messagebox
import json, os, random, math
from datetime import datetime

DATA_FILE = "sleep_data.json"

class SleepApp:
    def __init__(self, root):
        self.root = root
        self.root.title("睡眠記録")
        self.root.geometry("980x600")
        self.root.configure(bg="#0a1122")

        self.records = self.load_data()
        self.sort_records()

        title = tk.Label(root, text="睡眠記録", bg="#0a1122", fg="#ffffff", font=("Yu Gothic UI", 20, "bold"))
        title.pack(pady=8)

        main = tk.Frame(root, bg="#0a1122")
        main.pack(fill="both", expand=True)

        # 左：入力
        left = tk.Frame(main, bg="#0a1122")
        left.pack(side="left", padx=10, fill="y")

        box = tk.LabelFrame(left, text="記録入力", bg="#162037", fg="#ffffff", labelanchor="n")
        box.pack(pady=10)

        today = datetime.now().strftime("%Y-%m-%d")
        tk.Label(box, text="日付(YYYY-MM-DD)", bg="#162037", fg="#ffffff").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.date_entry = tk.Entry(box, width=15)
        self.date_entry.insert(0, today)
        self.date_entry.grid(row=0, column=1, padx=6, pady=4)

        tk.Label(box, text="寝た時刻(HH:MM)", bg="#162037", fg="#ffffff").grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.bed_entry = tk.Entry(box, width=10)
        self.bed_entry.grid(row=1, column=1, padx=6, pady=4)

        tk.Label(box, text="起きた時刻(HH:MM)", bg="#162037", fg="#ffffff").grid(row=2, column=0, sticky="w", padx=6, pady=4)
        self.wake_entry = tk.Entry(box, width=10)
        self.wake_entry.grid(row=2, column=1, padx=6, pady=4)

        tk.Label(box, text="睡眠時間(h)", bg="#162037", fg="#ffffff").grid(row=3, column=0, sticky="w", padx=6, pady=4)
        self.hour_entry = tk.Entry(box, width=10)
        self.hour_entry.grid(row=3, column=1, padx=6, pady=4)

        tk.Label(box, text="目覚めの良さ(1〜5)", bg="#162037", fg="#ffffff").grid(row=4, column=0, sticky="w", padx=6, pady=4)
        self.quality_var = tk.IntVar(value=3)
        tk.Spinbox(box, from_=1, to=5, width=5, textvariable=self.quality_var).grid(row=4, column=1, padx=6, pady=4, sticky="w")

        tk.Button(box, text="保存する", bg="#3750a0", fg="white",
                  command=self.add_or_update_record).grid(row=5, column=0, columnspan=2, pady=8)

        # 中央：グラフ（スクロール付き）
        mid = tk.Frame(main, bg="#0a1122")
        mid.pack(side="left", fill="both", expand=True, padx=5)

        self.scroll_x = tk.Scrollbar(mid, orient="horizontal")
        self.scroll_x.pack(side="bottom", fill="x")

        self.canvas = tk.Canvas(mid, width=600, height=400, bg="#0c1530",
                                highlightthickness=0, xscrollcommand=self.scroll_x.set)
        self.canvas.pack(fill="both", expand=True)
        self.scroll_x.config(command=self.canvas.xview)

        # 右：一覧
        right = tk.Frame(main, bg="#0a1122")
        right.pack(side="right", padx=10, fill="y")

        tk.Label(right, text="記録一覧（選択で編集）", bg="#0a1122", fg="#ffffff").pack(anchor="w")
        self.listbox = tk.Listbox(right, width=25, height=20)
        self.listbox.pack(pady=4, fill="y")
        self.listbox.bind("<<ListboxSelect>>", self.on_select_record)

        self.refresh_listbox()
        self.draw_chart()

    # ---------- データ関連 ----------
    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for r in data:
                    if "quality" not in r:
                        r["quality"] = 3
                return data
            except:
                return []
        return []

    def save_data(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.records, f, ensure_ascii=False, indent=2)

    def sort_records(self):
        # 日付のゼロ埋め忘れにも対応して並べ替え
        def to_dt(r):
            try:
                return datetime.strptime(r["date"], "%Y-%m-%d")
            except ValueError:
                # うまくいかなかったらそのまま文字列比較
                return r["date"]
        self.records.sort(key=to_dt)

    def parse_time_to_minutes(self, tstr):
        parts = tstr.split(":")
        if len(parts) != 2:
            raise ValueError
        hh = int(parts[0])
        mm = int(parts[1])
        return hh * 60 + mm

    def calc_sleep_hours(self, bed_str, wake_str):
        bed_min = self.parse_time_to_minutes(bed_str)
        wake_min = self.parse_time_to_minutes(wake_str)
        diff = wake_min - bed_min
        if diff < 0:
            diff += 24 * 60
        return round(diff / 60, 2)

    # ---------- 入力保存 ----------
    def add_or_update_record(self):
        d = self.date_entry.get().strip()
        hour_str = self.hour_entry.get().strip()
        bed_str = self.bed_entry.get().strip()
        wake_str = self.wake_entry.get().strip()
        q = self.quality_var.get()

        if not d:
            messagebox.showwarning("エラー", "日付を入力してください。")
            return
        try:
            datetime.strptime(d, "%Y-%m-%d")
        except:
            messagebox.showwarning("エラー", "日付はYYYY-MM-DD形式で入力してください。")
            return

        # 時間の決定
        hours = None
        if hour_str:
            try:
                hours = float(hour_str)
            except:
                messagebox.showwarning("エラー", "睡眠時間は数値で入力してください。")
                return
        else:
            if bed_str and wake_str:
                try:
                    hours = self.calc_sleep_hours(bed_str, wake_str)
                except:
                    messagebox.showwarning("エラー", "時刻はHH:MM形式で入力してください。")
                    return
            else:
                messagebox.showwarning("エラー", "睡眠時間か、就寝・起床の両方を入力してください。")
                return

        updated = False
        for r in self.records:
            if r["date"] == d:
                r["hours"] = hours
                r["quality"] = q
                r["bedtime"] = bed_str
                r["waketime"] = wake_str
                updated = True
                break
        if not updated:
            self.records.append({
                "date": d,
                "hours": hours,
                "quality": q,
                "bedtime": bed_str,
                "waketime": wake_str
            })

        self.sort_records()
        self.save_data()
        self.refresh_listbox()
        self.draw_chart()

    def refresh_listbox(self):
        self.listbox.delete(0, tk.END)
        # 並びも古い→新しいで表示
        for r in self.records:
            self.listbox.insert(tk.END, f"{r['date']}  {r['hours']}h  Q{r['quality']}")

    def on_select_record(self, e):
        if not self.listbox.curselection():
            return
        r = self.records[self.listbox.curselection()[0]]
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, r["date"])
        self.hour_entry.delete(0, tk.END)
        self.hour_entry.insert(0, str(r["hours"]))
        self.quality_var.set(r["quality"])
        self.bed_entry.delete(0, tk.END)
        self.bed_entry.insert(0, r.get("bedtime", ""))
        self.wake_entry.delete(0, tk.END)
        self.wake_entry.insert(0, r.get("waketime", ""))

    # ---------- 描画 ----------
    def draw_star(self, x, y, outer=12, inner=5, fill="#fff5ab"):
        # 五芒星を描く
        points = []
        for i in range(10):
            angle = math.radians(90 + i * 36)  # 上向きに
            r = outer if i % 2 == 0 else inner
            px = x + r * math.cos(angle)
            py = y - r * math.sin(angle)
            points.extend([px, py])
        self.canvas.create_polygon(points, fill=fill, outline=fill)

    def draw_chart(self):
        self.canvas.delete("all")

        if not self.records:
            self.canvas.create_text(300, 200, text="まだデータがありません", fill="#aaa")
            return

        # 背景の星（上は少し空ける）
        for _ in range(90):
            x, y = random.randint(0, 2000), random.randint(70, 390)
            size = random.choice([1, 2])
            color = random.choice(["#ffffff", "#d7e9ff", "#b0d0ff"])
            self.canvas.create_oval(x, y, x+size, y+size, fill=color, outline=color)

        w, h = 600, 400
        base_w = max(w, 120 + len(self.records) * 120)
        self.canvas.config(scrollregion=(0, 0, base_w, h))

        # 配置パラメータ（少し下げたまま）
        pad_left, pad_right, pad_top, pad_mid, pad_bottom = 65, 25, 80, 270, 50
        plot_w = base_w - pad_left - pad_right
        top_h = pad_mid - pad_top - 10
        bottom_h = h - pad_mid - pad_bottom

        # 現在時刻の表示（右上）
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.canvas.create_text(base_w - 10, pad_top - 50, text=f"現在時刻：{now_str}",
                                fill="#a8b2ff", font=("Yu Gothic UI", 8), anchor="ne")

        max_h = max(r["hours"] for r in self.records)
        if max_h < 8:
            max_h = 8
        max_q = 5
        n = len(self.records)

        # 古い→新しいでそのままxを並べる
        if n == 1:
            x_positions = [pad_left + plot_w / 2]
        else:
            x_positions = [pad_left + i * (plot_w / (n - 1)) for i in range(n)]

        self.canvas.create_text(pad_left, pad_top - 25, text="睡眠時間と目覚めの良さ",
                                fill="#ffffff", font=("Yu Gothic UI", 11, "bold"), anchor="w")

        # 平均ライン＋月
        avg_hours = sum(r["hours"] for r in self.records) / len(self.records)
        avg_y = pad_top + top_h * (1 - avg_hours / max_h)
        self.canvas.create_line(pad_left, avg_y, base_w - pad_right, avg_y,
                                fill="#556fa5", dash=(3, 3))
        moon_x = pad_left - 38
        self.canvas.create_oval(moon_x-6, avg_y-6, moon_x+6, avg_y+6, fill="#ffe7aa", outline="#ffe7aa")
        self.canvas.create_oval(moon_x-1, avg_y-7, moon_x+7, avg_y+7, fill="#0c1530", outline="#0c1530")
        self.canvas.create_text(moon_x-6, avg_y, text="平均", fill="#ffe7aa",
                                font=("Yu Gothic UI", 7), anchor="e")

        # 補助線
        for i in range(0, int(max_h)+1, 2):
            y = pad_top + top_h * (1 - i / max_h)
            self.canvas.create_line(pad_left, y, base_w - pad_right, y, fill="#1a2545")
            self.canvas.create_text(pad_left - 12, y, text=str(i),
                                    fill="#d0d6ff", font=("Yu Gothic UI", 8), anchor="e")

        # 折れ線用ポイント
        hours_pts = []
        for idx, r in enumerate(self.records):
            x = x_positions[idx]
            y = pad_top + top_h * (1 - r["hours"] / max_h)
            hours_pts.append((x, y))

        # 折れ線
        for i in range(len(hours_pts) - 1):
            self.canvas.create_line(*hours_pts[i], *hours_pts[i+1],
                                    fill="#9fb4ff", width=2.3, smooth=True)

        # 点と数値
        for idx, (x, y) in enumerate(hours_pts):
            self.canvas.create_oval(x-4, y-4, x+4, y+4, outline="#ffffff",
                                    fill="#101a2f", width=1.2)
            self.canvas.create_text(x, y-14, text=f"{self.records[idx]['hours']:.1f}",
                                    fill="#ffffff", font=("Yu Gothic UI", 8))

        # 棒グラフ
        bar_base = h - pad_bottom
        bar_top = pad_mid + 10
        area_h = bar_base - bar_top
        bar_w = 26

        # 最高スコア日のインデックス
        best_q = max(r["quality"] for r in self.records)
        best_index = None
        for idx, r in enumerate(self.records):
            if r["quality"] == best_q:
                best_index = idx
                break

        for idx, r in enumerate(self.records):
            q = r["quality"]
            bar_h = area_h * (q / max_q)
            x = x_positions[idx]
            self.canvas.create_rectangle(x-bar_w/2, bar_base-bar_h, x+bar_w/2, bar_base,
                                         fill="#ffd481", outline="")
            self.canvas.create_text(x, bar_base-bar_h-10, text=f"Q{q}",
                                    fill="#ffecc0", font=("Yu Gothic UI", 8))

            # 最高スコア日に星を載せる（棒から35px上に浮かせる）
            if idx == best_index:
                star_y = bar_base - bar_h - 35
                self.draw_star(x, star_y, outer=11, inner=5, fill="#fff7c9")

            self.canvas.create_text(x, h-15, text=r["date"][5:], fill="#ffffff", font=("Yu Gothic UI", 8))

if __name__ == "__main__":
    root = tk.Tk()
    SleepApp(root)
    root.mainloop()
