"""1.0.19: 「공대 계획」 창 — 우리 공대 택틱(울라텍 큰 알 시각 · 남쪽 구역)을 저장한다.

공대마다 택틱이 달라서, 비워 두면 큰 알 시각은 판정하지 않고 보스 기믹으로 정해진 것만 판정한다.
저장 위치: 데이터 폴더의 raid_plans.json (이 PC에만).
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from live import raid_plans as RP
from live import ui_theme as T
from live.public_paths import public_home
from live.ui_theme import RoundButton

FONT = "Segoe UI"
PLAN_ID = "mine"


def plan_file():
    return public_home() / RP.PLAN_FILE_NAME


def current() -> dict:
    data = RP.load([plan_file()])
    p = next((p for p in data.get("plans") or [] if p.get("id") == PLAN_ID), None) or {}
    u = p.get("ulatek") or {}
    return {"name": p.get("name") or "", "pick": u.get("bigEggPick") or "", "put": u.get("bigEggPut") or "",
            "south": u.get("south") or ""}


def save_values(name: str, pick: str, put: str, south: str, path=None) -> dict:
    """입력값 확인 → raid_plans.json 저장. 시각이 이상하면 ValueError."""
    for label, v in (("큰 알 집기", pick), ("큰 알 넣기", put)):
        if v.strip() and RP.parse_mmss(v.strip()) is None:
            raise ValueError(f"{label} 시각은 4:18 처럼 적어 주세요.")
    south = south if south in RP.SOUTH_TACTICS else ""
    ul = {k: v for k, v in (("bigEggPick", pick.strip()), ("bigEggPut", put.strip()), ("south", south)) if v}
    data = {"default": PLAN_ID,
            "plans": [{"id": PLAN_ID, "name": name.strip() or "우리 공대", "members": [], "ulatek": ul}]}
    RP.save(data, path or plan_file())
    return data


def clear(path=None) -> None:
    RP.save({"plans": []}, path or plan_file())


SOUTH_SHORT = {   # 1.1.0: 라디오 줄은 짧게 · 자세한 설명은 아래 흐린 글로 (긴 한 줄이 창 밖으로 잘리던 것)
    "shield_first": "1번 · 보호막 알 먼저",
    "big_first": "2번 · 큰 알 먼저",
    "shield_two_then_big": "3번 · 보호막 알 2개만 깨고 큰 알",   # 1.4.0
}


class PlanWindow:
    def __init__(self, app):
        self.app = app
        cur = current()
        w = tk.Toplevel(app)
        w.title("공대 계획")
        w.configure(bg=T.PAGE_BG)
        w.minsize(480, 420)
        self.win = w
        try:
            body, title = T.resolve_families(w)
        except Exception:
            body, title = FONT, FONT
        PAD = 18
        self._wrapped = []   # (위젯, 왼쪽 들여쓰기) · 창 너비가 바뀌면 줄바꿈 폭을 다시 맞춤

        def label(parent, text, size=10, fg=T.TEXT, bold=False, family=None, indent=0):
            lb = tk.Label(parent, text=text, bg=T.PAGE_BG, fg=fg,
                          font=(family or body, size, "bold" if bold else "normal"),
                          justify="left", anchor="w", wraplength=500)
            self._wrapped.append((lb, indent))
            return lb

        label(w, "공대 계획", 15, bold=True, family=title).pack(fill="x", padx=PAD, pady=(16, 4))
        label(w, "공대마다 택틱이 달라서 우리 공대 시각을 적어 두면 그 기준으로 판정합니다. "
                 "비워 두면 시각은 판정하지 않고 보스 기믹(안 집은 큰 알 · 20초 · 유체 광폭 등)만 봅니다. "
                 "저장한 뒤 트라이를 「다시 분석」하면 새 기준으로 나옵니다.", 9, T.MUTED).pack(fill="x", padx=PAD)

        box = tk.Frame(w, bg=T.PAGE_BG)
        box.pack(fill="x", padx=PAD, pady=(14, 0))
        self.v_name = tk.StringVar(value=cur["name"])
        self.v_pick = tk.StringVar(value=cur["pick"])
        self.v_put = tk.StringVar(value=cur["put"])
        self.v_south = tk.StringVar(value=cur["south"])

        def entry(parent, var, width):
            # 1.1.0: 기본 tk 입력칸(밝은 바탕)이 어두운 화면에서 튀던 것 → 카드색 바탕 · 얇은 테두리 · 누르면 주황 테두리
            return tk.Entry(parent, textvariable=var, width=width, font=(body, 10), bg=T.CARD_BG, fg=T.TEXT,
                            insertbackground=T.TEXT, disabledbackground=T.PANEL_BG, relief="flat", bd=0,
                            highlightthickness=1, highlightbackground=T.CARD_BORDER, highlightcolor=T.ORANGE)

        def row(r, text, var, hint, width):
            tk.Label(box, text=text, anchor="w", bg=T.PAGE_BG, fg=T.TEXT, font=(body, 10)).grid(
                row=r, column=0, sticky="w", pady=4, padx=(0, 12))
            cell = tk.Frame(box, bg=T.PAGE_BG)   # 입력칸 바로 옆에 예시 (칸 길이가 달라도 붙어 있게)
            cell.grid(row=r, column=1, sticky="w", pady=4)
            entry(cell, var, width).pack(side="left", ipady=4, ipadx=4)
            if hint:
                tk.Label(cell, text=hint, bg=T.PAGE_BG, fg=T.MUTED, font=(body, 9), anchor="w").pack(side="left", padx=(10, 0))

        row(0, "공대 이름", self.v_name, "", 20)
        sec = label(box, "울라텍 신화 · 알방", 11, T.ORANGE, True, family=title)
        sec.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(14, 2))
        row(2, "큰 알 집기", self.v_pick, "예) 4:18", 8)
        row(3, "큰 알 넣기", self.v_put, "예) 4:30 · 1초 넘으면 늦음", 8)

        south = tk.Frame(w, bg=T.PAGE_BG)
        south.pack(fill="x", padx=PAD, pady=(14, 0))
        label(south, "남쪽 구역 (큰 알 + 보호막 알 2개)", 10, bold=True).pack(fill="x")
        label(south, "우리 공대가 하는 방식을 고르세요. 고르지 않아도 트라이마다 「실제 1번처럼 / 2번처럼 / 2개 깸」은 로그로 보여 줍니다.",
              9, T.MUTED).pack(fill="x", pady=(2, 6))
        for value, short in (("", "정하지 않음"),
                             ("shield_first", SOUTH_SHORT["shield_first"]),
                             ("big_first", SOUTH_SHORT["big_first"]),
                             ("shield_two_then_big", SOUTH_SHORT["shield_two_then_big"])):
            tk.Radiobutton(south, text=short, value=value, variable=self.v_south, bg=T.PAGE_BG, fg=T.TEXT,
                           selectcolor=T.CARD_BG, activebackground=T.PAGE_BG, activeforeground=T.TEXT,
                           highlightthickness=0, bd=0, font=(body, 10), anchor="w",
                           tristatevalue="__none__").pack(fill="x", pady=(4, 0))   # 1.1.0: 기본 tristate 값이 "" 라 「정하지 않음」 일 때 세 개가 다 찍혀 보이던 것
            if value:
                label(south, RP.SOUTH_DESC[value], 9, T.MUTED, indent=26).pack(fill="x", padx=(26, 0))

        btns = tk.Frame(w, bg=T.PAGE_BG)
        btns.pack(fill="x", padx=PAD, pady=(18, 0))
        RoundButton(btns, text="저장", kind="accent", command=self.save, font=(body, 10), outer=T.PAGE_BG, pady=5).pack(side="left")
        RoundButton(btns, text="계획 지우기", command=self.clear, font=(body, 9), outer=T.PAGE_BG, pady=5).pack(side="left", padx=(6, 0))
        self.status = tk.StringVar(value="")
        st = tk.Label(w, textvariable=self.status, bg=T.PAGE_BG, fg=T.MUTED, font=(body, 9), anchor="w",
                      justify="left", wraplength=500)
        st.pack(fill="x", padx=PAD, pady=(10, 16))
        self._wrapped.append((st, 0))

        def rewrap(_e=None):
            width = max(300, w.winfo_width() - 2 * PAD - 4)
            for wd, indent in self._wrapped:
                try:
                    wd.configure(wraplength=width - indent)
                except tk.TclError:
                    pass
        w.bind("<Configure>", lambda e: rewrap() if e.widget is w else None)

        # 창 크기: 내용에 맞춤 (600 폭 기준) · 앱 창 가운데 (화면 밖으로 안 나가게)
        w.update_idletasks()
        width = 600
        rewrap()
        w.update_idletasks()
        height = max(420, w.winfo_reqheight())
        try:
            ax, ay, aw, ah = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
            x = ax + max(0, (aw - width) // 2)
            y = ay + max(0, (ah - height) // 3)
            sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
            x = min(max(0, x), max(0, sw - width))
            y = min(max(0, y), max(0, sh - height - 40))
            w.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            w.geometry(f"{width}x{height}")

    def save(self):
        try:
            data = save_values(self.v_name.get(), self.v_pick.get(), self.v_put.get(), self.v_south.get())
        except ValueError as e:
            messagebox.showwarning("공대 계획", str(e), parent=self.win)
            return
        self.status.set("저장했습니다 · " + RP.plan_line(RP.resolve(None, data)))

    def clear(self):
        clear()
        self.v_pick.set("")
        self.v_put.set("")
        self.v_south.set("")
        self.status.set("계획을 지웠습니다 · 시각 판정 안 함")


def open_window(app) -> None:
    win = getattr(app, "_raid_plan_window", None)
    try:
        if win is not None and win.win.winfo_exists():
            win.win.deiconify()
            win.win.lift()
            return
    except Exception:
        pass
    app._raid_plan_window = PlanWindow(app)
