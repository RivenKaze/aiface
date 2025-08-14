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
            'video_files': [],
            'analysis_results': [],  # 存储实时分析结果
            'audio_graph': None,     # 音频分析图
            'video_graph': None      # 视频分析图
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
    """停止录制会话"""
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
    
    if session_id not in session_controllers:
        return JsonResponse({'error': f'会话不存在或已结束: {session_id}'})
    
    try:
        controller = session_controllers[session_id]
        
        # 检查会话状态
        if controller.get('status') == 'stopped':
            return JsonResponse({'error': '会话已经停止'})
        
        controller['status'] = 'stopped'
        logger.info(f'停止录制会话: {session_id}')
        
        return JsonResponse({
            'success': True,
            'session_id': session_id,
            'message': '录制已停止'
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
        
        # 返回最新的分析结果
        results = {
            'session_id': session_id,
            'analysis_results': controller.get('analysis_results', []),
            'latest_audio': None,
            'latest_video': None
        }
        
        # 获取最新的音频和视频分析结果
        if controller.get('analysis_results'):
            latest_results = controller['analysis_results'][-1] if controller['analysis_results'] else {}
            results['latest_audio'] = latest_results.get('audio_analysis')
            results['latest_video'] = latest_results.get('video_analysis')
        
        return JsonResponse(results)
        
    except Exception as e:
        logger.error(f'获取分析结果失败: {str(e)}')
        return JsonResponse({'error': f'获取分析结果失败: {str(e)}'})

def analyze_media_chunk(file_path, chunk_type, session_id):
    """分析媒体块并返回结果"""
    try:
        controller = session_controllers[session_id]
        
        # 延迟初始化分析图
        if chunk_type == 'audio' and controller['audio_graph'] is None:
            controller['audio_graph'] = build_audio_graph()
        elif chunk_type == 'video' and controller['video_graph'] is None:
            controller['video_graph'] = build_video_graph()
        
        # 执行分析
        if chunk_type == 'audio' and controller['audio_graph']:
            result = controller['audio_graph'].invoke({"audio_path": str(file_path)})
            analysis_result = {
                'type': 'audio',
                'file_path': str(file_path),
                'timestamp': datetime.now().isoformat(),
                'audio_analysis': result
            }
        elif chunk_type == 'video' and controller['video_graph']:
            result = controller['video_graph'].invoke({"video_path": str(file_path)})
            analysis_result = {
                'type': 'video',
                'file_path': str(file_path),
                'timestamp': datetime.now().isoformat(),
                'video_analysis': result
            }
        else:
            analysis_result = {
                'type': chunk_type,
                'file_path': str(file_path),
                'timestamp': datetime.now().isoformat(),
                'error': f'无法分析{chunk_type}文件'
            }
        
        # 添加到会话的分析结果中
        controller['analysis_results'].append(analysis_result)
        
        logger.info(f'{chunk_type}分析完成: {file_path}')
        return analysis_result
        
    except Exception as e:
        logger.error(f'{chunk_type}分析失败: {e}')
        error_result = {
            'type': chunk_type,
            'file_path': str(file_path),
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }
        controller['analysis_results'].append(error_result)
        return error_result

@login_required
@csrf_exempt
def upload_media_chunk(request):
    """接收前端上传的媒体数据块并立即分析"""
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
        
        # 立即分析文件
        analysis_result = analyze_media_chunk(file_path, chunk_type, session_id)
        
        return JsonResponse({
            'success': True,
            'file_path': str(file_path),
            'message': f'{chunk_type}文件保存并分析成功',
            'analysis_result': analysis_result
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