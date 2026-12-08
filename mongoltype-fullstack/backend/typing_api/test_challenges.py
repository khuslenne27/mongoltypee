from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from .models import Challenge, ChallengeEntry, Word

class ChallengeTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='one',password='password')
        self.other=get_user_model().objects.create_user(username='two',password='password')
        self.third=get_user_model().objects.create_user(username='three',password='password')
        Word.objects.create(language='en',text='hello',verified=True)
        self.client.force_login(self.user)
        response=self.client.post('/api/challenges',{'language':'en'},content_type='application/json')
        self.assertEqual(response.status_code,201)
        self.id=response.json()['id'];self.code=response.json()['code'];self.path='/api/challenges/'+self.id
    def post(self,path,data=None):
        return self.client.post(path,data or {},content_type='application/json')
    def test_room_flow_and_live_order(self):
        self.assertEqual(self.client.get('/api/challenge-codes/'+self.code.lower()).json()['id'],self.id)
        waiting=self.client.get(self.path).json()
        self.assertEqual(waiting['text'],'')
        self.assertTrue(waiting['joined'])
        self.client.force_login(self.other)
        self.assertEqual(self.post(self.path+'/start').status_code,403)
        self.assertEqual(self.post(self.path+'/join').status_code,200)
        self.assertEqual(self.post(self.path+'/join').status_code,200)
        self.assertEqual(self.post(self.path+'/progress',{'text':'hello'}).status_code,400)
        self.client.force_login(self.user)
        self.assertEqual(self.post(self.path+'/start').status_code,200)
        self.assertEqual(self.client.get(self.path).json()['text'],'')
        self.client.force_login(self.third)
        self.assertEqual(self.post(self.path+'/join').status_code,400)
        self.client.force_login(self.user)
        Challenge.objects.filter(pk=self.id).update(starts_at=timezone.now()-timedelta(seconds=30))
        text=self.client.get(self.path).json()['text']
        self.assertEqual(self.post(self.path+'/progress',{'text':'hello x'}).status_code,200)
        rows=self.client.get(self.path).json()['participants']
        self.assertGreater(rows[0]['progress'],0)
        self.assertEqual(self.post(self.path+'/finish',{'text':'wrong'}).status_code,400)
        first=self.post(self.path+'/finish',{'text':text}).json()
        self.assertGreaterEqual(first['elapsed_ms'],30000)
        self.assertEqual(first,self.post(self.path+'/finish',{'text':text}).json())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.path).json()['text'],text)
        self.post(self.path+'/finish',{'text':text})
        rows=self.client.get(self.path).json()['participants']
        self.assertEqual([x['rank'] for x in rows],[1,2])
        self.assertEqual([x['progress'] for x in rows],[100,100])
        self.assertEqual(ChallengeEntry.objects.count(),2)
    def test_unjoined_cannot_read_text_or_submit(self):
        Challenge.objects.filter(pk=self.id).update(starts_at=timezone.now()-timedelta(seconds=1))
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.path).json()['text'],'')
        self.assertEqual(self.post(self.path+'/finish',{'text':'hello'}).status_code,403)
        self.assertEqual(self.post(self.path+'/progress',{'text':'hello'}).status_code,403)

    def test_mongolian_room_uses_attributed_words_not_unreviewed_conversions(self):
        Word.objects.create(language='mn-Mong',text='ᠮᠣᠩᠭᠣᠯ',verified=False,source='Khudam/Wiktionary | example')
        Word.objects.create(language='mn-Mong',text='ᠠᠠᠠ',verified=False,source='Unreviewed machine conversion')
        created=self.post('/api/challenges',{'language':'mn-Mong'})
        self.assertEqual(created.status_code,201)
        room=Challenge.objects.get(pk=created.json()['id'])
        self.assertEqual(set(room.text.split(' ')),{'ᠮᠣᠩᠭᠣᠯ'})
        path='/api/challenges/'+str(room.pk)
        self.client.force_login(self.other)
        self.assertEqual(self.post(path+'/join').status_code,200)
        self.client.force_login(self.user)
        self.post(path+'/start')
        Challenge.objects.filter(pk=room.pk).update(starts_at=timezone.now()-timedelta(seconds=1))
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(path).json()['text'],room.text)
        self.assertEqual(self.post(path+'/finish',{'text':room.text}).status_code,200)

    def test_timed_room_freezes_latest_progress_and_ranks_at_deadline(self):
        created=self.post('/api/challenges',{'language':'en','mode':'time','amount':15})
        self.assertEqual(created.status_code,201)
        pk=created.json()['id'];path='/api/challenges/'+pk
        self.client.force_login(self.other)
        self.assertEqual(self.post(path+'/join').status_code,200)
        self.client.force_login(self.user)
        self.post(path+'/start')
        room=Challenge.objects.get(pk=pk)
        start=timezone.now()-timedelta(seconds=10)
        Challenge.objects.filter(pk=pk).update(starts_at=start)
        self.post(path+'/progress',{'text':room.text[:20]})
        self.client.force_login(self.other)
        self.post(path+'/progress',{'text':room.text[:30]})
        self.assertEqual(self.post(path+'/finish',{'text':room.text}).status_code,400)
        Challenge.objects.filter(pk=pk).update(starts_at=timezone.now()-timedelta(seconds=16))
        self.assertEqual(self.post(path+'/progress',{'text':room.text[:40]}).status_code,400)
        data=self.client.get(path).json()
        self.assertEqual(data['mode'],'time')
        self.assertEqual(data['amount'],15)
        self.assertTrue(data['finished'])
        self.assertEqual([p['correct'] for p in data['participants']],[20,30])
        self.assertEqual([p['rank'] for p in data['participants']],[2,1])
        self.assertEqual(data['participants'][1]['wpm'],24)
        self.assertEqual(self.client.get(path).json()['participants'],data['participants'])

    def test_invalid_room_options_rejected(self):
        for data in [{'mode':'time','amount':25},{'mode':'words','amount':30},{'mode':'invalid','amount':25},{'mode':'time','amount':True}]:
            self.assertEqual(self.post('/api/challenges',{'language':'en',**data}).status_code,400)
