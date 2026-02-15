---
name: screen-capture-mac
description: 在macOS上截取屏幕内容，支持全屏、指定窗口或自定义区域截图
version: 1.0.0
author: Stephen
permissions: 需要macOS的屏幕录制权限(Screen Recording)
---

# macOS屏幕捕获技能 (Screen Capture for macOS)

## 1. Description
这是一个macOS专用的屏幕捕获技能，允许AI助手截取用户的屏幕内容。它基于Apple官方的ScreenCaptureKit框架实现[citation:9]，提供高性能、低延迟的屏幕捕获能力。可以捕获整个屏幕、特定应用程序窗口，或自定义区域。

## 2. When to use
当用户的提问包含以下意图时，请调用此技能：
- “帮我截个屏”
- “屏幕截图”
- “把当前屏幕内容发给我”
- “我想看你看到的画面”
- “捕获整个屏幕”
- “帮我截一下Chrome浏览器窗口”
- “截图并分析上面的内容”
- “把桌面截图保存下来”
- “Take a screenshot”
- “Capture my screen”

## 3. How to use

### 3.1 参数说明
调用此技能时，你可以指定以下参数：

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `capture_type` | string | 否 | "screen" | 捕获类型：`screen`(全屏)、`window`(指定窗口)、`area`(自定义区域) |
| `window_name` | string | 否 | None | 当`capture_type="window"`时，指定要捕获的窗口名称（支持模糊匹配） |
| `area` | object | 否 | None | 当`capture_type="area"`时，指定区域坐标 `{x, y, width, height}` |
| `include_cursor` | boolean | 否 | false | 是否在截图中包含鼠标指针[citation:10] |
| `save_path` | string | 否 | None | 截图保存路径，不指定则返回base64编码的图像数据 |
| `format` | string | 否 | "png" | 图片格式：`png`、`jpg`、`tiff`[citation:5][citation:10] |

### 3.2 执行步骤
1. **检查权限**：首先确认应用是否有屏幕录制权限，如果没有，引导用户前往系统设置开启[citation:4][citation:9]
2. **获取捕获目标**：
   - 全屏模式：获取所有可用的显示器列表，通常使用主显示器[citation:2]
   - 窗口模式：获取所有可见窗口列表，根据`window_name`匹配目标窗口[citation:2][citation:4]
   - 区域模式：根据提供的坐标计算捕获区域
3. **执行捕获**：使用macOS原生API截取指定内容[citation:9]
4. **处理图像**：可选地调整大小、转换格式
5. **返回结果**：
   - 如果指定了`save_path`，保存文件并返回文件路径
   - 否则返回base64编码的图像数据，方便AI直接"看到"画面

## 4. Edge cases

### 4.1 权限问题
- **症状**：用户首次使用时会弹出权限请求对话框[citation:4]
- **处理**：如果捕获失败并返回权限错误，请告知用户："我需要屏幕录制权限才能工作，请前往'系统设置 → 隐私与安全性 → 屏幕录制'，为OpenClaw开启权限，然后重试。"[citation:9]

### 4.2 找不到指定窗口
- **症状**：`capture_type="window"`但指定的`window_name`找不到
- **处理**：返回可用的窗口列表供用户选择，例如："找不到'Chrome'窗口，当前可用的窗口有：Safari、Finder、终端..."

### 4.3 多显示器情况
- **症状**：用户有多个显示器
- **处理**：默认捕获主显示器。如果用户想捕获特定显示器，可以在`area`参数中指定该显示器的坐标范围，或者扩展技能支持`display_id`参数[citation:2][citation:8]

### 4.4 图像太大
- **症状**：4K/5K屏幕截图可能非常大（文件大小几十MB）
- **处理**：如果AI上下文窗口有限，可以自动压缩图像。支持设置`max_width`和`max_height`参数进行缩放[citation:10]

### 4.5 隐私内容
- **症状**：用户可能无意中捕获到敏感信息
- **处理**：在`SKILL.md`中提醒用户，并在代码中添加可选的模糊处理功能（可配置）

## 5. Examples

### Example 1: 简单全屏截图
- 用户："帮我截个屏"
- AI：调用技能 `{"capture_type": "screen"}`
- 返回：base64编码的PNG图像
- AI："这是你当前的屏幕画面：[显示图像]"

### Example 2: 捕获特定窗口
- 用户："帮我截一下Safari浏览器"
- AI：调用技能 `{"capture_type": "window", "window_name": "Safari"}`
- 返回：base64编码的窗口截图
- AI："这是Safari浏览器的当前内容：[显示图像]"

### Example 3: 保存到文件
- 用户："截图保存到桌面，命名为screenshot.png"
- AI：调用技能 `{"save_path": "/Users/username/Desktop/screenshot.png"}`
- 返回："✅ 截图已保存到：/Users/username/Desktop/screenshot.png"
- AI："截图已保存到你的桌面"

## 6. Notes
- 这个技能基于Apple的ScreenCaptureKit框架，需要macOS 12.3及以上版本[citation:2][citation:9]
- 首次使用时需要授予屏幕录制权限
- 窗口捕获会捕获窗口的实际内容，即使被其他窗口遮挡也能正确捕获[citation:4]