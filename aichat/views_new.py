
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import login, authenticate
from django.contrib.auth import logout
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

import os
import json
import threading
import queue
import time
from datetime import datetime
from pathlib import Path
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 添加项目路径
import sys
sys.path.append(str(Path(__file__).resolve().parent / 'inter'))

# 导入agent分析工具
from agents.audio_agent import build_audio_graph
from agents.video_agent import build_video_graph

# 全局变量存储会话控制器
session_controllers = {}

@login_required
def chat_view(request):
    """聊天页面视图"""
    return render(request, 'aichat/chat.html')

@login_required
def register_view(request):
    """注册页面视图"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'账号创建成功！欢迎 {username}，请登录。')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'aichat/register.html', {'form': form})

@login_required
@csrf_exempt
def start_recording(request):
    """开始录制会话 - 只创建会话目录，不启动录制"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持POST请求'})
    
    try:
        # 生成会话ID
        session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 创建输出目录
        base_dir = Path(__file__).resolve().parent
        output_dir = base_dir / 'inter' / 'output' / session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / 'audio').mkdir(parents=True, exist_ok=True)
        (output_dir / 'video').mkdir(parents=True, exist_ok=True)
        
        logger.info(f'创建会话目录: {output_dir}')
        
        # 存储会话信息
        session_controllers[session_id] = {
            'output_dir': output_dir,
            'start_time': datetime.now(),
            'status': 'recording',
            'audio_files': [],
            'video_files': []
        }
        
        logger.info(f'开始录制会话: {session_id}')
        
        return JsonResponse({
            'success': True,
            'session_id': session_id,
            'message': '录制已开始'
        })
        
    except Exception as e:
        logger.error(f'开始录制失败: {str(e)}')
        return JsonResponse({'error': f'开始录制失败: {str(e)}'})

@login_required
@csrf_exempt
def stop_recording(request):
    """停止录制会话 - 分析已上传的文件"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持POST请求'})
    
    # 从POST数据或JSON中获取session_id
    session_id = None
    if request.POST.get('session_id'):
        session_id = request.POST.get('session_id')
    elif request.body:
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
        except:
            pass
    
    if not session_id:
        return JsonResponse({'error': '缺少session_id参数'})
    
    logger.info(f'尝试停止会话: {session_id}')
    logger.info(f'当前活跃会话: {list(session_controllers.keys())}')
    
    if session_id not in session_controllers:
        return JsonResponse({'error': f'会话不存在或已结束: {session_id}'})
    
    try:
        controller = session_controllers[session_id]
        
        # 检查会话状态
        if controller.get('status') == 'stopped':
            return JsonResponse({'error': '会话已经停止'})
        
        # 分析上传的文件
        audio_summary = "无音频文件"
        video_summary = "无视频文件"
        
        try:
            # 分析音频文件
            audio_files = list(controller['output_dir'].glob('audio/*.wav')) + list(controller['output_dir'].glob('audio/*.mp4'))
            if audio_files:
                audio_graph = build_audio_graph()
                audio_results = []
                for audio_file in audio_files:
                    try:
                        result = audio_graph.invoke({"audio_path": str(audio_file)})
                        audio_results.append(result)
                    except Exception as e:
                        logger.error(f'音频分析失败: {e}')
                
                if audio_results:
                    audio_summary = "音频分析完成"
                    # 保存音频分析结果
                    with open(controller['output_dir'] / 'audio' / 'audio_analysis.json', 'w', encoding='utf-8') as f:
                        json.dump(audio_results, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f'音频分析失败: {e}')
            audio_summary = f"音频分析失败: {e}"
        
        try:
            # 分析视频文件
            video_files = list(controller['output_dir'].glob('video/*.mp4')) + list(controller['output_dir'].glob('video/*.webm'))
            if video_files:
                video_graph = build_video_graph()
                video_results = []
                for video_file in video_files:
                    try:
                        result = video_graph.invoke({"video_path": str(video_file)})
                        video_results.append(result)
                    except Exception as e:
                        logger.error(f'视频分析失败: {e}')
                
                if video_results:
                    video_summary = "视频分析完成"
                    # 保存视频分析结果
                    with open(controller['output_dir'] / 'video' / 'video_analysis.json', 'w', encoding='utf-8') as f:
                        json.dump(video_results, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f'视频分析失败: {e}')
            video_summary = f"视频分析失败: {e}"
        
        controller['status'] = 'stopped'
        logger.info(f'停止录制会话: {session_id}')
        
        return JsonResponse({
            'success': True,
            'session_id': session_id,
            'audio_summary': audio_summary,
            'video_summary': video_summary,
            'message': '录制已停止，分析完成'
        })
        
    except Exception as e:
        logger.error(f'停止录制失败: {str(e)}')
        return JsonResponse({'error': f'停止录制失败: {str(e)}'})

@login_required
@csrf_exempt
def get_analysis_results(request):
    """获取实时分析结果"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持POST请求'})
    
    # 从POST数据或JSON中获取session_id
    session_id = None
    if request.POST.get('session_id'):
        session_id = request.POST.get('session_id')
    elif request.body:
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
        except:
            pass
    
    if not session_id:
        return JsonResponse({'error': '缺少session_id参数'})
    
    if session_id not in session_controllers:
        return JsonResponse({'error': '会话不存在'})
    
    try:
        controller = session_controllers[session_id]
        
        # 检查是否有新的分析结果
        audio_analysis_path = controller['output_dir'] / 'audio' / 'audio_analysis.json'
        video_analysis_path = controller['output_dir'] / 'video' / 'video_analysis.json'
        
        results = {
            'session_id': session_id,
            'audio_analysis': None,
            'video_analysis': None,
            'transcripts': None
        }
        
        # 读取音频分析结果
        if audio_analysis_path.exists():
            try:
                with open(audio_analysis_path, 'r', encoding='utf-8') as f:
                    audio_data = json.load(f)
                    if audio_data:
                        results['audio_analysis'] = audio_data[-1] if audio_data else None
            except Exception as e:
                logger.error(f'读取音频分析结果失败: {e}')
        
        # 读取视频分析结果
        if video_analysis_path.exists():
            try:
                with open(video_analysis_path, 'r', encoding='utf-8') as f:
                    video_data = json.load(f)
                    if video_data:
                        results['video_analysis'] = video_data[-1] if video_data else None
            except Exception as e:
                logger.error(f'读取视频分析结果失败: {e}')
        
        return JsonResponse(results)
        
    except Exception as e:
        logger.error(f'获取分析结果失败: {str(e)}')
        return JsonResponse({'error': f'获取分析结果失败: {str(e)}'})

@login_required
@csrf_exempt
def upload_media_chunk(request):
    """接收前端上传的媒体数据块"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持POST请求'})
    
    if 'chunk' not in request.FILES:
        return JsonResponse({'error': '缺少媒体文件'})
    
    chunk = request.FILES['chunk']
    session_id = request.POST.get('session_id')
    chunk_type = request.POST.get('type', 'video')  # video 或 audio
    
    if not session_id:
        return JsonResponse({'error': '缺少session_id参数'})
    
    if session_id not in session_controllers:
        return JsonResponse({'error': '会话不存在'})
    
    try:
        controller = session_controllers[session_id]
        
        # 确定保存路径
        if chunk_type == 'audio':
            save_dir = controller['output_dir'] / 'audio'
            prefix = 'audio'
            ext = 'wav'
        else:
            save_dir = controller['output_dir'] / 'video'
            prefix = 'video'
            ext = 'mp4'
        
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime('%H%M%S_%f')[:-3]
        filename = f"{prefix}_{timestamp}.{ext}"
        file_path = save_dir / filename
        
        # 保存文件
        with open(file_path, 'wb+') as destination:
            for chunk_data in chunk.chunks():
                destination.write(chunk_data)
        
        # 更新会话中的文件列表
        if chunk_type == 'audio':
            controller['audio_files'].append(str(file_path))
        else:
            controller['video_files'].append(str(file_path))
        
        logger.info(f'保存{chunk_type}文件: {file_path}')
        
        return JsonResponse({
            'success': True,
            'file_path': str(file_path),
            'message': f'{chunk_type}文件保存成功'
        })
        
    except Exception as e:
        logger.error(f'保存媒体文件失败: {str(e)}')
        return JsonResponse({'error': f'保存媒体文件失败: {str(e)}'})

def login_view(request):
    """登录页面视图"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('chat')
        else:
            messages.error(request, '用户名或密码错误')
    return render(request, 'aichat/login.html')

def logout_view(request):
    """登出视图"""
    logout(request)
    return redirect('login') 