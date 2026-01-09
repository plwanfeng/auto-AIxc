import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
import json
from datetime import datetime
import threading
import time
import os


class BettingGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AIxC系统自动下注")
        self.root.geometry("1000x850")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e1e")
        
        # 配置现代化样式
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置颜色方案
        style.configure('TFrame', background='#1e1e1e')
        style.configure('TLabel', background='#1e1e1e', foreground='#ffffff')
        style.configure('TLabelframe', background='#1e1e1e', foreground='#ffffff')
        style.configure('TLabelframe.Label', background='#1e1e1e', foreground='#61dafb', font=('Arial', 10, 'bold'))
        style.configure('TButton', background='#007acc', foreground='#ffffff', borderwidth=0, font=('Arial', 10))
        style.map('TButton', background=[('active', '#005a9e')])
        style.configure('TEntry', fieldbackground='#2d2d2d', foreground='#ffffff', borderwidth=1)
        
        # API配置
        self.api_url = "https://hub.aixcrypto.ai/api/game/bet"
        self.user_api_url = "https://hub.aixcrypto.ai/api/user/"
        self.bet_history_api_url = "https://hub.aixcrypto.ai/api/game/bet-history"
        
        # 存储当前下注ID用于监控
        self.current_bet_id = None
        self.session_id = None
        self.wallet_address = None
        
        # 自动下注相关
        self.auto_betting = False
        self.auto_betting_thread = None
        self.last_bet_result = None  # 'WIN' or 'LOSS'
        self.last_prediction = None  # 'UP' or 'DOWN'
        
        # 配置文件路径
        self.config_file = "betting_config.json"
        
        self.setup_ui()
        self.load_config()
        
    def setup_ui(self):
        # 主容器
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 标题栏
        title_frame = tk.Frame(main_frame, bg="#007acc", height=50)
        title_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        title_label = tk.Label(title_frame, text="▶ AIxC系统自动下注", 
                              font=("Arial", 14, "bold"), fg="#ffffff", bg="#007acc")
        title_label.pack(pady=12)
        
        # Session ID输入区域
        session_frame = ttk.LabelFrame(main_frame, text="配置信息", padding="10")
        session_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(session_frame, text="Session ID:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.session_entry = ttk.Entry(session_frame, width=50)
        self.session_entry.grid(row=0, column=1, padx=5, pady=5)
        
        save_btn = tk.Button(session_frame, text="保存配置", command=self.save_config,
                            bg="#27ae60", fg="white", font=("Arial", 9, "bold"), cursor="hand2")
        save_btn.grid(row=0, column=2, padx=5)
        
        ttk.Label(session_frame, text="钱包地址:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.wallet_entry = ttk.Entry(session_frame, width=50)
        self.wallet_entry.grid(row=1, column=1, padx=5, pady=5)
        
        # 控制按钮区域
        control_frame = ttk.LabelFrame(main_frame, text="操作控制", padding="10")
        control_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 自动下注控制
        ttk.Label(control_frame, text="自动下注:").grid(row=0, column=0, sticky=tk.W, padx=5)
        
        self.auto_bet_button = tk.Button(control_frame, text="开始自动下注", 
                                        command=self.toggle_auto_betting,
                                        bg="#27ae60", fg="white", 
                                        font=("Arial", 10, "bold"),
                                        cursor="hand2",
                                        width=15)
        self.auto_bet_button.grid(row=0, column=1, padx=10)
        
        self.auto_status_label = tk.Label(control_frame, text="● 已停止", 
                                          fg="#95a5a6", bg="#1e1e1e",
                                          font=("Arial", 11, "bold"))
        self.auto_status_label.grid(row=0, column=2, padx=10)
        
        # 结果显示区域
        result_frame = ttk.LabelFrame(main_frame, text="下注结果", padding="15", height=180)
        result_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=5, padx=5)
        result_frame.grid_propagate(False)
        
        # 使用Grid布局实现对齐
        result_grid = tk.Frame(result_frame, bg="#252526")
        result_grid.pack(fill=tk.BOTH, expand=True)
        
        # 第一行
        tk.Label(result_grid, text="状态:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.success_label = tk.Label(result_grid, text="等待下注", font=("Arial", 9, "bold"), fg="#7f8c8d", bg="#252526", anchor='w')
        self.success_label.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="结果:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.bet_result_label = tk.Label(result_grid, text="-", font=("Arial", 9, "bold"), fg="#7f8c8d", bg="#252526", anchor='w')
        self.bet_result_label.grid(row=0, column=3, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="预测:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=0, column=4, sticky=tk.W, padx=5, pady=2)
        self.prediction_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.prediction_label.grid(row=0, column=5, sticky=tk.W, padx=5, pady=2)
        
        # 第二行
        tk.Label(result_grid, text="今日已下注:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.daily_count_label = tk.Label(result_grid, text="-", font=("Arial", 9, "bold"), fg="#e74c3c", bg="#252526", anchor='w')
        self.daily_count_label.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="每日限额:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        self.daily_limit_label = tk.Label(result_grid, text="-", font=("Arial", 9, "bold"), fg="#27ae60", bg="#252526", anchor='w')
        self.daily_limit_label.grid(row=1, column=3, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="剩余次数:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=1, column=4, sticky=tk.W, padx=5, pady=2)
        self.remaining_label = tk.Label(result_grid, text="-", font=("Arial", 9, "bold"), fg="#f39c12", bg="#252526", anchor='w')
        self.remaining_label.grid(row=1, column=5, sticky=tk.W, padx=5, pady=2)
        
        # 第三行
        tk.Label(result_grid, text="下注ID:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.bet_id_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.bet_id_label.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="回合ID:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
        self.round_id_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.round_id_label.grid(row=2, column=3, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="连击:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=2, column=4, sticky=tk.W, padx=5, pady=2)
        self.combo_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.combo_label.grid(row=2, column=5, sticky=tk.W, padx=5, pady=2)
        
        # 第四行
        tk.Label(result_grid, text="倍数:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.multiplier_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.multiplier_label.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(result_grid, text="潜在奖励:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=3, column=2, sticky=tk.W, padx=5, pady=2)
        self.reward_label = tk.Label(result_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.reward_label.grid(row=3, column=3, columnspan=3, sticky=tk.W, padx=5, pady=2)
        
        # 账户信息显示区域
        account_frame = ttk.LabelFrame(main_frame, text="账户信息", padding="15", height=180)
        account_frame.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5, padx=5)
        account_frame.grid_propagate(False)
        
        # 使用Grid布局实现对齐
        account_grid = tk.Frame(account_frame, bg="#252526")
        account_grid.pack(fill=tk.BOTH, expand=True)
        
        # 第一行
        tk.Label(account_grid, text="状态:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.account_status_label = tk.Label(account_grid, text="未加载", font=("Arial", 9, "bold"), fg="#7f8c8d", bg="#252526", anchor='w')
        self.account_status_label.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(account_grid, text="用户名:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.username_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.username_label.grid(row=0, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 第二行
        tk.Label(account_grid, text="积分:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.credits_label = tk.Label(account_grid, text="-", font=("Arial", 9, "bold"), fg="#f39c12", bg="#252526", anchor='w')
        self.credits_label.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(account_grid, text="地址:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        self.address_label = tk.Label(account_grid, text="-", font=("Arial", 8), fg="#ffffff", bg="#252526", anchor='w')
        self.address_label.grid(row=1, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 第三行
        tk.Label(account_grid, text="总下注:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.total_bets_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.total_bets_label.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(account_grid, text="总胜利:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=2, column=2, sticky=tk.W, padx=5, pady=2)
        self.total_wins_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#27ae60", bg="#252526", anchor='w')
        self.total_wins_label.grid(row=2, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 第四行
        tk.Label(account_grid, text="总失败:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.total_losses_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#e74c3c", bg="#252526", anchor='w')
        self.total_losses_label.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(account_grid, text="胜率:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=3, column=2, sticky=tk.W, padx=5, pady=2)
        self.win_rate_label = tk.Label(account_grid, text="-", font=("Arial", 9, "bold"), fg="#3498db", bg="#252526", anchor='w')
        self.win_rate_label.grid(row=3, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 第五行
        tk.Label(account_grid, text="当前连击:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        self.current_combo_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.current_combo_label.grid(row=4, column=1, sticky=tk.W, padx=5, pady=2)
        
        tk.Label(account_grid, text="最大连击:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=4, column=2, sticky=tk.W, padx=5, pady=2)
        self.max_combo_label = tk.Label(account_grid, text="-", font=("Arial", 9), fg="#ffffff", bg="#252526", anchor='w')
        self.max_combo_label.grid(row=4, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 第六行
        tk.Label(account_grid, text="最后下注:", font=("Arial", 9), fg="#858585", bg="#252526", width=12, anchor='w').grid(row=5, column=0, sticky=tk.W, padx=5, pady=2)
        self.last_bet_label = tk.Label(account_grid, text="-", font=("Arial", 8), fg="#ffffff", bg="#252526", anchor='w')
        self.last_bet_label.grid(row=5, column=1, columnspan=3, sticky=tk.W, padx=5, pady=2)
        
        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="操作日志", padding="10")
        log_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5, padx=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, width=110, 
                                                  font=("Consolas", 9),
                                                  bg="#1e1e1e", fg="#d4d4d4",
                                                  insertbackground="#ffffff")
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置网格权重
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=0)  # 不让第4行扩展
        main_frame.rowconfigure(5, weight=1)
        
    def log_message(self, message):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
    def get_account_info(self, show_loading=False):
        """获取账户信息"""
        wallet_address = self.wallet_entry.get().strip()
        session_id = self.session_entry.get().strip()
        
        if not wallet_address:
            return
        
        if not session_id:
            return
        
        self.session_id = session_id
        
        # 在新线程中执行请求
        thread = threading.Thread(target=self._fetch_account_info, args=(wallet_address,))
        thread.daemon = True
        thread.start()
    
    def _fetch_account_info(self, wallet_address):
        """在后台线程中获取账户信息"""
        try:
            self.log_message(f"开始获取账户信息 - 钱包地址: {wallet_address}")
            
            # 构建请求头
            headers = {
                "authority": "hub.aixcrypto.ai",
                "method": "GET",
                "scheme": "https",
                "accept": "*/*",
                "accept-encoding": "gzip, deflate, br, zstd",
                "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                "cookie": self.session_id,
                "priority": "u=1, i",
                "referer": "https://hub.aixcrypto.ai/",
                "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "same-origin",
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
            }
            
            # 发送GET请求
            url = f"{self.user_api_url}{wallet_address}"
            response = requests.get(url, headers=headers, timeout=10)
            
            self.log_message(f"响应状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                self.log_message(f"账户数据: {json.dumps(data, indent=2, ensure_ascii=False)}")
                
                # 更新UI
                self.root.after(0, self.update_account_ui, data)
            else:
                error_msg = f"请求失败: HTTP {response.status_code}"
                self.log_message(error_msg)
                try:
                    error_data = response.json()
                    self.log_message(f"错误详情: {json.dumps(error_data, indent=2, ensure_ascii=False)}")
                except:
                    self.log_message(f"响应内容: {response.text}")
                
                self.root.after(0, messagebox.showerror, "请求失败", error_msg)
                
        except requests.exceptions.Timeout:
            error_msg = "请求超时，请检查网络连接"
            self.log_message(error_msg)
            self.root.after(0, messagebox.showerror, "超时", error_msg)
            
        except requests.exceptions.RequestException as e:
            error_msg = f"网络错误: {str(e)}"
            self.log_message(error_msg)
            self.root.after(0, messagebox.showerror, "网络错误", error_msg)
            
        except Exception as e:
            error_msg = f"未知错误: {str(e)}"
            self.log_message(error_msg)
            self.root.after(0, messagebox.showerror, "错误", error_msg)
            
        finally:
            pass
    
    def update_account_ui(self, data):
        """更新账户信息UI"""
        try:
            # 更新状态
            self.account_status_label.config(text="✓ 已加载", fg="#27ae60")
            self.log_message("✓ 账户信息加载成功！")
            
            # 基本信息
            username = data.get('username', '-')
            address = data.get('address', '-')
            self.username_label.config(text=f"{username}")
            self.address_label.config(text=f"{address[:10]}...{address[-8:] if len(address) > 18 else address}")
            
            # 积分
            credits = data.get('credits', '0')
            self.credits_label.config(text=f"{credits}")
            
            # 统计信息
            total_bets = data.get('totalBets', 0)
            total_wins = data.get('totalWins', 0)
            total_losses = data.get('totalLosses', 0)
            win_rate = data.get('winRate', 0)
            
            self.total_bets_label.config(text=f"{total_bets}")
            self.total_wins_label.config(text=f"{total_wins}")
            self.total_losses_label.config(text=f"{total_losses}")
            self.win_rate_label.config(text=f"{win_rate}%")
            
            # 连击信息
            current_combo = data.get('currentCombo', 0)
            max_combo = data.get('maxCombo', 0)
            self.current_combo_label.config(text=f"{current_combo}")
            self.max_combo_label.config(text=f"{max_combo}")
            
            # 最后下注时间
            last_bet_time = data.get('lastBetTime', '-')
            if last_bet_time != '-':
                try:
                    from datetime import datetime as dt
                    bet_time = dt.fromisoformat(last_bet_time.replace('Z', '+00:00'))
                    last_bet_time = bet_time.strftime("%Y-%m-%d %H:%M:%S")
                except:
                    pass
            self.last_bet_label.config(text=f"{last_bet_time}")
            
            self.log_message(f"用户: {username} | 积分: {credits} | 胜率: {win_rate}%")
            
        except Exception as e:
            error_msg = f"解析账户数据时出错: {str(e)}"
            self.log_message(error_msg)
            messagebox.showerror("错误", error_msg)
    
    
            
    def update_ui(self, data):
        """更新UI显示响应数据"""
        try:
            success = data.get("success", False)
            
            # 更新状态
            if success:
                self.success_label.config(text="✓ 下注成功", fg="#27ae60")
                self.log_message("✓ 下注成功！")
            else:
                self.success_label.config(text="✗ 下注失败", fg="#e74c3c")
                self.log_message("✗ 下注失败")
                return
            
            # 获取下注信息
            bet_info = data.get("bet", {})
            
            # 更新下注详情
            bet_id = bet_info.get('betId', '-')
            self.current_bet_id = bet_id
            self.bet_id_label.config(text=f"{bet_id}")
            self.round_id_label.config(text=f"{bet_info.get('roundId', '-')}")
            
            # 重置结果显示
            self.bet_result_label.config(text="-", fg="#95a5a6")
            
            prediction = bet_info.get('prediction', '-')
            pred_color = "#27ae60" if prediction == "UP" else "#e74c3c"
            pred_text = "涨 (UP)" if prediction == "UP" else "跌 (DOWN)"
            self.prediction_label.config(text=f"{pred_text}", fg=pred_color)
            
            self.combo_label.config(text=f"{bet_info.get('comboLevel', 0)}")
            self.multiplier_label.config(text=f"{bet_info.get('comboMultiplier', 1)}x")
            
            # 潜在奖励
            potential_reward = bet_info.get('potentialReward', {})
            reward_text = f"积分: {potential_reward.get('credits', 0)}, 能量: {potential_reward.get('battery', 0)}"
            self.reward_label.config(text=f"{reward_text}")
            
            # 每日统计
            daily_count = data.get('dailyBetCount', 0)
            daily_limit = data.get('dailyBetLimit', 0)
            remaining = daily_limit - daily_count
            
            self.daily_count_label.config(text=f"{daily_count}/{daily_limit} 次")
            self.daily_limit_label.config(text=f"{daily_limit} 次")
            self.remaining_label.config(text=f"{remaining} 次")
            
            # 如果接近限额，显示警告
            if remaining <= 10:
                self.remaining_label.config(fg="#e74c3c")
                if remaining == 0:
                    messagebox.showwarning("警告", "今日下注次数已用完！")
            else:
                self.remaining_label.config(fg="#f39c12")
            
            self.log_message(f"下注ID: {bet_info.get('betId')} | 预测: {pred_text} | 剩余次数: {remaining}/{daily_limit}")
            
            # 自动获取账户信息
            self.get_account_info()
            
        except Exception as e:
            error_msg = f"解析响应数据时出错: {str(e)}"
            self.log_message(error_msg)
            messagebox.showerror("错误", error_msg)
    
    def save_config(self):
        """保存配置到文件"""
        config = {
            "session_id": self.session_entry.get().strip(),
            "wallet_address": self.wallet_entry.get().strip()
        }
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
            self.log_message("✓ 配置已保存")
            messagebox.showinfo("成功", "配置已保存")
        except Exception as e:
            self.log_message(f"保存配置失败: {str(e)}")
            messagebox.showerror("错误", f"保存配置失败: {str(e)}")
    
    def load_config(self):
        """从文件加载配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                self.session_entry.delete(0, tk.END)
                self.session_entry.insert(0, config.get('session_id', ''))
                self.wallet_entry.delete(0, tk.END)
                self.wallet_entry.insert(0, config.get('wallet_address', ''))
                self.log_message("✓ 配置已加载")
            except Exception as e:
                self.log_message(f"加载配置失败: {str(e)}")
    
    def toggle_auto_betting(self):
        """切换自动下注状态"""
        if not self.auto_betting:
            # 开始自动下注
            session_id = self.session_entry.get().strip()
            wallet_address = self.wallet_entry.get().strip()
            
            if not session_id or not wallet_address:
                messagebox.showerror("错误", "请先填写Session ID和钱包地址")
                return
            
            # 重置状态
            self.last_bet_result = None
            self.last_prediction = None
            
            self.auto_betting = True
            self.auto_bet_button.config(text="停止自动下注", bg="#e74c3c")
            self.auto_status_label.config(text="● 运行中", fg="#27ae60")
            
            # 启动自动下注线程
            self.auto_betting_thread = threading.Thread(target=self._auto_betting_loop)
            self.auto_betting_thread.daemon = True
            self.auto_betting_thread.start()
            
            self.log_message("========== 自动下注已启动 ==========")
        else:
            # 停止自动下注
            self.auto_betting = False
            self.auto_bet_button.config(text="开始自动下注", bg="#27ae60")
            self.auto_status_label.config(text="● 已停止", fg="#95a5a6")
            self.log_message("========== 自动下注已停止 ==========")
    
    def _auto_betting_loop(self):
        """自动下注循环"""
        while self.auto_betting:
            try:
                # 确定下注方向
                self.log_message(f"当前状态: last_bet_result={self.last_bet_result}, last_prediction={self.last_prediction}")
                
                if self.last_bet_result is None or self.last_prediction is None:
                    # 第一次下注，默认UP
                    prediction = "UP"
                    self.log_message("→ 首次自动下注，默认选择: UP")
                else:
                    # 根据策略决定下注方向
                    if self.last_bet_result == "WIN":
                        # 上次赢了，反向下注
                        prediction = "DOWN" if self.last_prediction == "UP" else "UP"
                        self.log_message(f"→ 上次{self.last_prediction}赢了，本次反向下注: {prediction}")
                    else:
                        # 上次输了，继续同方向
                        prediction = self.last_prediction
                        self.log_message(f"→ 上次{self.last_prediction}输了，本次继续下注: {prediction}")
                
                # 发送下注请求
                self._send_bet_request(prediction)
                
                # 等待16秒 (10秒下注 + 3秒开奖 + 3秒间隔)
                self.log_message("等待16秒后开始下一轮...")
                time.sleep(16)
                
                # 查询最近一条已完成的下注作为下次策略参考
                self._query_latest_completed_bet()
                
            except Exception as e:
                self.log_message(f"自动下注错误: {str(e)}")
                time.sleep(5)
    
    def _send_bet_request(self, prediction):
        """发送下注请求（用于自动下注）"""
        try:
            session_id = self.session_entry.get().strip()
            wallet_address = self.wallet_entry.get().strip()
            
            self.log_message(f"→ 发送自动下注 - 方向: {prediction}")
            
            # 构建请求头
            headers = {
                "authority": "hub.aixcrypto.ai",
                "method": "POST",
                "path": "/api/game/bet",
                "scheme": "https",
                "accept": "*/*",
                "accept-encoding": "gzip, deflate, br, zstd",
                "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                "content-type": "application/json",
                "origin": "https://hub.aixcrypto.ai",
                "priority": "u=1, i",
                "referer": "https://hub.aixcrypto.ai/",
                "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "same-origin",
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
            }
            
            # 构建请求体
            payload = {"prediction": prediction}
            if session_id:
                payload["sessionId"] = session_id
            
            # 发送请求
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    bet_info = data.get("bet", {})
                    bet_id = bet_info.get('betId', '-')
                    self.log_message(f"✓ 下注成功 - ID: {bet_id}")
                    
                    # 记录本次下注信息
                    self.last_prediction = prediction
                    self.log_message(f"已记录下注: last_prediction={self.last_prediction}")
                    
                    # 更新UI显示下注结果
                    self.root.after(0, self.update_ui, data)
                    
                    # 更新账户信息
                    self.root.after(0, self.get_account_info)
                else:
                    self.log_message(f"✗ 下注失败: {data}")
            else:
                self.log_message(f"✗ 请求失败: HTTP {response.status_code}")
                
        except Exception as e:
            self.log_message(f"下注请求错误: {str(e)}")
    
    def _query_latest_completed_bet(self):
        """查询最近一条已完成的下注记录（跳过PENDING状态）"""
        try:
            session_id = self.session_entry.get().strip()
            wallet_address = self.wallet_entry.get().strip()
            
            headers = {
                "authority": "hub.aixcrypto.ai",
                "method": "GET",
                "scheme": "https",
                "accept": "*/*",
                "accept-encoding": "gzip, deflate, br, zstd",
                "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                "priority": "u=1, i",
                "referer": "https://hub.aixcrypto.ai/",
                "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "same-origin",
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
            }
            
            url = f"{self.bet_history_api_url}?address={wallet_address}&page=1&pageSize=10"
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                bets = data.get('list', [])
                
                # 查找最近一条已完成的下注（跳过PENDING）
                for bet in bets:
                    result = bet.get('result')
                    if result and result != 'PENDING':
                        # 找到了已完成的下注
                        bet_id = bet.get('id')
                        prediction = bet.get('prediction')
                        
                        self.last_bet_result = result
                        self.last_prediction = prediction
                        
                        if result == 'WIN':
                            credits = bet.get('credits_reward', 0)
                            self.log_message(f"✓ 参考上一轮: ID:{bet_id} {prediction} 胜利 (+{credits}积分) | 下次策略: 反向")
                        elif result == 'LOSE':
                            self.log_message(f"✗ 参考上一轮: ID:{bet_id} {prediction} 失败 | 下次策略: 继续同方向")
                        
                        self.log_message(f"已保存参考结果: last_bet_result={self.last_bet_result}, last_prediction={self.last_prediction}")
                        return True
                
                self.log_message("⚠ 未找到已完成的下注记录")
                return False
            else:
                self.log_message(f"查询失败: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.log_message(f"查询错误: {str(e)}")
            return False
    


def main():
    root = tk.Tk()
    app = BettingGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
