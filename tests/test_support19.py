import unittest
from roklib.inventory import next_item
from roklib.auto import sample
from roklib.ocr import OCRItem
from roklib.support import decide
from roklib.notices import mail_action

class Support19(unittest.TestCase):
    def test_items(self):
        i=sample('notice_bag2').copy()
        i[302:343,330:372]=i[302:343,164:206]
        a=next_item(i)
        b=next_item(i,[a])
        self.assertEqual((a[0],b[0]),('preview_item','preview_item'))
        self.assertGreater(b[1]-a[1],100)
        self.assertEqual(next_item(i,[a,b])[0],'leave_bag')
        i[59:104,1092:1136]=0
        self.assertIsNone(next_item(i))
    def test_mail(self):
        self.assertEqual(mail_action(sample('report6'),[('system_mail',570,40)])[0],'close_mail')
    def test_words(self):
        for row in [('LIENMINH','YEUCAUTROGIUP','GIUPTATCA'),('NHIEMVUNGAY','PHANTHUONG','NHAN')]:
            items=[OCRItem(t,t,.97,100,100,90,90,20,20) for t in row]
            self.assertTrue(decide(items))
            self.assertFalse(decide(items+[OCRItem('DAQUY','DAQUY',.99,100,100,90,90,20,20)]))
