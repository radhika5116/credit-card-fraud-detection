from django.urls import path
from .views import signup, LoginPage, LogoutPage, index, otpVerify, home, about, contact, forgotPass, upload_data, reports, view_data, delete_data, prediction_button, analysis, add_manual, add_csv, retrieve_data_by_id, predict_data_manually, predict_csv_multi, edit_profile, password_reset


urlpatterns = [
    
    path('', index, name='index'),
    path('home/', home, name="home"),
    path('signup/', signup, name='signup'),
    path('verify/<slug:username>', otpVerify, name='verify'),
    
    path('login/', LoginPage, name='login'),
    path('forgot-password/', forgotPass, name='forgot-password'),
    
    path('password_reset/', password_reset, name='password_reset'),
    path('password_reset/<uidb64>/<token>/', password_reset, name='password_reset_confirm'),
    
    path('about/', about, name='about'),
    path('contact/', contact, name='contact'),
    path('edit_profile/', edit_profile, name='edit_profile'),
    
    path('upload_data/',upload_data,name='upload_data'),
    
    path('reports/',reports,name='reports'),
    
    path('view_data/<int:id>', view_data, name="view_data"),
    path('retrieve_data_by_id/<int:id>/',retrieve_data_by_id,name='retrieve_data_by_id'),
    
    path('analysis/<int:id>',analysis,name='analysis'),
    
    path('prediction_button/<int:id>',prediction_button,name='prediction_button'),
    
    path('add_manual/', add_manual, name='add_manual'),
    path('predict_data_manually/',predict_data_manually,name='predict_data_manually'),
    
    path('add_csv/<int:id>', add_csv, name='add_csv'),
    path('predict_csv_multi/<int:id>',predict_csv_multi,name='predict_csv_multi'),
    
    path('delete_data/<int:id>', delete_data, name="delete_data"),
    
    path('logout/', LogoutPage, name='logout'),
    
]