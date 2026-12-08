import secrets
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.db.models import Q
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Challenge, ChallengeEntry, Word
from .scoring import units

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create(request):
    language=request.data.get('language', 'mn-Cyrl')
    if language not in ('mn-Cyrl', 'mn-Mong', 'en'):
        return Response({'detail':'Хэл буруу байна.'}, status=400)
    mode=request.data.get('mode','words')
    amount=request.data.get('amount',25)
    if mode not in ('time','words') or type(amount) is not int or amount not in ([15,30,60,120] if mode=='time' else [10,25,50,100]):
        return Response({'detail':'Уралдааны тохиргоо буруу байна.'},status=400)
    words=Word.objects.filter(language=language)
    if language=='mn-Mong':
        words=words.filter(Q(verified=True)|Q(source__startswith='Khudam/Wiktionary | '))
    else:
        words=words.filter(verified=True)
    pool=list(words.values_list('text', flat=True))
    if not pool:return Response({'detail':'Үгийн сан хоосон байна. setup_typing ажиллуулна уу.'}, status=503)
    text=' '.join(secrets.choice(pool) for _ in range(600 if mode=='time' else amount))
    for _ in range(10):
        try:
            with transaction.atomic():
                challenge=Challenge.objects.create(owner=request.user, language=language, text=text, code=secrets.token_hex(4).upper(), mode=mode, amount=amount)
                ChallengeEntry.objects.create(challenge=challenge, user=request.user)
            return Response({'id':str(challenge.id), 'code':challenge.code}, status=201)
        except IntegrityError:
            continue
    return Response({'detail':'Өрөө үүсгэж чадсангүй. Дахин оролдоно уу.'},status=503)

@api_view(['GET'])
def lookup(request, code):
    challenge=Challenge.objects.filter(code=code.upper()).first()
    if not challenge:return Response({'detail':'Өрөө олдсонгүй. Кодоо шалгана уу.'}, status=404)
    return Response({'id':str(challenge.id)})

@api_view(['GET'])
def detail(request, pk):
    challenge=Challenge.objects.filter(pk=pk).select_related('owner').first()
    if not challenge:return Response({'detail':'Өрөө олдсонгүй.'}, status=404)
    if not challenge.code:return Response({'detail':'Энэ нь хуучин уралдаан байна. Шинэ өрөө үүсгэнэ үү.'},status=410)
    finalize_timed(challenge)
    entries=list(challenge.entries.select_related('user').order_by('id'))
    mine=next((e for e in entries if request.user.is_authenticated and e.user_id==request.user.id),None)
    started=bool(challenge.starts_at and timezone.now()>=challenge.starts_at)
    total=len(units(challenge.text))
    finished=sorted((e for e in entries if e.finished_at),key=(lambda e:(-e.progress,e.pk)) if challenge.mode=='time' else (lambda e:(e.finished_at,e.pk)))
    if challenge.mode=='time':
        ranks={e.pk:next(i+1 for i,other in enumerate(finished) if other.progress==e.progress) for e in finished}
    else:
        ranks={e.pk:i+1 for i,e in enumerate(finished)}
    return Response({'id':str(challenge.id),'code':challenge.code,'owner':challenge.owner.username,'is_owner':bool(request.user.is_authenticated and request.user.id==challenge.owner_id),
        'language':challenge.language,'mode':challenge.mode,'amount':challenge.amount,'text':challenge.text if started and mine else '',
        'starts_at':challenge.starts_at.isoformat() if challenge.starts_at else None,'server_time':timezone.now().isoformat(),
        'joined':bool(mine),'finished':bool(mine and mine.finished_at),
        'participants':[{'name':e.user.username,'progress':min(100,round(e.progress*100/total)) if total else 0,'correct':e.progress,'rank':ranks.get(e.pk),
                         'elapsed_ms':e.elapsed_ms,'wpm':e.wpm} for e in entries]})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def join(request, pk):
    with transaction.atomic():
        challenge=Challenge.objects.select_for_update().filter(pk=pk,code__isnull=False).first()
        if not challenge:return Response({'detail':'Өрөө олдсонгүй.'},status=404)
        if challenge.entries.filter(user=request.user).exists():return Response({'joined':True})
        if challenge.starts_at:return Response({'detail':'Уралдаан эхэлсэн тул нэгдэх боломжгүй.'},status=400)
        if challenge.entries.count()>=20:return Response({'detail':'Өрөө дүүрсэн байна.'},status=400)
        ChallengeEntry.objects.create(challenge=challenge,user=request.user)
    return Response({'joined':True})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def start(request, pk):
    with transaction.atomic():
        challenge=Challenge.objects.select_for_update().filter(pk=pk,code__isnull=False).first()
        if not challenge:return Response({'detail':'Өрөө олдсонгүй.'},status=404)
        if challenge.owner_id!=request.user.id:return Response({'detail':'Зөвхөн өрөө үүсгэгч эхлүүлнэ.'},status=403)
        if not challenge.starts_at:
            challenge.starts_at=timezone.now()+timedelta(seconds=5)
            challenge.save(update_fields=['starts_at'])
    return Response({'starts_at':challenge.starts_at.isoformat()})

def finalize_timed(challenge):
    if challenge.mode!='time' or not challenge.starts_at:return
    deadline=challenge.starts_at+timedelta(seconds=challenge.amount)
    if timezone.now()<deadline:return
    with transaction.atomic():
        entries=challenge.entries.select_for_update().filter(finished_at__isnull=True)
        for entry in entries:
            entry.finished_at=deadline
            entry.elapsed_ms=challenge.amount*1000
            entry.wpm=round(entry.progress/5/(challenge.amount/60),1)
            entry.save(update_fields=['finished_at','elapsed_ms','wpm'])

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def progress(request, pk):
    with transaction.atomic():
        entry=ChallengeEntry.objects.select_for_update().select_related('challenge').filter(challenge_id=pk,user=request.user).first()
        if not entry:return Response({'detail':'Эхлээд өрөөнд нэгдэнэ үү.'},status=403)
        challenge=entry.challenge
        now=timezone.now()
        if not challenge.starts_at or now<challenge.starts_at:return Response({'detail':'Уралдаан эхлээгүй байна.'},status=400)
        if entry.finished_at:return Response({'progress':entry.progress})
        if challenge.mode=='time' and now>=challenge.starts_at+timedelta(seconds=challenge.amount):
            return Response({'detail':'Хугацаа дууссан.'},status=400)
        typed=request.data.get('text')
        if not isinstance(typed,str) or len(typed)>len(challenge.text)+100:return Response({'detail':'Бичвэр буруу байна.'},status=400)
        target=units(challenge.text);actual=units(typed);correct=0
        for a,b in zip(target,actual):
            if a!=b:break
            correct+=1
        entry.progress=correct
        entry.save(update_fields=['progress'])
    return Response({'progress':correct})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def finish(request, pk):
    with transaction.atomic():
        entry=ChallengeEntry.objects.select_for_update().select_related('challenge').filter(challenge_id=pk,user=request.user).first()
        if not entry:return Response({'detail':'Эхлээд өрөөнд нэгдэнэ үү.'},status=403)
        if entry.finished_at:return Response({'elapsed_ms':entry.elapsed_ms,'wpm':entry.wpm})
        if not entry.challenge.starts_at or timezone.now()<entry.challenge.starts_at:return Response({'detail':'Уралдаан эхлээгүй байна.'},status=400)
        if entry.challenge.mode=='time':return Response({'detail':'Хугацаа дуусахыг хүлээнэ үү.'},status=400)
        typed=request.data.get('text')
        if not isinstance(typed,str) or typed!=entry.challenge.text:return Response({'detail':'Эхийг алдаагүй бүтэн бичнэ үү.'},status=400)
        now=timezone.now();elapsed=max(100,int((now-entry.challenge.starts_at).total_seconds()*1000))
        entry.finished_at=now;entry.elapsed_ms=elapsed;entry.progress=len(units(typed));entry.wpm=round(len(units(typed))/5/(elapsed/60000),1)
        entry.save(update_fields=['finished_at','elapsed_ms','progress','wpm'])
    return Response({'elapsed_ms':entry.elapsed_ms,'wpm':entry.wpm})
