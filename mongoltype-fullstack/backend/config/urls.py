from django.contrib import admin
from django.urls import path
from typing_api import views
from typing_api.live import checkpoint
from typing_api.progress import progress
from typing_api import accounts
urlpatterns=[path('admin/',admin.site.urls),path('api/tests',views.new_test),path('api/tests/<uuid:pk>/start',views.start_test),path('api/results',views.result),path('api/history',views.history),path('api/leaderboard',views.leaderboard)]
urlpatterns += [path('api/tests/<uuid:pk>/checkpoint',checkpoint)]
urlpatterns += [path('api/identity',views.identity)]
urlpatterns += [path('api/progress',progress)]
urlpatterns += [path('api/auth/me',accounts.me),path('api/auth/register',accounts.register),
                path('api/auth/login',accounts.sign_in),path('api/auth/logout',accounts.sign_out)]
from typing_api import challenges
urlpatterns += [path('api/challenges', challenges.create), path('api/challenges/<uuid:pk>', challenges.detail),
                path('api/challenges/<uuid:pk>/start', challenges.start), path('api/challenges/<uuid:pk>/finish', challenges.finish)]
urlpatterns += [path('api/challenge-codes/<str:code>', challenges.lookup),
                path('api/challenges/<uuid:pk>/join', challenges.join), path('api/challenges/<uuid:pk>/progress', challenges.progress)]
