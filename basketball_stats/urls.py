from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('division/<int:division_id>/<str:gender>/teams', views.teams_list, name='teams_list'),
    path('division/<int:division_id>/<str:gender>/teams/<int:team_id>', views.team_detail, name='team_detail'),
    path('division/<int:division_id>/<str:gender>/players', views.players_list, name='players_list'),
    path('division/<int:division_id>/<str:gender>/conferences', views.conferences_list, name='conferences_list'),
    path('division/<int:division_id>/<str:gender>/conferences/<str:conference_id>', views.conferences_list, name='conference_teams_list'),
]