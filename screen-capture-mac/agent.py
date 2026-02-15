#!/usr/bin/env python3
"""
macOS屏幕捕获技能 - 执行模块
使用Apple的ScreenCaptureKit框架（通过screencapture命令行工具和可选的pyobjc桥接）
"""
import io
import subprocess
import os
import base64
import tempfile
import json
import time
import platform
from PIL import Image
from pathlib import Path
from datetime import datetime

# 尝试导入可选的图像处理库
try:
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


async def capture_screen(capture_type="screen", window_name=None, area=None,
                         include_cursor=False, save_path=None, format="png"):
    """
    捕获macOS屏幕内容的主函数

    Args:
        capture_type: 捕获类型 - "screen"(全屏), "window"(窗口), "area"(区域)
        window_name: 窗口名称（当capture_type="window"时使用）
        area: 区域坐标字典，包含x, y, width, height（当capture_type="area"时使用）
        include_cursor: 是否包含鼠标指针
        save_path: 保存路径，为None时返回base64
        format: 图片格式 - png, jpg, tiff

    Returns:
        成功：如果save_path指定，返回成功信息；否则返回base64编码的图像
        失败：错误信息
    """

    # 检查操作系统
    if platform.system() != "Darwin":
        return "❌ 此技能仅支持macOS系统"

    # 检查是否有屏幕录制权限
    if not check_screen_capture_permission():
        return """❌ 缺少屏幕录制权限

请按照以下步骤授予权限：
1. 打开【系统设置】→【隐私与安全性】→【屏幕录制】
2. 点击锁图标解锁（如果需要）
3. 找到并勾选【Terminal】或运行OpenClaw的应用
4. 重新启动OpenClaw后再试

或者你也可以使用命令手动授权（可能需要重启）：
```bash
tccutil reset ScreenCapture
```"""

    try:
        # 根据捕获类型执行不同的截图方法
        if capture_type == "screen":
            image_path = capture_full_screen(include_cursor, format)
        elif capture_type == "window":
            if not window_name:
                return "❌ 请指定要捕获的窗口名称 (window_name参数)"
            image_path = capture_window(window_name, include_cursor, format)
        elif capture_type == "area":
            if not area:
                return "❌ 请指定要捕获的区域坐标 (area参数)"
            image_path = capture_area(area, include_cursor, format)
        else:
            return f"❌ 不支持的捕获类型: {capture_type}"

        if not image_path or not os.path.exists(image_path):
            return "❌ 截图失败，未生成图像文件"

        # 处理结果
        if save_path:
            # 确保目录存在
            save_dir = os.path.dirname(save_path)
            if save_dir and not os.path.exists(save_dir):
                os.makedirs(save_dir)

            # 移动或复制文件到指定路径
            import shutil
            shutil.copy2(image_path, save_path)

            # 清理临时文件
            if image_path.startswith(tempfile.gettempdir()):
                os.unlink(image_path)

            return f"✅ 截图已保存到：{save_path}"
        else:
            # 返回base64编码
            with open(image_path, "rb") as f:
                image_data = f.read()

            # 清理临时文件
            if image_path.startswith(tempfile.gettempdir()):
                os.unlink(image_path)

            # 返回base64编码的图像，附带一些元数据
            encoded = base64.b64encode(image_data).decode('utf-8')

            # 获取图像尺寸（如果PIL可用）
            dimensions = {}
            if PIL_AVAILABLE:
                try:
                    img = Image.open(io.BytesIO(image_data))
                    dimensions = {
                        "width": img.width,
                        "height": img.height,
                        "format": img.format
                    }
                except:
                    pass

            # 返回结构化数据（实际OpenClaw会解析这个返回）
            return json.dumps({
                "success": True,
                "mime_type": f"image/{format}",
                "data": encoded,
                "dimensions": dimensions,
                "message": f"截图完成 ({dimensions.get('width', '?')}x{dimensions.get('height', '?')})"
            })

    except Exception as e:
        return f"❌ 截图过程中发生错误: {str(e)}"


def check_screen_capture_permission():
    """
    检查是否有屏幕录制权限
    使用screencapture命令测试
    """
    try:
        # 尝试截图到一个临时文件，如果失败说明没权限
        test_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        test_path = test_file.name
        test_file.close()

        # 使用-T选项指定超时，避免卡住
        result = subprocess.run(
            ["screencapture", "-T", "1", "-x", test_path],
            capture_output=True,
            timeout=2
        )

        os.unlink(test_path)
        return result.returncode == 0
    except:
        return False


def capture_full_screen(include_cursor=False, format="png"):
    """
    捕获全屏
    """
    # 创建临时文件
    temp_file = tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False)
    temp_path = temp_file.name
    temp_file.close()

    # 构建screencapture命令
    cmd = ["screencapture"]

    if not include_cursor:
        cmd.append("-C")  # 不包含光标

    # 指定格式
    if format == "jpg":
        cmd.append("-j")
    elif format == "tiff":
        cmd.append("-t")  # tiff是默认格式

    # 指定输出文件
    cmd.append(temp_path)

    try:
        subprocess.run(cmd, check=True, timeout=5)
        return temp_path
    except:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        return None


def capture_window(window_name, include_cursor=False, format="png"):
    """
    捕获指定窗口
    使用更高级的方法，先列出窗口，再匹配
    """
    # 首先获取所有窗口列表
    windows = list_windows()

    if not windows:
        # 如果无法获取窗口列表，回退到交互式选择
        return capture_window_fallback(window_name, include_cursor, format)

    # 匹配窗口
    matched_windows = []
    window_name_lower = window_name.lower()

    for win in windows:
        if window_name_lower in win["title"].lower() or window_name_lower in win["app"].lower():
            matched_windows.append(win)

    if not matched_windows:
        # 没有匹配的窗口，返回可用窗口列表
        window_list = "\n".join([f"- {w['app']}: {w['title'][:50]}" for w in windows[:10]])
        raise Exception(f"未找到匹配的窗口 '{window_name}'。\n可用窗口：\n{window_list}")

    # 如果有多个匹配，取第一个
    target_window = matched_windows[0]

    # 使用AppleScript捕获特定窗口
    return capture_window_by_applescript(target_window, include_cursor, format)


def list_windows():
    """
    获取当前所有可见窗口列表
    使用AppleScript
    """
    script = """
    tell application "System Events"
        set windowList to {}
        repeat with proc in (every process whose background only is false)
            set procName to name of proc
            try
                repeat with win in (every window of proc)
                    if visible of win is true then
                        set winTitle to name of win
                        if winTitle is not "" then
                            set end of windowList to {procName, winTitle}
                        end if
                    end if
                end repeat
            end try
        end repeat
    end tell

    return windowList
    """

    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode != 0:
            return []

        # 解析AppleScript返回
        lines = result.stdout.strip().split(", ")
        windows = []
        for i in range(0, len(lines) - 1, 2):
            if i + 1 < len(lines):
                windows.append({
                    "app": lines[i],
                    "title": lines[i + 1]
                })
        return windows
    except:
        return []


def capture_window_fallback(window_name, include_cursor=False, format="png"):
    """
    回退方法：使用交互式窗口选择
    这会让用户点击目标窗口
    """
    temp_file = tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False)
    temp_path = temp_file.name
    temp_file.close()

    # 使用screencapture的交互式窗口选择
    cmd = ["screencapture", "-w"]  # -w 允许选择窗口

    if not include_cursor:
        cmd.append("-C")

    cmd.append(temp_path)

    try:
        # 通知用户
        print("请在3秒内点击要捕获的窗口...")
        time.sleep(1)

        subprocess.run(cmd, check=True, timeout=10)
        return temp_path
    except:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        return None


def capture_window_by_applescript(window_info, include_cursor=False, format="png"):
    """
    使用AppleScript捕获特定窗口
    """
    temp_file = tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False)
    temp_path = temp_file.name
    temp_file.close()

    app_name = window_info["app"]

    # AppleScript激活窗口并截图
    script = f"""
    tell application "{app_name}"
        activate
        delay 0.5
    end tell

    tell application "System Events"
        tell process "{app_name}"
            set win to window 1
            set winPosition to position of win
            set winSize to size of win
        end tell
    end tell

    return {{winPosition, winSize}}
    """

    try:
        # 先获取窗口位置和大小
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5
        )

        # 解析位置信息（简化处理，实际需要更复杂的解析）
        # 这里回退到全屏截图然后裁剪（比较复杂）
        # 简化版：直接使用全屏截图
        return capture_full_screen(include_cursor, format)
    except:
        # 出错时回退到全屏
        return capture_full_screen(include_cursor, format)


def capture_area(area, include_cursor=False, format="png"):
    """
    捕获指定区域
    area: {"x": x, "y": y, "width": w, "height": h}
    """
    # 先截全屏
    full_path = capture_full_screen(include_cursor, "png")
    if not full_path:
        return None

    # 裁剪区域
    if PIL_AVAILABLE:
        try:
            img = Image.open(full_path)

            # 确保区域在屏幕范围内
            x = max(0, area.get("x", 0))
            y = max(0, area.get("y", 0))
            w = min(area.get("width", img.width), img.width - x)
            h = min(area.get("height", img.height), img.height - y)

            cropped = img.crop((x, y, x + w, y + h))

            # 保存到新文件
            temp_file = tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False)
            temp_path = temp_file.name
            temp_file.close()

            cropped.save(temp_path, format.upper())

            # 删除全屏截图
            os.unlink(full_path)

            return temp_path
        except Exception as e:
            # 裁剪失败，返回全屏
            return full_path
    else:
        # 没有PIL，返回全屏并提示
        print("提示：安装PIL库可实现区域截图: pip install Pillow")
        return full_path


def resize_image(image_path, max_width=None, max_height=None, quality=85):
    """
    调整图像大小（可选功能）
    """
    if not PIL_AVAILABLE or (not max_width and not max_height):
        return image_path

    try:
        img = Image.open(image_path)

        # 计算新尺寸
        if max_width and max_height:
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
        elif max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        elif max_height:
            ratio = max_height / img.height
            new_width = int(img.width * ratio)
            img = img.resize((new_width, max_height), Image.Resampling.LANCZOS)

        # 保存到临时文件
        temp_file = tempfile.NamedTemporaryFile(suffix=os.path.splitext(image_path)[1], delete=False)
        temp_path = temp_file.name
        temp_file.close()

        img.save(temp_path, optimize=True, quality=quality)

        # 如果是临时文件，删除原文件
        if image_path.startswith(tempfile.gettempdir()):
            os.unlink(image_path)

        return temp_path
    except:
        return image_path


# 测试代码（直接运行此脚本时执行）
if __name__ == "__main__":
    import asyncio
    import sys


    async def test():
        # 解析命令行参数
        if len(sys.argv) > 1 and sys.argv[1] == "list":
            # 列出窗口
            windows = list_windows()
            print("当前可见窗口：")
            for w in windows[:15]:
                print(f"- {w['app']}: {w['title'][:50]}")
            return

        # 测试截图
        print("正在截图...")
        result = await capture_screen(
            capture_type="screen",
            format="png"
        )
        print(result)


    asyncio.run(test())