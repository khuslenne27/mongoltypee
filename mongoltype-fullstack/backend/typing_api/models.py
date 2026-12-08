import uuid
from django.conf import settings
from django.db import models
class Word(models.Model):
    language = models.CharField(max_length=12,choices=[('en','English'),('mn-Cyrl','Кирилл'),('mn-Mong','Монгол бичиг')])
    text = models.CharField(max_length=200)
    cyrillic = models.CharField(max_length=200,blank=True)
    verified = models.BooleanField(default=False)
    source = models.CharField(max_length=500,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['language','text'],name='unique_language_word')]
    def __str__(self): return f'{self.language}: {self.text}'
class TestSession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='typing_sessions')
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    visitor = models.UUIDField(db_index=True)
    language = models.CharField(max_length=12)
    mode = models.CharField(max_length=10,default='time')
    category = models.CharField(max_length=16,default='words')
    amount = models.PositiveIntegerField(default=30)
    duration = models.PositiveIntegerField(default=30)
    text = models.TextField()
    demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True,blank=True)
    browser_owned = models.BooleanField(default=False)
    corpus = models.CharField(max_length=12, default='', blank=True)
    recovered_start = models.BooleanField(default=False)
    checkpoint_text = models.TextField(default='', blank=True)
    checkpoint_seq = models.PositiveIntegerField(default=0)
    checkpoint_at = models.DateTimeField(null=True, blank=True)
    integrity_ok = models.BooleanField(default=True)
class Result(models.Model):
    session = models.OneToOneField(TestSession,on_delete=models.CASCADE)
    typed_text = models.TextField()
    elapsed_ms = models.PositiveIntegerField()
    wpm = models.FloatField()
    accuracy = models.FloatField()
    errors = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    rank_eligible = models.BooleanField(default=False, db_index=True)
    rank_reason = models.CharField(max_length=120, default='No live verification')

class Challenge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    language = models.CharField(max_length=12)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    code = models.CharField(max_length=8, unique=True, null=True, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    mode = models.CharField(max_length=10, default='words')
    amount = models.PositiveIntegerField(default=25)

class ChallengeEntry(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='entries')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    elapsed_ms = models.PositiveIntegerField(null=True, blank=True)
    wpm = models.FloatField(null=True, blank=True)
    progress = models.PositiveIntegerField(default=0)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['challenge', 'user'], name='unique_challenge_user')]
