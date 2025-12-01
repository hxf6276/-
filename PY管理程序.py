#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PY管理程序.py
说明：
- 在同一目录下保存/读取 button_config.json（如果不存在则自动生成默认配置）。
- 界面：可动态添加按钮（不限数量），按钮竖直排列，鼠标悬停显示说明（tooltip）。
- 点击按钮前弹出二次确认。右键（或 mac 上 Ctrl+左键）呼出二级菜单：修改名称 / 删除 / 重新配置脚本路径 / 修改提示说明。
- 配置文件在运行时自动校验并做必要修复，防止由于格式错误导致程序崩溃（修复你遇到的 "string indices" 错误）。
"""

import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
import json
import subprocess
import os
import sys
import shutil
from typing import Any
import tkinter.colorchooser as colorchooser

# 配置文件路径优先放在用户目录 ~/my python/button_config.json
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# 用户目录配置文件路径
USER_CONFIG_FILE = os.path.expanduser('~/my python/button_config.json')
CONFIG_FILE = USER_CONFIG_FILE  # 优先使用用户目录

# 默认配置（首次运行使用），支持全局配置（如 venv_python）
default_config = {
    "venv_python": "",
    "buttons": [
        {"name": "按钮1", "desc": "这是按钮1提示（悬停显示）", "path": "", "color": None, "run_in_terminal": True},
        {"name": "按钮2", "desc": "这是按钮2提示（悬停显示）", "path": "", "color": None, "run_in_terminal": True},
        {"name": "按钮3", "desc": "这是按钮3提示（悬停显示）", "path": "", "color": None, "run_in_terminal": True},
        {"name": "按钮4", "desc": "这是按钮4提示（悬停显示）", "path": "", "color": None, "run_in_terminal": True},
        {"name": "按钮5", "desc": "这是按钮5提示（悬停显示）", "path": "", "color": None, "run_in_terminal": True}
    ]
}


def safe_write_json(path: str, data: Any):
    """写配置前先备份旧文件（如果存在），然后写入新文件。"""
    try:
        if os.path.exists(path):
            bak = path + ".bak"
            shutil.copy2(path, bak)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[WARN] 写配置失败：{e}")


def try_convert_dict_to_list(obj):
    """
    如果 JSON 是 dict，尝试把它转换成 list（兼容旧格式）。
    """
    if not isinstance(obj, dict):
        return None
    # 如果已是新版格式（有 buttons 字段），直接返回 buttons
    if "buttons" in obj and isinstance(obj["buttons"], list):
        return obj["buttons"]
    # 否则尝试老格式转换
    result = []
    for k, v in obj.items():
        if k == "venv_python":
            continue
        if isinstance(v, str):
            result.append({"name": k, "desc": v, "path": "", "color": None})
        elif isinstance(v, dict):
            name = k
            desc = v.get("desc", v.get("desciption", ""))
            path = v.get("path", v.get("script", ""))
            color = v.get("color", None)
            result.append({"name": name, "desc": desc or "", "path": path or "", "color": color})
        else:
            continue
    return result if result else None


def validate_and_fix_list(lst):
    """确保是 list 且每项是包含 name/desc/path/color/run_in_terminal 的 dict，缺失字段补空字符串或 None，run_in_terminal 默认为 True"""
    fixed = []
    for i, item in enumerate(lst):
        if not isinstance(item, dict):
            continue
        name = item.get("name", f"按钮{i+1}")
        desc = item.get("desc", "")
        path = item.get("path", "")
        color = item.get("color", None)
        run_in_terminal = item.get("run_in_terminal")
        if run_in_terminal is None:
            run_in_terminal = True
        fixed.append({"name": name, "desc": desc, "path": path, "color": color, "run_in_terminal": run_in_terminal})
    return fixed


def load_config():
    """
    加载配置，优先使用用户目录 ~/my python/button_config.json。
    如果不存在则创建默认配置到该目录。
    保留 SCRIPT_DIR 逻辑作为备份或默认路径。
    返回 dict 格式。
    """
    # 确保用户目录存在
    user_config_dir = os.path.dirname(USER_CONFIG_FILE)
    if not os.path.exists(user_config_dir):
        try:
            os.makedirs(user_config_dir, exist_ok=True)
        except Exception as e:
            print(f"[WARN] 创建用户配置目录失败：{e}")

    # 优先检查用户目录配置文件
    if not os.path.exists(USER_CONFIG_FILE):
        # 若用户目录下没有配置文件，则写入默认配置
        try:
            safe_write_json(USER_CONFIG_FILE, default_config)
            print(f"[INFO] 未找到配置文件，已生成默认配置：{USER_CONFIG_FILE}")
        except Exception as e:
            print(f"[ERROR] 无法写默认配置：{e}")
        return default_config.copy()

    # 若用户目录下有配置文件，则直接读取
    try:
        with open(USER_CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[ERROR] 读取/解析配置失败，已备份并恢复默认配置：{e}")
        try:
            content = open(USER_CONFIG_FILE, "r", encoding="utf-8").read()
            safe_write_json(USER_CONFIG_FILE + ".corrupt", content)
        except Exception:
            pass
        safe_write_json(USER_CONFIG_FILE, default_config)
        return default_config.copy()

    # 如果是 list（老格式），自动转为 dict 格式
    if isinstance(data, list):
        fixed = validate_and_fix_list(data)
        if not fixed:
            print("[WARN] 配置文件解析后为空或无有效项，使用默认配置。")
            safe_write_json(USER_CONFIG_FILE, default_config)
            return default_config.copy()
        result = {"venv_python": "", "buttons": fixed}
        safe_write_json(USER_CONFIG_FILE, result)
        return result

    # 如果是 dict（新格式或老格式）
    if isinstance(data, dict):
        # 新版格式
        if "buttons" in data and isinstance(data["buttons"], list):
            # 校验 buttons 字段
            fixed = validate_and_fix_list(data["buttons"])
            if fixed != data["buttons"]:
                data["buttons"] = fixed
                safe_write_json(USER_CONFIG_FILE, data)
            # 校验 venv_python 字段
            if "venv_python" not in data:
                data["venv_python"] = ""
                safe_write_json(USER_CONFIG_FILE, data)
            return data
        # 老格式 dict，转换为新版格式
        converted = try_convert_dict_to_list(data)
        if converted:
            result = {"venv_python": data.get("venv_python", ""), "buttons": validate_and_fix_list(converted)}
            safe_write_json(USER_CONFIG_FILE, result)
            return result
        else:
            print("[WARN] 配置为 dict，但无法转换为期望格式，备份并恢复默认配置。")
            safe_write_json(USER_CONFIG_FILE + ".bak", data)
            safe_write_json(USER_CONFIG_FILE, default_config)
            return default_config.copy()

    print("[WARN] 配置格式不被支持（非 list/dict），已备份并恢复默认配置。")
    safe_write_json(USER_CONFIG_FILE + ".bak", data)
    safe_write_json(USER_CONFIG_FILE, default_config)
    return default_config.copy()


def save_config(cfg):
    """保存配置（覆盖），在内部做备份。cfg 必须是 dict，保持 venv_python 字段。"""
    # 只保留 venv_python 和 buttons 字段
    data_to_save = {
        "venv_python": cfg.get("venv_python", ""),
        "buttons": cfg.get("buttons", [])
    }
    safe_write_json(CONFIG_FILE, data_to_save)


def run_script(path: str, run_in_terminal: bool = True):
    """
    运行配置的脚本，确保：
    1. 所有 .py 均使用 sys.executable（即打包自带 Python），无论虚拟环境/系统 Python。
    2. run_in_terminal 控制是否在终端显示输出。
    3. 路径一律用绝对路径，避免打包后路径指向错误。
    4. 不依赖 config['venv_python']。
    5. 支持 .sh、其它类型，终端调用逻辑保留。
    6. 路径带空格/中文也能执行。
    7. 只执行用户配置的脚本，不会再启动当前程序自身。
    """
    if not path:
        messagebox.showwarning("提示", "路径未配置！")
        return
    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        if not messagebox.askyesno("确认 - 路径不存在", f"指定路径不存在：\n{abs_path}\n仍要尝试以命令方式运行吗？"):
            return

    if not messagebox.askyesno("确认执行", f"确定要执行吗？\n{abs_path}"):
        return

    try:
        ext = os.path.splitext(abs_path)[1].lower()
        #这里写系统上配置好的虚拟环境
        python_exec = "/Users/hxf/venv/bin/python"

        # .py 文件
        if ext == ".py":
            py_cmd = f'"{python_exec}" "{abs_path}"'
            if not run_in_terminal:
                # 后台运行
                subprocess.Popen([python_exec, abs_path])
                return
            if sys.platform.startswith("darwin"):
                # macOS: 使用 AppleScript 打开 Terminal 并运行
                import shlex
                escaped_cmd = py_cmd.replace('"', '\\"')
                script = f'tell application "Terminal" to do script "{escaped_cmd}"'
                try:
                    subprocess.Popen(["osascript", "-e", script])
                except Exception:
                    # 备用: open -a Terminal
                    subprocess.Popen(["open", "-a", "Terminal", abs_path])
            elif os.name == "nt":
                # Windows: 用 start cmd /k，路径加引号防止空格问题
                cmd = f'start cmd /k "{python_exec}" "{abs_path}"'
                subprocess.Popen(cmd, shell=True)
            elif sys.platform.startswith("linux"):
                # Linux: 优先 gnome-terminal, fallback x-terminal-emulator, xterm
                term_cmd = f'"{python_exec}" "{abs_path}"; exec bash'
                try:
                    subprocess.Popen(['gnome-terminal', '--', 'bash', '-c', term_cmd])
                except Exception:
                    try:
                        subprocess.Popen(['x-terminal-emulator', '-e', f'bash -c \'{term_cmd}\''])
                    except Exception:
                        subprocess.Popen(['xterm', '-e', f'{term_cmd}'])
            else:
                subprocess.Popen([python_exec, abs_path])
        elif ext in (".sh",):
            sh_cmd = f'/bin/bash "{abs_path}"'
            if not run_in_terminal:
                subprocess.Popen(["/bin/bash", abs_path])
                return
            if sys.platform.startswith("darwin"):
                escaped_cmd = sh_cmd.replace('"', '\\"')
                script = f'tell application "Terminal" to do script "{escaped_cmd}"'
                try:
                    subprocess.Popen(["osascript", "-e", script])
                except Exception:
                    subprocess.Popen(["open", "-a", "Terminal", abs_path])
            elif os.name == "nt":
                bash_path = shutil.which("bash")
                if bash_path:
                    cmd = f'start cmd /k "{bash_path}" "{abs_path}"'
                else:
                    cmd = f'start cmd /k "{abs_path}"'
                subprocess.Popen(cmd, shell=True)
            elif sys.platform.startswith("linux"):
                term_cmd = f'/bin/bash "{abs_path}"; exec bash'
                try:
                    subprocess.Popen(['gnome-terminal', '--', 'bash', '-c', term_cmd])
                except Exception:
                    try:
                        subprocess.Popen(['x-terminal-emulator', '-e', f'bash -c \'{term_cmd}\''])
                    except Exception:
                        subprocess.Popen(['xterm', '-e', f'{term_cmd}'])
            else:
                subprocess.Popen(["/bin/bash", abs_path])
        else:
            # 其它类型，系统默认程序打开
            if sys.platform.startswith("darwin"):
                subprocess.Popen(["open", abs_path])
            elif os.name == "nt":
                os.startfile(abs_path)  # type: ignore
            else:
                subprocess.Popen(["xdg-open", abs_path])
    except Exception as e:
        messagebox.showerror("执行错误", f"执行失败：{e}")
        print(f"[ERROR] 执行失败：{e}")


class CreateToolTip:
    def __init__(self, widget, text, wraplength=200):
        self.widget = widget
        self.text = text or ""
        self.wraplength = wraplength
        self.tipwindow = None
        widget.bind("<Enter>", self.show_tip)
        widget.bind("<Leave>", self.hide_tip)
        widget.bind("<Motion>", self.motion)

    def show_tip(self, event=None):
        if self.tipwindow or not self.text:
            return
        screen_width = self.widget.winfo_screenwidth()
        tip_width = self.wraplength + 20
        widget_right = self.widget.winfo_rootx() + self.widget.winfo_width()
        if widget_right + tip_width > screen_width:
            x = self.widget.winfo_rootx() - tip_width - 4
        else:
            x = widget_right + 4
        y = self.widget.winfo_rooty()
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        try:
            tw.wm_attributes("-topmost", True)
        except Exception:
            pass
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                         font=("Arial", 14), wraplength=self.wraplength)
        label.pack(ipadx=6, ipady=3)

    def motion(self, event=None):
        if self.tipwindow:
            screen_width = self.widget.winfo_screenwidth()
            tip_width = self.wraplength + 20
            widget_right = self.widget.winfo_rootx() + self.widget.winfo_width()
            if widget_right + tip_width > screen_width:
                x = self.widget.winfo_rootx() - tip_width - 4
            else:
                x = widget_right + 4
            y = self.widget.winfo_rooty()
            try:
                self.tipwindow.wm_geometry(f"+{x}+{y}")
            except Exception:
                pass

    def hide_tip(self, event=None):
        if self.tipwindow:
            try:
                self.tipwindow.destroy()
            except Exception:
                pass
        self.tipwindow = None


def create_rounded_button(parent, text, desc, color, command, menu_callback, width=240, height=30, radius=22, outline_color="#bbbbbb", outline_width=1):
    """
    在 parent 上创建一个真实圆角按钮（Canvas+create_text），返回主容器Frame。
    - 使用 Canvas 绘制圆角矩形和文字，事件绑定在 Canvas。
    """
    frame = tk.Frame(parent, bg=parent.cget("bg"))
    canvas = tk.Canvas(
        frame,
        width=width,
        height=height,
        bd=0,
        highlightthickness=0,
        relief='flat',
        bg=parent.cget("bg")
    )
    x0, y0, x1, y1 = outline_width, outline_width, width - outline_width, height - outline_width
    r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
    fill_color = color if color else "#ffffff"
    # Draw rounded rectangle (poly method for anti-aliasing)
    points = [
        x0 + r, y0,
        x1 - r, y0,
        x1, y0,
        x1, y0 + r,
        x1, y1 - r,
        x1, y1,
        x1 - r, y1,
        x0 + r, y1,
        x0, y1,
        x0, y1 - r,
        x0, y0 + r,
        x0, y0
    ]
    # Draw arcs for corners
    canvas.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, extent=90, fill=fill_color, outline=fill_color, width=0)
    canvas.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, extent=90, fill=fill_color, outline=fill_color, width=0)
    canvas.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, extent=90, fill=fill_color, outline=fill_color, width=0)
    canvas.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, extent=90, fill=fill_color, outline=fill_color, width=0)
    # Draw rectangles to fill between arcs
    canvas.create_rectangle(x0 + r, y0, x1 - r, y1, fill=fill_color, outline=fill_color, width=0)
    canvas.create_rectangle(x0, y0 + r, x1, y1 - r, fill=fill_color, outline=fill_color, width=0)
    # Draw outline (single rounded rectangle, no fill)
    # Polyline outline for rounded rectangle
    canvas.create_line(x0 + r, y0, x1 - r, y0, fill=outline_color, width=outline_width)
    canvas.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, extent=90, style='arc', outline=outline_color, width=outline_width)
    canvas.create_line(x1, y0 + r, x1, y1 - r, fill=outline_color, width=outline_width)
    canvas.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, extent=90, style='arc', outline=outline_color, width=outline_width)
    canvas.create_line(x1 - r, y1, x0 + r, y1, fill=outline_color, width=outline_width)
    canvas.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, extent=90, style='arc', outline=outline_color, width=outline_width)
    canvas.create_line(x0, y1 - r, x0, y0 + r, fill=outline_color, width=outline_width)
    canvas.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, extent=90, style='arc', outline=outline_color, width=outline_width)
    # Draw text (left aligned)
    text_id = canvas.create_text(
        x0 + r + 6, (y0 + y1) // 2,
        text=text,
        anchor="w",
        font=("Arial", 13),
        fill="#222222"
    )
    canvas.place(x=0, y=0, width=width, height=height)
    frame.config(width=width, height=height)
    frame.pack_propagate(False)
    # 绑定点击事件
    def on_left_click(event):
        command()
    canvas.bind("<Button-1>", on_left_click)
    # 右键菜单
    canvas.bind("<Button-3>", menu_callback)
    canvas.bind("<Control-Button-1>", menu_callback)
    # tooltip
    CreateToolTip(canvas, desc)
    return frame

def create_buttons(root, cfg):
    """渲染按钮列表（每次刷新都会先清空 button_frame，然后重建按钮），最后在列表末尾放入一个添加按钮。"""
    for widget in button_frame.winfo_children():
        widget.destroy()

    # cfg 必须是 dict，按钮在 cfg["buttons"]
    btns = cfg.get("buttons", []) if isinstance(cfg, dict) else cfg
    for i, item in enumerate(btns):
        if not isinstance(item, dict):
            continue
        name = item.get("name", f"按钮{i+1}")
        desc = item.get("desc", "")
        path = item.get("path", "")
        color = item.get("color", None)
        run_in_terminal = item.get("run_in_terminal", True)

        # 使用BooleanVar绑定状态
        run_term_var = tk.BooleanVar(value=run_in_terminal)

        menu = tk.Menu(root, tearoff=0)
        menu.add_command(label="修改按钮名称", command=(lambda idx=i: modify_name(idx)))
        menu.add_command(label="修改提示说明", command=(lambda idx=i: modify_desc(idx)))
        menu.add_command(label="重新配置脚本", command=(lambda idx=i: reconfigure_path(idx)))
        menu.add_command(label="修改按钮颜色", command=(lambda idx=i: modify_color(idx)))
        menu.add_command(label="恢复默认颜色", command=(lambda idx=i: restore_default_color(idx)))

        # 运行后打开/不打开终端
        def toggle_run_in_terminal(idx=i, var=run_term_var):
            btns = config.get("buttons", [])
            if idx < 0 or idx >= len(btns):
                return
            curr = btns[idx].get("run_in_terminal", True)
            btns[idx]["run_in_terminal"] = not curr
            save_config(config)
            # 立即刷新按钮及菜单显示
            create_buttons(root, config)

        # 动态设置菜单文字
        run_term_label = "运行后打开终端" if run_term_var.get() else "运行后不打开终端"
        menu.add_command(
            label=run_term_label,
            command=(lambda idx=i, var=run_term_var: toggle_run_in_terminal(idx, var))
        )
        menu.add_command(label="删除按钮", command=(lambda idx=i: delete_button(idx)))

        def popup_menu(event, m=menu):
            # 每次弹出菜单前刷新“运行后打开终端/运行后不打开终端”菜单项文字
            btns = config.get("buttons", [])
            if i < 0 or i >= len(btns):
                return
            curr_val = btns[i].get("run_in_terminal", True)
            label = "运行后打开终端" if curr_val else "运行后不打开终端"
            # 运行后打开终端菜单项始终是第6项(从0开始)
            # 由于前面5项, 第5项是恢复默认颜色, 第6项是我们要的
            menu.entryconfig(5, label=label)
            m.tk_popup(event.x_root, event.y_root)

        btn_frame = create_rounded_button(
            button_frame, name, desc, color,
            command=lambda p=path, rit=run_in_terminal: run_script(p, run_in_terminal=rit),
            menu_callback=popup_menu
        )
        btn_frame.pack(pady=4, anchor="w", fill="x")

    # 添加新按钮（圆角按钮），与其他按钮间距一致
    def add_popup_menu(event):
        pass  # 不需要右键菜单
    add_btn_frame = create_rounded_button(
        button_frame, "+ 添加新按钮", "添加新按钮", None,
        command=add_button,
        menu_callback=add_popup_menu
    )
    # 让添加按钮靠近底部边界（与上方按钮间距一致）
    add_btn_frame.pack(pady=12, anchor="w", fill="x")

    adjust_window_height()


def adjust_window_height():
    """根据按钮数量重新计算窗口高度，宽度固定270，高度= min(按钮数量*45+40, 屏幕高度*0.6)"""
    btn_count = len(config.get("buttons", [])) + 1  # 包含“添加新按钮”
    screen_height = root.winfo_screenheight()
    calc_height = min(btn_count * 45 + 40, int(screen_height * 0.6))
    # 保持窗口居中
    x = (root.winfo_screenwidth() - 270) // 2
    y = (screen_height - calc_height) // 2
    root.geometry(f"270x{calc_height}+{x}+{y}")


def modify_name(idx: int):
    """修改按钮名称"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    new_name = simpledialog.askstring("修改名称", "请输入新的按钮名称：", initialvalue=btns[idx].get("name", ""))
    if new_name is not None:
        btns[idx]["name"] = new_name
        save_config(config)
        create_buttons(root, config)


def delete_button(idx: int):
    """删除按钮"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    if messagebox.askyesno("确认删除", f"确定要删除按钮 “{btns[idx].get('name','')}” 吗？"):
        btns.pop(idx)
        save_config(config)
        create_buttons(root, config)


def reconfigure_path(idx: int):
    """重新选择脚本/文件路径"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    new_path = filedialog.askopenfilename(title="选择脚本或程序")
    if new_path:
        btns[idx]["path"] = new_path
        save_config(config)
        create_buttons(root, config)


def modify_desc(idx: int):
    """修改按钮提示说明"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    new_desc = simpledialog.askstring("修改提示说明", "请输入新的提示说明：", initialvalue=btns[idx].get("desc", ""))
    if new_desc is not None:
        btns[idx]["desc"] = new_desc
        save_config(config)
        create_buttons(root, config)


def modify_color(idx: int):
    """修改按钮颜色"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    initial_color = btns[idx].get("color", None)
    color_tuple = colorchooser.askcolor(color=initial_color, title="选择按钮颜色")
    if color_tuple and color_tuple[1]:
        btns[idx]["color"] = color_tuple[1]
        save_config(config)
        create_buttons(root, config)

# 新增：恢复按钮颜色
def restore_default_color(idx: int):
    """恢复按钮颜色为默认(None)"""
    global config
    btns = config.get("buttons", [])
    if idx < 0 or idx >= len(btns):
        return
    if btns[idx].get("color") is not None:
        btns[idx]["color"] = None
        save_config(config)
        create_buttons(root, config)


def add_button():
    """添加新按钮（名称 -> 提示 -> 选择路径）"""
    global config
    btns = config.get("buttons", [])
    new_name = simpledialog.askstring("添加按钮", "请输入按钮名称：")
    if new_name:
        new_desc = simpledialog.askstring("添加按钮", "请输入按钮提示说明（悬停显示）：", initialvalue="这是新按钮提示")
        new_path = filedialog.askopenfilename(title="选择脚本或程序")
        btns.append({"name": new_name, "desc": new_desc or "", "path": new_path or "", "color": None, "run_in_terminal": True})
        save_config(config)
        create_buttons(root, config)


def on_mousewheel(event):
    if sys.platform == 'darwin':
        # For macOS
        canvas.yview_scroll(int(-1 * (event.delta)), "units")
    elif event.num == 4:
        canvas.yview_scroll(-1, "units")
    elif event.num == 5:
        canvas.yview_scroll(1, "units")
    else:
        # For Windows
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


# === 主程序入口 ===
if __name__ == "__main__":
    config = load_config()

    root = tk.Tk()
    root.title("快捷运行PY程序")
    root.resizable(False, False)

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    btn_count = len(config.get("buttons", [])) + 1  # 包含“添加新按钮”
    calc_height = min(btn_count * 45 + 40, int(screen_height * 0.6))
    win_width = 270
    x = (screen_width - win_width) // 2
    y = (screen_height - calc_height) // 2
    root.geometry(f"{win_width}x{calc_height}+{x}+{y}")

    # 按钮显示区域（不使用滚动条）
    main_frame = tk.Frame(root)
    main_frame.pack(fill="both", expand=True, padx=8, pady=8)

    canvas = tk.Canvas(main_frame)
    button_frame = tk.Frame(canvas)

    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    button_frame.bind("<Configure>", on_frame_configure)

    canvas.create_window((0, 0), window=button_frame, anchor="nw")
    canvas.pack(fill="both", expand=True)

    # 绑定鼠标滚轮事件，实现滚动
    canvas.bind_all("<MouseWheel>", on_mousewheel)
    canvas.bind_all("<Button-4>", on_mousewheel)
    canvas.bind_all("<Button-5>", on_mousewheel)

    # 渲染按钮（内部会把“添加新按钮”放在末尾）
    create_buttons(root, config)

    root.mainloop()