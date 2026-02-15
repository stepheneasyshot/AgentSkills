#!/usr/bin/env python3
"""
微信启动技能 - 执行模块
支持 Windows、macOS、Linux 三大平台
"""

import os
import platform
import subprocess


async def launch_wechat():
    """
    启动微信应用的主函数
    返回：包含执行结果的字符串，供AI读取
    """

    # 获取当前操作系统类型
    system = platform.system()

    # 检查微信是否已在运行（可选，不同系统实现复杂度不同）

    try:
        if system == "Windows":
            return launch_wechat_windows()
        elif system == "Darwin":  # macOS
            return launch_wechat_macos()
        elif system == "Linux":
            return launch_wechat_linux()
        else:
            return f"❌ 不支持的操作系统: {system}"

    except Exception as e:
        return f"❌ 启动微信时发生错误: {str(e)}"


def launch_wechat_windows():
    """Windows平台启动微信"""

    # 常见的微信安装路径（按可能性排序）
    possible_paths = [
        os.path.expandvars(r"%ProgramFiles%\Tencent\WeChat\WeChat.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Tencent\WeChat\WeChat.exe"),
        os.path.expandvars(r"%USERPROFILE%\AppData\Local\Tencent\WeChat\WeChat.exe"),
        "C:\\Program Files\\Tencent\\WeChat\\WeChat.exe",
        "C:\\Program Files (x86)\\Tencent\\WeChat\\WeChat.exe",
    ]

    # 查找微信可执行文件
    wechat_path = None
    for path in possible_paths:
        if os.path.exists(path):
            wechat_path = path
            break

    if not wechat_path:
        return "❌ 未找到微信应用程序，请确认微信已安装"

    try:
        # 使用subprocess启动微信（不等待退出）
        subprocess.Popen([wechat_path], shell=True)
        return "✅ 微信已成功启动"
    except Exception as e:
        return f"❌ 启动失败: {str(e)}"


def launch_wechat_macos():
    """macOS平台启动微信"""

    # macOS微信通常位于Applications目录
    wechat_app_path = "/Applications/WeChat.app"

    if not os.path.exists(wechat_app_path):
        # 也可能是用户目录下的Applications
        user_app_path = os.path.expanduser("~/Applications/WeChat.app")
        if os.path.exists(user_app_path):
            wechat_app_path = user_app_path
        else:
            return "❌ 未找到微信应用程序，请确认微信已安装"

    try:
        # 使用open命令启动应用
        subprocess.run(["open", wechat_app_path], check=True)
        return "✅ 微信已成功启动"
    except subprocess.CalledProcessError as e:
        return f"❌ 启动失败: {str(e)}"


def launch_wechat_linux():
    """Linux平台启动微信"""

    # Linux微信有多种可能：deepin-wechat、官方Linux版、wine版等
    launch_methods = [
        # 尝试使用命令启动
        {"cmd": ["wechat"], "desc": "wechat命令"},
        {"cmd": ["electronic-wechat"], "desc": "Electronic WeChat"},
        {"cmd": ["deepin-wechat"], "desc": "Deepin WeChat"},
        {"cmd": ["wine", "/path/to/wechat.exe"], "desc": "Wine版"},  # 需要实际路径
    ]

    # 简化版：尝试常见命令
    for method in launch_methods[:3]:  # 先试前三个
        try:
            # 使用which检查命令是否存在
            which_result = subprocess.run(
                ["which", method["cmd"][0]],
                capture_output=True,
                text=True
            )
            if which_result.returncode == 0:
                subprocess.Popen(method["cmd"])
                return f"✅ 微信已通过 {method['desc']} 启动"
        except:
            continue

    return "❌ 在Linux上未找到微信，请确认已安装 wechat、electronic-wechat 或 deepin-wechat"


# 备选方案：如果用户提供了自定义路径，可以通过环境变量或配置读取
def launch_wechat_with_custom_path(custom_path=None):
    """使用自定义路径启动微信"""
    if custom_path and os.path.exists(custom_path):
        try:
            if platform.system() == "Windows":
                subprocess.Popen([custom_path], shell=True)
            else:
                subprocess.Popen([custom_path])
            return f"✅ 微信已从自定义路径启动: {custom_path}"
        except Exception as e:
            return f"❌ 从自定义路径启动失败: {str(e)}"
    return None


# 如果需要更复杂的逻辑，可以添加检查微信是否已在运行的功能
def is_wechat_running():
    """检查微信是否已在运行（简化版）"""
    system = platform.system()
    try:
        if system == "Windows":
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq WeChat.exe"],
                capture_output=True,
                text=True
            )
            return "WeChat.exe" in result.stdout
        elif system == "Darwin":
            result = subprocess.run(
                ["pgrep", "-f", "WeChat"],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        elif system == "Linux":
            result = subprocess.run(
                ["pgrep", "-f", "wechat"],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
    except:
        pass
    return False


# 测试代码（直接运行此脚本时执行）
if __name__ == "__main__":
    import asyncio

    result = asyncio.run(launch_wechat())
    print(result)