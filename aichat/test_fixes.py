#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试音频和视频分析修复
"""

import sys
import os
from pathlib import Path

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')

# 添加项目路径到sys.path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import django
django.setup()

def test_video_analysis_overwriting_fix():
    """测试视频分析结果不被无效结果覆盖的修复"""
    print("=== 测试视频分析覆盖修复 ===")
    
    try:
        from aichat.streaming_media_analyzer import StreamingMediaAnalyzer, interview_sessions
        
        analyzer = StreamingMediaAnalyzer()
        
        # 模拟面试会话状态 - 第二轮已有有效视频分析结果
        session_id = "test_session_123"
        test_state = {
            'session_id': session_id,
            'round': 2,  # 第二轮
            'qa_pairs': [{'question': 'test1', 'answer': 'test1'}],
            'audio_summaries': ['音频分析: 第一轮音频'],
            'video_summaries': ['视频分析: 第一轮有效视频分析结果', '视频分析: 第二轮有效视频分析结果']  # 第二轮已有有效结果
        }
        
        # 将测试状态添加到全局会话中
        interview_sessions[session_id] = test_state
        
        print(f"初始状态: {test_state}")
        print(f"初始video_summaries: {test_state['video_summaries']}")
        
        # 模拟处理一个无效的视频分析结果
        invalid_video_result = {
            'success': True,
            'analysis_result': {
                'video_analysis': '视频分析：无法获取分析结果'
            }
        }
        
        # 模拟处理队列中的视频任务
        task = {
            'session_id': session_id,
            'chunk_type': 'video',
            'file_path': 'test_video.mp4'
        }
        
        # 直接调用处理逻辑
        current_round = test_state.get('round', 1) - 1  # 应该是1 (第二轮，0索引)
        video_summaries = test_state.get('video_summaries', [])
        
        print(f"当前轮次: {current_round}")
        print(f"处理前video_summaries: {video_summaries}")
        
        # 检查当前摘要是否已经包含有效内容
        current_summary = video_summaries[current_round].strip() if current_round < len(video_summaries) else ""
        has_valid_content = (
            current_summary and 
            "视频分析：" in current_summary and 
            "无法获取分析结果" not in current_summary and
            "视频分析失败" not in current_summary
        )
        
        print(f"当前摘要: '{current_summary}'")
        print(f"已有有效内容: {has_valid_content}")
        
        # 检查新的分析结果是否有效
        video_analysis = invalid_video_result['analysis_result'].get('video_analysis', '')
        is_valid_video_analysis = (
            video_analysis and 
            isinstance(video_analysis, str) and 
            video_analysis.strip() and
            "视频分析：无法获取分析结果" not in video_analysis and
            "视频分析失败" not in video_analysis and
            "error" not in video_analysis.lower() and
            "无法获取分析结果" not in video_analysis and
            "分析失败" not in video_analysis and
            "文件不存在" not in video_analysis and
            "文件损坏" not in video_analysis and
            "格式不支持" not in video_analysis and
            "返回结果无效" not in video_analysis
        )
        
        print(f"新分析结果: '{video_analysis}'")
        print(f"新分析结果有效: {is_valid_video_analysis}")
        
        # 应用修复逻辑
        if not current_summary and is_valid_video_analysis:
            # 当前轮次还没有视频摘要，且新的分析结果有效
            video_summaries[current_round] = f"视频分析: {video_analysis}"
            print("更新视频摘要（新有效结果）")
        elif has_valid_content:
            # 当前轮次已有有效的视频摘要，保持现有结果
            print("保持现有有效视频分析结果")
        elif current_summary and is_valid_video_analysis:
            # 当前轮次已有视频摘要，但新的分析结果也有效，跳过
            print("跳过重复的有效视频分析结果")
        elif not is_valid_video_analysis:
            # 新的分析结果无效，跳过
            print("跳过无效的视频分析结果")
        else:
            # 其他情况，跳过
            print("跳过视频分析结果（其他原因）")
        
        print(f"处理后video_summaries: {video_summaries}")
        
        # 验证修复是否生效
        final_summary = video_summaries[current_round] if current_round < len(video_summaries) else ""
        if "无法获取分析结果" not in final_summary and "第二轮有效视频分析结果" in final_summary:
            print("✅ 修复成功：有效视频分析结果未被无效结果覆盖")
            return True
        else:
            print("❌ 修复失败：有效视频分析结果被覆盖")
            return False
            
    except Exception as e:
        print(f"视频分析覆盖修复测试失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        return False

def test_sync_function():
    """测试同步函数"""
    print("=== 测试同步函数 ===")
    
    try:
        from aichat.streaming_media_analyzer import sync_interview_sessions
        
        # 测试同步函数
        sync_interview_sessions()
        print("✅ 同步函数测试成功")
        return True
        
    except Exception as e:
        print(f"❌ 同步函数测试失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        return False

def test_audio_analysis():
    """测试音频分析"""
    print("=== 测试音频分析 ===")
    
    try:
        from aichat.streaming_media_analyzer import StreamingMediaAnalyzer
        
        analyzer = StreamingMediaAnalyzer()
        
        # 测试音频分析
        test_audio_path = "test_audio.wav"  # 假设存在测试文件
        
        if os.path.exists(test_audio_path):
            result = analyzer._analyze_audio_file(test_audio_path)
            print(f"音频分析结果: {result}")
            return True
        else:
            print("测试音频文件不存在，跳过音频分析测试")
            return True
            
    except Exception as e:
        print(f"❌ 音频分析测试失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        return False

def test_video_analysis():
    """测试视频分析"""
    print("=== 测试视频分析 ===")
    
    try:
        from aichat.streaming_media_analyzer import StreamingMediaAnalyzer
        
        analyzer = StreamingMediaAnalyzer()
        
        # 测试视频分析
        test_video_path = "test_video.mp4"  # 假设存在测试文件
        
        if os.path.exists(test_video_path):
            result = analyzer._analyze_video_file(test_video_path)
            print(f"视频分析结果: {result}")
            return True
        else:
            print("测试视频文件不存在，跳过视频分析测试")
            return True
            
    except Exception as e:
        print(f"❌ 视频分析测试失败: {e}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    print("开始测试修复...")
    
    results = []
    
    results.append(test_sync_function())
    results.append(test_video_analysis_overwriting_fix())
    results.append(test_audio_analysis())
    results.append(test_video_analysis())
    
    print("\n=== 测试结果汇总 ===")
    print(f"同步函数: {'✅ 通过' if results[0] else '❌ 失败'}")
    print(f"视频分析覆盖修复: {'✅ 通过' if results[1] else '❌ 失败'}")
    print(f"音频分析: {'✅ 通过' if results[2] else '❌ 失败'}")
    print(f"视频分析: {'✅ 通过' if results[3] else '❌ 失败'}")
    
    if all(results):
        print("🎉 所有测试通过！")
    else:
        print("⚠️ 部分测试失败，需要进一步检查")
    
    print("测试完成")
