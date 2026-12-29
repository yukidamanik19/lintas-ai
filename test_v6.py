"""Regression checks on an isolated simulator. No API request or live session."""
import os,tempfile,unittest
from unittest.mock import patch
os.environ['AI_MODE']='offline'
import engine as e
import gateway as g
import tracking as tr

class Lintas(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        old=e.DB
        self.addCleanup(setattr,e,'DB',old)
        e.DB=temp.name+'/test.db'
        self.h=g.Hub(True)
        with e.workspace(True):e.init()
    def read(self,path='state'):return self.h.request(path,{},False)
    def t(self,n):return self.read()['threads'][n-1]
    def act(self,route,**values):return self.h.request(route,values,True)
    def send(self,n,text,role='pelanggan',approved=True):
        s=self.read('inbox')
        t=s['threads'][n-1]
        self.act('ingest',epoch=s['epoch'],id=t['id'],stream_key=t['stream_key'],text=text,role=role,approved=approved)
        return self.t(n)
    def edit(self,n,kind,i=0,**values):
        t=self.t(n)
        if kind=='finish':values.setdefault('verified',True)
        self.act('care',id=t['id'],version=t['version'],case=t['cases'][i]['id'],kind=kind,**values)
        return self.t(n)['cases'][i]
    def recheck(self,n):
        t=self.t(n)
        self.act('analyze',id=t['id'],version=t['version'])
        return self.t(n)
    def test_praise(self):
        for n in [1,7]:
            self.assertFalse(self.recheck(n)['cases'])
            self.assertFalse(self.t(n)['workflow']['respond'])
    def test_followup_not_third_need(self):
        for t in [self.t(3),self.send(3,'Gimana ya?'),self.recheck(3)]:
            self.assertEqual(len(t['cases']),2)
            self.assertFalse(any('owner' in c for c in t['cases']))
            self.assertTrue(t['workflow']['multi'])
            for w in ['invoice','filter oli']:self.assertIn(w,t['analysis']['reply'])
    def test_pair_in_one_message(self):
        t=self.send(1,'Tolong kirim invoice dan cek stok filter oli.')
        self.assertEqual(len(t['cases']),2)
        self.assertEqual({x['label'] for x in t['cases']},{'Dokumen','Suku cadang'})
    def test_independent_tracking(self):
        result=self.send(3,'Invoice sudah kami kirim.','staf')
        self.assertEqual([x['confirm'] for x in result['cases']],[True,False])
        self.edit(3,'finish',note='Sudah diterima sesuai bukti.')
        self.assertEqual(len(tr.needs(self.recheck(3))),1)
    def test_partial_result_ambiguous(self):
        t=self.send(3,'Sudah kami periksa.','staf')
        self.assertTrue(t['workflow']['unlinked'])
        self.assertTrue(all(c['stage']==tr.FOLLOW for c in t['cases']))
    def test_no_department_tracking(self):
        self.assertEqual(self.read()['stages'],[tr.REPLY,tr.FOLLOW,tr.WAIT,tr.DONE])
        self.assertNotIn('policy',self.read())
        c=self.t(5)['cases'][0]
        self.assertEqual(c['stage'],tr.FOLLOW)
        self.assertFalse(c['due'])
        t=self.send(5,'Kami sudah menghubungi Admin Servis.','staf')
        self.assertEqual(t['workflow']['chat'],tr.FOLLOW)
        self.assertFalse(t['cases'][0]['confirm'])
    def test_wait_for_customer(self):
        self.assertEqual(self.t(6)['workflow']['chat'],tr.WAIT)
        self.assertEqual(self.send(6,'Kelistrikan')['workflow']['chat'],tr.REPLY)
    def test_no_operational_endpoints(self):
        for path in ('progress','policy','assign'):
            with self.assertRaises(ValueError):self.act(path)
        for k in ('owner','due','stage'):
            with self.assertRaises(ValueError):self.edit(5,'memo',priority='Tinggi',note='Contoh',**{k:'x'})
    def test_no_guessed_deadline(self):
        t=self.send(1,'Apakah stok kampas rem ada? Besok jam 8 truk jalan.')
        self.assertFalse(t['cases'][0]['due'])
        c=self.send(1,'Kami akan kabari besok pagi.','staf')['cases'][0]
        self.assertFalse(c['due'])
        self.assertEqual(c['notice']['date'],'2026-12-22')
    def test_schedule_ack_late_verify(self):
        self.send(1,'Cek stok kampas rem ya.')
        self.send(1,'Pengecekan dilakukan besok pagi jam 8.','staf')
        t=self.send(1,'Siap terimakasih')
        self.assertFalse(t['workflow']['respond'])
        c=t['cases'][0]
        self.assertEqual((c['stage'],c['reference']['when']),(tr.FOLLOW,'2026-12-22T08:00'))
        self.act('advance',minutes=1440)
        self.assertFalse(self.t(1)['cases'][0]['late'])
        self.assertTrue(self.t(1)['cases'][0]['nudge'])
        c=self.send(1,'Stok kampas rem tersedia.','staf')['cases'][0]
        self.assertTrue(c['confirm'])
        self.assertFalse(c['closed'])
        self.assertFalse(c['due'])
        self.assertTrue(self.edit(1,'finish',note='Hasil telah disampaikan.')['closed'])
        self.assertFalse(tr.needs(self.recheck(1)))
    def test_reschedule(self):
        self.send(4,'Dijadwalkan besok jam 10.','staf')
        c=self.send(4,'Jadwal digeser ke lusa pukul 09.30.','staf')['cases'][0]
        self.assertEqual(c['reference']['when'],'2026-12-23T09:30')
        self.assertFalse(c['due'])
    def test_memo_cannot_mark_done(self):
        t=self.t(5)
        c=self.edit(5,'memo',note='Faktur masih dicek.',priority='Tinggi')
        self.assertEqual(self.t(5)['messages'],t['messages'])
        self.assertEqual(c['stage'],tr.FOLLOW)
        self.assertEqual(self.recheck(5)['cases'][0]['priority'],'Tinggi')
        self.assertNotIn('memo',self.read('inbox')['threads'][4])
    def test_must_confirm(self):
        with self.assertRaises(ValueError):self.edit(5,'finish',note='Hasil',verified=False)
        with self.assertRaises(ValueError):self.edit(5,'finish',note=' ')
    def test_notify_overdue(self):
        c=self.t(2)['cases'][0]
        self.assertTrue(c['late'])
        self.assertEqual(c['due'],'2026-12-21T14:00')
        c=self.send(2,'Hasil sudah kami kirim kepada Ibu.','staf')['cases'][0]
        self.assertEqual(c['commitments'][0]['delay'],20)
        self.assertFalse(c['late'])
        self.assertTrue(c['confirm'])
    def test_dual_times(self):
        self.send(1,'Ada stok kampas rem?')
        c=self.send(1,'Pengecekan dilakukan besok jam 8. Kami akan memberi kabar besok jam 10.','staf')['cases'][0]
        self.assertEqual(c['reminder'],'2026-12-22T08:00')
        self.assertEqual(c['due'],'2026-12-22T10:00')
        self.act('advance',minutes=1090)
        self.assertTrue(self.t(1)['cases'][0]['nudge'])
        self.assertFalse(self.t(1)['cases'][0]['late'])
        self.act('advance',minutes=60)
        self.assertEqual(self.read()['now'],'2026-12-22T09:30')
        self.assertFalse(self.t(1)['cases'][0]['late'])
        self.act('advance',minutes=60)
        self.assertTrue(self.t(1)['cases'][0]['late'])
    def test_adi_exact_phrase(self):
        self.send(1,'Ada stok kampas rem?')
        self.send(1,'Baik Pak, pengecekan dilakukan besok pagi jam 8. Nanti kami kabari hasilnya.','staf')
        t=self.send(1,'Siap, terima kasih.')
        self.assertEqual(t['workflow']['chat'],tr.FOLLOW)
        self.assertFalse(t['cases'][0]['due'])
        self.assertEqual(t['cases'][0]['reminder'],'2026-12-22T08:00')
        self.assertTrue(t['cases'][0]['notice'])
    def test_export(self):
        out=self.h.request('export',{},False).decode('utf-8-sig')
        self.assertIn('Status CC',out)
        self.assertNotIn('Tim terkait',out)
        self.assertNotIn('SLA',out)
    def test_sentiment(self):
        self.assertEqual(self.t(1)['workflow']['sentiment'],'Positif')
        self.assertEqual(self.send(1,'Saya kecewa, mesinnya masih berisik.')['workflow']['sentiment'],'Negatif')
    def test_ignore_and_new_request(self):
        self.edit(5,'ignore',note='Salah klasifikasi.')
        self.assertFalse(tr.needs(self.recheck(5)))
        self.assertEqual(len(tr.needs(self.send(5,'Tolong kirim ulang invoice bulan ini.'))),1)
    def test_hazard(self):
        c=self.send(1,'Rem blong, mohon bantuan!')['cases'][0]
        self.assertEqual(c['priority'],'Kritis')
        with self.assertRaises(ValueError):self.edit(1,'ignore',note='Tes')
    def test_no_contact(self):
        t=self.send(4,'Jangan hubungi saya lagi.')
        self.assertTrue(t['analysis']['blocked'])
        self.assertFalse(t['analysis']['reply'])
        with self.assertRaises(ValueError):self.send(4,'Baik.','staf')
    def test_staff_approval(self):
        with self.assertRaises(ValueError):self.send(1,'Baik','staf',False)
    def test_old_revision(self):
        t=self.t(5)
        self.send(5,'Terima kasih.')
        with self.assertRaises(ValueError):self.act('care',id=t['id'],case=t['cases'][0]['id'],version=t['version'],kind='memo',priority='Tinggi',note='Tes revisi')
    def test_separate_feed(self):
        t=self.read('inbox')['threads'][0]
        for k in ('analysis','cases','log','workflow'):self.assertNotIn(k,t)
    def test_reset(self):
        e.init()
        before=e.api('state',{},False)
        self.send(1,'Tolong cek stok filter oli.')
        self.act('reset')
        self.assertEqual(len(self.t(1)['messages']),2)
        self.assertEqual(e.api('state',{},False)['threads'],before['threads'])
    def test_schedule_question_not_a_booking(self):
        self.send(1,'Bisa cek stok kampas rem?')
        self.send(1,'Pengecekan kampas rem akan dilakukan besok pagi jam 8.','staf')
        t=self.send(1,'Kalau jadwal pengecekan kampas remnya jam berapa ya?')
        self.assertEqual(len(tr.needs(t)),1)
        self.assertEqual(t['cases'][0]['reminder'],'2026-12-22T08:00')
        self.assertEqual(len(tr.needs(self.send(1,'Sekalian saya mau booking jadwal pemasangan.'))),2)
    def test_closed_case_does_not_relink_ambiguous_message(self):
        self.send(3,'Sudah kami periksa.','staf')
        self.edit(3,'finish',note='Hasil pengecekan invoice diketahui.')
        self.assertEqual(self.t(3)['cases'][1]['stage'],tr.FOLLOW)
    def test_new_followup_after_long_gap(self):
        self.act('advance',minutes=10080)
        t=self.send(3,'Yang tadi bagaimana?')
        self.assertEqual(len(tr.needs(t)),2)
        self.assertTrue(t['workflow']['multi'])
        self.assertTrue(t['workflow']['respond'])
    def test_cancel_needs_verification(self):
        t=self.send(4,'Batalkan jadwal saya ya.')
        self.assertEqual(t['cases'][0]['stage'],tr.REPLY)
        self.assertEqual(self.edit(4,'finish',note='Pembatalan dikonfirmasi.')['stage'],tr.DONE)
    def test_two_separate_turns(self):
        self.send(1,'Apakah kampas rem tersedia?')
        self.send(1,'Kampas rem tersedia dan bisa dilakukan pergantian besok.','staf')
        self.send(1,'Jam berapa ya mbak?')
        self.send(1,'Jam 8 sudah bisa datang Pak','staf')
        t=self.send(1,'Baik saya akan datang jam 8 ya pak untuk mengganti kampas remnya')
        self.assertEqual(len(t['cases']),2)
        self.assertTrue(t['cases'][0]['confirm'])
        c=t['cases'][1]
        self.assertEqual((c['stage'],c['reference']['when']),(tr.FOLLOW,'2026-12-22T08:00'))
        self.assertIn('M004',c['evidence'])
        self.assertIn('M006',c['evidence'])
    def test_conflicting_dates(self):
        self.send(4,'Bisa datang besok.','staf')
        self.send(4,'Kalau lusa bisa jam berapa?')
        c=self.send(4,'Jam 8 sudah bisa datang.','staf')['cases'][0]
        self.assertFalse(c['due'])
    def test_update_fulfills_callback_not_request(self):
        t=self.send(2,'Bu, pemeriksaan masih dalam proses. Kami masih menunggu konfirmasi.','staf')
        c=t['cases'][0]
        self.assertEqual(c['commitments'][0]['status'],'Kabar disampaikan')
        self.assertFalse(c['closed'] or c['late'] or c['confirm'])
        self.assertEqual(t['workflow']['chat'],tr.FOLLOW)
    def test_no_duplicate_from_plan(self):
        t=self.t(5)
        self.assertIn('admin servis',t['cases'][0]['plan']['text'])
        self.assertFalse(t['cases'][0]['due'])
        self.assertTrue(t['workflow']['suggestion'])
        self.assertFalse(self.send(5,'Jangan hubungi saya lagi')['workflow']['suggestion'])
    def test_mock_api(self):
        import json
        t=self.t(5)
        def send(payload):
            self.assertNotIn('owner',json.dumps(payload['text']))
            self.assertNotIn('owner',payload['input'][0]['content'])
            body=dict(summary='Faktur masih ditunggu.',signals=[],proposals=[],reply='')
            return {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(body)}]}]}
        a=e.ai.analyze(t,e.START,'openai',send=send)
        self.assertEqual(a['source'],'openai')
        e.analyzed(t,e.START,a)
        self.assertEqual(t['workflow']['chat'],tr.FOLLOW)
    def test_migration(self):
        t=self.t(5)
        t['schema']=5
        t['cases'][0].update(manual_due=e.START,owner='Admin',stage='Terjadwal')
        tr.migrate(t)
        self.assertNotIn('owner',t['cases'][0])
        self.assertFalse(t['cases'][0]['due'])
        self.assertEqual(t['cases'][0]['stage'],tr.FOLLOW)
    def test_timeout(self):
        with patch.object(e.ai,'online',side_effect=TimeoutError()):
            a=e.ai.analyze(self.t(5),e.START,'openai')
        self.assertEqual((a['source'],a['error']),('offline','Batas waktu API'))

if __name__=='__main__':unittest.main()
