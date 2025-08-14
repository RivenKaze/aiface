from django.urls import path
from . import views

urlpatterns = [
    path('', views.chat_view, name='chat'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('start-recording/', views.start_recording, name='start_recording'),
    path('stop-recording/', views.stop_recording, name='stop_recording'),
    path('upload-media-chunk/', views.upload_media_chunk, name='upload_media_chunk'),
    path('get-analysis-results/', views.get_analysis_results, name='get_analysis_results'),
    path('audio-devices/', views.audio_devices_view, name='audio_devices'),
    path('resume/', views.resume_view, name='resume'),
    path('resume/edit/', views.resume_edit_view, name='resume_edit'),
    
                    # 面试相关API
    path('start-interview/', views.start_interview, name='start_interview'),
    path('get-interview-question/', views.get_interview_question, name='get_interview_question'),
    path('submit-interview-answer/', views.submit_interview_answer, name='submit_interview_answer'),
    path('pause-and-analyze/', views.pause_and_analyze, name='pause_and_analyze'),
    path('get-interview-status/', views.get_interview_status, name='get_interview_status'),
    path('end-interview/', views.end_interview, name='end_interview'),
    path('analyze-interview/', views.analyze_interview_view, name='analyze_interview'),
    path('update-interview-analysis/', views.update_interview_analysis, name='update_interview_analysis'),
                
                # 调试页面
                path('debug/', views.debug_view, name='debug'),
                
                # TTS相关API
                path('generate-tts/', views.generate_tts, name='generate_tts'),
                
                # 面试记录相关
                path('interview-history/', views.interview_history_view, name='interview_history'),
                path('interview-detail/<str:session_id>/', views.interview_detail_view, name='interview_detail'),
                path('delete-interview-history/', views.delete_interview_history, name='delete_interview_history'),

]