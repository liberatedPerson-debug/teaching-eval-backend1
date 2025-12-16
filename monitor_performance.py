#!/usr/bin/env python3
"""
性能监控脚本
"""
import time
import psutil
import requests
import json
from datetime import datetime

def get_system_stats():
    """获取系统性能统计"""
    return {
        'cpu_percent': psutil.cpu_percent(interval=1),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_usage': psutil.disk_usage('/').percent,
        'timestamp': datetime.now().isoformat()
    }

def check_api_health(base_url='http://localhost:5000'):
    """检查API健康状态"""
    try:
        start_time = time.time()
        response = requests.get(f'{base_url}/health', timeout=5)
        response_time = time.time() - start_time
        
        return {
            'status': response.status_code == 200,
            'response_time': round(response_time * 1000, 2),  # ms
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        return {
            'status': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

def monitor_performance(duration_minutes=5):
    """监控性能指定时间"""
    print(f"开始性能监控，持续 {duration_minutes} 分钟...")
    
    stats = []
    interval = 30  # 30秒间隔
    
    for i in range(int(duration_minutes * 60 / interval)):
        system_stats = get_system_stats()
        api_stats = check_api_health()
        
        combined_stats = {
            'system': system_stats,
            'api': api_stats
        }
        
        stats.append(combined_stats)
        
        print(f"检查 {i+1}: CPU {system_stats['cpu_percent']}%, 内存 {system_stats['memory_percent']}%, API响应 {api_stats.get('response_time', 'N/A')}ms")
        
        time.sleep(interval)
    
    # 保存监控结果
    with open('performance_monitor.json', 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    print("性能监控完成，结果已保存到 performance_monitor.json")

if __name__ == '__main__':
    monitor_performance(1)  # 监控1分钟作为示例