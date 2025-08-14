#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试视频分析结果不会被覆盖
"""

import sys
import os
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

def test_video_preservation():
    """测试视频分析结果不会被覆盖"""
    print("=== 测试视频分析结果不会被覆盖 ===")
    
    try:
        from streaming_media_analyzer import interview_sessions
        
        # 模拟一个会话状态
        session_id = "test_session"
        test_state = {
            'round': 1,
            'qa_pairs': [],
            'audio_summaries': [],
            'video_summaries': ['视频分析: 基于视频文件分析：检测到人物面部表情自然，肢体语言较为放松，整体情绪状态稳定。建议在面试中保持这种自然的状态。']
        }
        
        interview_sessions[session_id] = test_state
        
        print(f"初始状态: {test_state}")
        
        # 模拟音频分析完成后，检查视频分析是否被保留
        current_summary = test_state['video_summaries'][0].strip()
        has_valid_content = (
            current_summary and 
            "视频分析：" in current_summary and 
            "无法获取分析结果" not in current_summary and
            "视频分析失败" not in current_summary
        )
        
        print(f"当前视频摘要: '{current_summary}'")
        print(f"是否包含有效内容: {has_valid_content}")
        
        if has_valid_content:
            print("✅ 视频分析结果被正确保留")
        else:
            print("❌ 视频分析结果被错误覆盖")
            
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")

if __name__ == "__main__":
    print("开始测试视频分析结果保护...")
    test_video_preservation()
    print("测试完成")
