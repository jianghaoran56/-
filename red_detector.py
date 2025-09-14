import cv2
import numpy as np
import pyautogui
import time
from PIL import Image, ImageDraw, ImageFont
import os
import tkinter as tk
from tkinter import messagebox
import threading

class ScreenOverlayDetector:
    def __init__(self):
        # 定义各种颜色的HSV范围 - 扩大范围以提高检测敏感度
        self.color_ranges = {
            '红色': {
                'ranges': [([0, 30, 30], [15, 255, 255]), ([165, 30, 30], [180, 255, 255])],
                'mark_color': '#00FF00',  # 绿色标记
                'name': 'Red'
            },
            '蓝色': {
                'ranges': [([95, 30, 30], [135, 255, 255])],
                'mark_color': '#FF0000',  # 红色标记
                'name': 'Blue'
            },
            '绿色': {
                'ranges': [([35, 30, 30], [85, 255, 255])],
                'mark_color': '#0000FF',  # 蓝色标记
                'name': 'Green'
            },
            '黄色': {
                'ranges': [([15, 30, 30], [35, 255, 255])],
                'mark_color': '#00FFFF',  # 青色标记
                'name': 'Yellow'
            },
            '紫色': {
                'ranges': [([125, 30, 30], [165, 255, 255])],
                'mark_color': '#FFFF00',  # 黄色标记
                'name': 'Purple'
            },
            '橙色': {
                'ranges': [([5, 30, 30], [25, 255, 255])],
                'mark_color': '#FFA500',  # 橙色标记
                'name': 'Orange'
            },
            '粉色': {
                'ranges': [([140, 20, 50], [170, 255, 255])],
                'mark_color': '#FF1493',  # 深粉色标记
                'name': 'Pink'
            },
            '青色': {
                'ranges': [([85, 30, 30], [95, 255, 255])],
                'mark_color': '#FF4500',  # 橙红色标记
                'name': 'Cyan'
            },
            '棕色': {
                'ranges': [([8, 50, 20], [20, 255, 200])],
                'mark_color': '#00CED1',  # 暗青色标记
                'name': 'Brown'
            },
            '灰色': {
                'ranges': [([0, 0, 50], [180, 30, 200])],
                'mark_color': '#FF69B4',  # 热粉色标记
                'name': 'Gray'
            },
            '白色': {
                'ranges': [([0, 0, 200], [180, 30, 255])],
                'mark_color': '#8B0000',  # 暗红色标记
                'name': 'White'
            },
            '黑色': {
                'ranges': [([0, 0, 0], [180, 255, 50])],
                'mark_color': '#FFFF00',  # 黄色标记
                'name': 'Black'
            },
            '深蓝色': {
                'ranges': [([100, 50, 20], [130, 255, 100])],
                'mark_color': '#FFD700',  # 金色标记
                'name': 'Dark Blue'
            },
            '浅绿色': {
                'ranges': [([40, 20, 100], [80, 100, 255])],
                'mark_color': '#DC143C',  # 深红色标记
                'name': 'Light Green'
            },
            '深绿色': {
                'ranges': [([40, 50, 20], [80, 255, 100])],
                'mark_color': '#FF6347',  # 番茄色标记
                'name': 'Dark Green'
            }
        }
        
        # 当前选择的检测颜色
        self.selected_colors = ['红色']  # 默认检测红色
        self.detection_mode = 'single'  # 'single' 或 'multiple'
        
        # 屏幕覆盖层相关
        self.root = None
        self.canvas = None
        self.overlay_active = False
        self.screen_width = pyautogui.size()[0]
        self.screen_height = pyautogui.size()[1]
        
        # 控制变量
        self.running = False
        self.detection_thread = None
        self.mix_distance_threshold = 100  # 混合模式距离阈值
        
        # 性能优化变量
        self.last_detection_time = 0
        self.detection_interval = 0.05  # 极短检测间隔，避免闪烁
        self.last_results = {}  # 上次检测结果，用于比较变化
        self.update_threshold = 0.1  # 结果变化阈值
        
        self.setup_overlay()
    
    def setup_overlay(self):
        """设置屏幕覆盖层"""
        self.root = tk.Tk()
        self.root.title("颜色检测覆盖层")
        
        # 设置窗口为全屏透明覆盖层
        self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        self.root.overrideredirect(True)  # 移除窗口边框
        self.root.wm_attributes("-topmost", True)  # 置顶显示
        self.root.wm_attributes("-transparentcolor", "black")  # 设置透明色
        self.root.configure(bg='black')
        
        # 创建画布
        self.canvas = tk.Canvas(self.root, bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 绑定键盘事件
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.focus_set()
        
        # 隐藏覆盖层（初始状态）
        self.root.withdraw()
    
    def show_overlay(self):
        """显示覆盖层"""
        if self.root:
            self.root.deiconify()
            self.overlay_active = True
    
    def hide_overlay(self):
        """隐藏覆盖层"""
        if self.root:
            self.root.withdraw()
            self.overlay_active = False
    
    def clear_overlay(self):
        """清除覆盖层上的所有标注"""
        if self.canvas:
            self.canvas.delete("all")
    
    def on_key_press(self, event):
        """处理键盘事件"""
        key = event.char.lower()
        if key == 'h':
            self.toggle_overlay()
        elif key == 'c':
            self.hide_overlay()
            self.select_colors()
            if self.running:
                self.show_overlay()
        elif key == 's':
            self.save_screenshot()
    
    def toggle_overlay(self):
        """切换覆盖层显示/隐藏"""
        if self.overlay_active:
            self.hide_overlay()
        else:
            self.show_overlay()
    

        
    def capture_screen(self):
        """捕获屏幕截图"""
        screenshot = pyautogui.screenshot()
        # 转换为OpenCV格式
        screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        return screenshot_cv
    
    def detect_color_areas(self, image, color_names=None):
        """检测图像中指定颜色的区域并返回轮廓信息"""
        if color_names is None:
            color_names = self.selected_colors
            
        # 转换为HSV颜色空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        color_results = {}
        
        for color_name in color_names:
            if color_name not in self.color_ranges:
                continue
                
            color_info = self.color_ranges[color_name]
            combined_mask = None
            
            # 为每个颜色创建掩码
            for lower, upper in color_info['ranges']:
                lower_np = np.array(lower)
                upper_np = np.array(upper)
                mask = cv2.inRange(hsv, lower_np, upper_np)
                
                if combined_mask is None:
                    combined_mask = mask
                else:
                    combined_mask = cv2.bitwise_or(combined_mask, mask)
            
            # 优化形态学操作 - 使用更小的核以保留细小区域
            kernel_small = np.ones((3, 3), np.uint8)
            kernel_medium = np.ones((5, 5), np.uint8)
            
            # 先用小核去除噪声，保留细小特征
            combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel_small)
            # 再用中等核填充空洞
            combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel_medium)
            # 最后用小核平滑边缘
            combined_mask = cv2.dilate(combined_mask, kernel_small, iterations=1)
            
            # 查找轮廓
            contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 过滤小区域并获取边界框 - 降低阈值以检测更小的颜色区域
            valid_contours = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 100:  # 过滤小于100像素的区域
                    x, y, w, h = cv2.boundingRect(contour)
                    valid_contours.append({
                        'contour': contour,
                        'area': area,
                        'bbox': (x, y, w, h),
                        'center': (x + w//2, y + h//2)
                    })
            
            color_results[color_name] = valid_contours
            
        return color_results
    
    def mark_color_areas_on_overlay(self, color_results):
        """在屏幕覆盖层上绘制颜色区域标记"""
        if not self.canvas:
            return
            
        # 清除之前的标记
        self.clear_overlay()
        
        total_areas = 0
        color_stats = {}
        
        for color_name, contour_list in color_results.items():
            if color_name not in self.color_ranges:
                continue
                
            color_info = self.color_ranges[color_name]
            mark_color = color_info['mark_color']
            
            color_count = len(contour_list)
            
            # 在覆盖层上绘制每个检测到的区域
            for i, contour_info in enumerate(contour_list):
                x, y, w, h = contour_info['bbox']
                area = contour_info['area']
                center_x, center_y = contour_info['center']
                
                # 绘制矩形框
                self.canvas.create_rectangle(x, y, x + w, y + h, 
                                           outline=mark_color, width=3, fill='')
                
                # 绘制中心点
                self.canvas.create_oval(center_x-5, center_y-5, center_x+5, center_y+5,
                                      fill=mark_color, outline=mark_color)
                
                # 添加文本标签
                text = f'{color_name}#{i+1}: {int(area)}px'
                self.canvas.create_text(x, y-10, text=text, fill=mark_color, 
                                      font=('Arial', 12, 'bold'), anchor='nw')
            
            color_stats[color_name] = color_count
            total_areas += color_count
        
        # 在左上角显示统计信息
        y_offset = 10
        self.canvas.create_text(10, y_offset, text=f'总计: {total_areas}个区域', 
                              fill='white', font=('Arial', 14, 'bold'), anchor='nw')
        y_offset += 25
        
        for color_name, count in color_stats.items():
            if count > 0:
                self.canvas.create_text(10, y_offset, text=f'{color_name}: {count}个', 
                                      fill='white', font=('Arial', 12), anchor='nw')
                y_offset += 20
        
        return total_areas, color_stats
    
    def show_color_menu(self):
        """显示颜色选择菜单"""
        print("\n=== 多颜色检测器 ===")
        print("可检测的颜色:")
        for i, color in enumerate(self.color_ranges.keys(), 1):
            print(f"{i}. {color}")
        print("检测模式:")
        print("s - 单颜色检测模式")
        print("m - 多颜色检测模式")
        print("x - 混合模式（邻近多颜色检测）")
        print("a - 检测所有颜色")
        print("q - 退出程序")
        
    def select_colors(self):
        """选择要检测的颜色"""
        while True:
            choice = input("\n请选择检测模式 (s/m/x/a/q): ").lower().strip()
            
            if choice == 'q':
                return False
            elif choice == 's':
                self.detection_mode = 'single'
                return self.select_single_color()
            elif choice == 'm':
                self.detection_mode = 'multiple'
                return self.select_multiple_colors()
            elif choice == 'x':
                self.detection_mode = 'mixed'
                return self.select_mixed_colors()
            elif choice == 'a':
                self.detection_mode = 'all'
                self.selected_colors = list(self.color_ranges.keys())
                print(f"已选择检测所有颜色: {', '.join(self.selected_colors)}")
                return True
            else:
                print("无效选择，请重新输入！")
    
    def select_single_color(self):
        """选择单个颜色"""
        colors = list(self.color_ranges.keys())
        while True:
            try:
                choice = int(input(f"请选择要检测的颜色 (1-{len(colors)}): "))
                if 1 <= choice <= len(colors):
                    self.selected_colors = [colors[choice - 1]]
                    print(f"已选择检测: {self.selected_colors[0]}")
                    return True
                else:
                    print(f"请输入 1-{len(colors)} 之间的数字！")
            except ValueError:
                print("请输入有效的数字！")
    
    def select_multiple_colors(self):
        """选择多个颜色"""
        colors = list(self.color_ranges.keys())
        selected = []
        
        print("请输入要检测的颜色编号，用逗号分隔 (例如: 1,3,5)")
        while True:
            try:
                choices = input(f"选择颜色 (1-{len(colors)}): ").strip()
                if not choices:
                    print("请至少选择一个颜色！")
                    continue
                    
                indices = [int(x.strip()) for x in choices.split(',')]
                
                for idx in indices:
                    if not (1 <= idx <= len(colors)):
                        print(f"数字 {idx} 超出范围！")
                        break
                else:
                    selected = [colors[idx - 1] for idx in indices]
                    self.selected_colors = selected
                    print(f"已选择检测: {', '.join(selected)}")
                    return True
                    
            except ValueError:
                print("请输入有效的数字，用逗号分隔！")
    
    def select_mixed_colors(self):
        """选择混合模式颜色"""
        colors = list(self.color_ranges.keys())
        
        print("\n混合模式 - 请选择要检测的颜色 (至少选择2种，用逗号分隔):")
        for i, color in enumerate(colors, 1):
            print(f"{i}. {color}")
        
        try:
            choices = input("请输入选择: ").split(',')
            selected = []
            for choice in choices:
                idx = int(choice.strip()) - 1
                if 0 <= idx < len(colors):
                    selected.append(colors[idx])
            
            if len(selected) >= 2:
                self.selected_colors = selected
                # 设置混合检测的距离阈值
                try:
                    distance = int(input("请输入颜色邻近距离阈值（像素，建议50-200）: "))
                    self.mix_distance_threshold = max(50, min(500, distance))
                except ValueError:
                    self.mix_distance_threshold = 100
                print(f"已选择混合模式: {', '.join(selected)}，距离阈值: {self.mix_distance_threshold}像素")
                return True
            else:
                print("混合模式至少需要选择2种颜色，默认选择红色和蓝色")
                self.selected_colors = ['红色', '蓝色']
                self.mix_distance_threshold = 100
                return True
        except ValueError:
            print("输入无效，默认选择红色和蓝色")
            self.selected_colors = ['红色', '蓝色']
            self.mix_distance_threshold = 100
            return True
    
    def start_detection(self):
        """启动颜色检测"""
        print("屏幕颜色检测程序启动！")
        
        # 首先选择颜色
        self.select_colors()
        
        print("\n开始检测...")
        print("按键说明:")
        print("'h' - 显示/隐藏标注")
        print("'c' - 重新选择颜色")
        print("'s' - 保存当前屏幕截图")
        print("在此命令行中输入 'q' 并按回车 - 退出程序")
        
        # 显示覆盖层
        self.show_overlay()
        
        # 启动检测线程
        self.running = True
        self.detection_thread = threading.Thread(target=self.detection_loop, daemon=True)
        self.detection_thread.start()
        
        # 启动命令行输入监听线程
        input_thread = threading.Thread(target=self.input_listener, daemon=True)
        input_thread.start()
        
        # 启动GUI主循环
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.stop_detection()
    
    def detection_loop(self):
        """检测循环（在后台线程中运行）"""
        while self.running:
            try:
                current_time = time.time()
                
                # 极短检测间隔，避免闪烁
                if current_time - self.last_detection_time < self.detection_interval:
                    time.sleep(0.001)
                    continue
                
                # 捕获屏幕
                screenshot = self.capture_screen()
                if screenshot is None:
                    time.sleep(0.001)
                    continue
                
                # 检测颜色区域
                color_results = self.detect_color_areas(screenshot, self.selected_colors)
                
                # 根据检测模式处理结果
                if self.detection_mode == 'mixed':
                    mixed_results = self.find_mixed_color_areas(color_results)
                    if mixed_results:
                        color_results = mixed_results
                    else:
                        color_results = {}  # 没有混合区域时不显示任何标记
                
                # 检查结果是否有显著变化
                if self.should_update_overlay(color_results):
                    # 在覆盖层上标记检测到的区域
                    if self.overlay_active:
                        self.mark_color_areas_on_overlay(color_results)
                    
                    # 更新上次检测结果
                    self.last_results = self.simplify_results(color_results)
                
                self.last_detection_time = current_time
                
            except Exception as e:
                print(f"检测过程中发生错误: {e}")
                time.sleep(0.001)
    
    def should_update_overlay(self, current_results):
        """判断是否需要更新覆盖层"""
        if not self.last_results:
            return True
        
        # 简化当前结果用于比较
        current_simplified = self.simplify_results(current_results)
        
        # 比较区域数量变化
        for color_name in self.selected_colors:
            last_count = len(self.last_results.get(color_name, []))
            current_count = len(current_simplified.get(color_name, []))
            
            # 如果区域数量变化超过阈值，需要更新
            if abs(last_count - current_count) > 0:
                return True
            
            # 比较区域位置变化
            last_areas = self.last_results.get(color_name, [])
            current_areas = current_simplified.get(color_name, [])
            
            if len(last_areas) == len(current_areas):
                for i, (last_area, current_area) in enumerate(zip(last_areas, current_areas)):
                    # 比较中心点位置变化
                    last_center = last_area.get('center', (0, 0))
                    current_center = current_area.get('center', (0, 0))
                    
                    distance = ((last_center[0] - current_center[0])**2 + 
                              (last_center[1] - current_center[1])**2)**0.5
                    
                    # 如果移动距离超过阈值，需要更新
                    if distance > 20:  # 20像素的移动阈值
                        return True
        
        return False
    
    def find_mixed_color_areas(self, color_results):
        """查找混合颜色区域 - 只有在指定距离内同时出现多种颜色才标记"""
        if len(color_results) < 2:
            return {}
        
        mixed_areas = {}
        color_names = list(color_results.keys())
        
        # 遍历所有颜色组合
        for i, color1 in enumerate(color_names):
            for j, color2 in enumerate(color_names[i+1:], i+1):
                areas1 = color_results[color1]
                areas2 = color_results[color2]
                
                # 检查两种颜色的区域是否邻近
                for area1 in areas1:
                    for area2 in areas2:
                        distance = self.calculate_distance(area1, area2)
                        if distance <= self.mix_distance_threshold:
                            # 找到邻近的颜色区域，添加到混合结果中
                            if color1 not in mixed_areas:
                                mixed_areas[color1] = []
                            if color2 not in mixed_areas:
                                mixed_areas[color2] = []
                            
                            # 避免重复添加 - 使用ID或坐标比较而不是直接比较字典
                            area1_id = (area1['bbox'][0], area1['bbox'][1], area1['bbox'][2], area1['bbox'][3])
                            area2_id = (area2['bbox'][0], area2['bbox'][1], area2['bbox'][2], area2['bbox'][3])
                            
                            # 检查是否已存在相同的区域
                            area1_exists = any(a['bbox'] == area1['bbox'] for a in mixed_areas[color1])
                            area2_exists = any(a['bbox'] == area2['bbox'] for a in mixed_areas[color2])
                            
                            if not area1_exists:
                                mixed_areas[color1].append(area1)
                            if not area2_exists:
                                mixed_areas[color2].append(area2)
        
        return mixed_areas
    
    def calculate_distance(self, area1, area2):
        """计算两个区域中心点之间的距离"""
        center1_x, center1_y = area1['center']
        center2_x, center2_y = area2['center']
        
        distance = ((center1_x - center2_x) ** 2 + (center1_y - center2_y) ** 2) ** 0.5
        return distance
    
    def simplify_results(self, color_results):
        """简化检测结果用于比较"""
        simplified = {}
        for color_name, contour_list in color_results.items():
            simplified[color_name] = [{
                'center': contour_info['center'],
                'area': contour_info['area']
            } for contour_info in contour_list]
        return simplified
    
    def input_listener(self):
        """监听命令行输入"""
        while self.running:
            try:
                user_input = input().strip().lower()
                if user_input == 'q':
                    self.stop_detection()
                    break
            except (EOFError, KeyboardInterrupt):
                self.stop_detection()
                break
    
    def stop_detection(self):
        """停止检测"""
        print("\n正在停止检测...")
        self.running = False
        
        if self.detection_thread and self.detection_thread.is_alive():
            self.detection_thread.join(timeout=2)
        
        if self.root:
            self.root.quit()
            self.root.destroy()
        
        print("程序已退出")
    
    def save_screenshot(self):
        """保存当前屏幕截图"""
        try:
            screenshot = self.capture_screen()
            if screenshot is not None:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                colors_str = "_".join(self.selected_colors)
                filename = f"screen_detection_{colors_str}_{timestamp}.png"
                cv2.imwrite(filename, screenshot)
                print(f"截图已保存: {filename}")
                
                # 显示保存成功的提示
                if self.canvas:
                    self.canvas.create_text(self.screen_width//2, 50, 
                                          text=f"截图已保存: {filename}", 
                                          fill='yellow', font=('Arial', 16, 'bold'))
                    # 3秒后清除提示
                    self.root.after(3000, lambda: self.canvas.delete('all'))
        except Exception as e:
            print(f"保存截图时发生错误: {e}")

def main():
    """主函数"""
    try:
        detector = ScreenOverlayDetector()
        detector.start_detection()
    except Exception as e:
        print(f"程序启动失败: {e}")
        input("按回车键退出...")

if __name__ == "__main__":
    main()