import unittest
from roklib import queues as q

class TrainingPanel(unittest.TestCase):
    def test_hourglass(self):
        for name,price in (("m2_train200",12000),("m2_train250",12500)):
            im=q.sample(name)
            labels=q.read_text(im)
            self.assertEqual(q.batch_cost(im,labels),price)
            self.assertIsNone(q.batch_cost(im,[i for i in labels if i.cy<560]))
            im[592:619,950:1040]=0
            self.assertIsNone(q.batch_cost(im,[i for i in labels if i.cy<592]))

    def test_sleeping_camps(self):
        im=q.sample("troop_ready").copy()
        for name,x,y in (("stable",708,239),("infantry",572,336)):
            tpl=q.sample("m2_idle_"+name)
            im[y:y+118,x:x+124]=tpl
            # Tap the building centre; +90 lands on the animated troops below.
            self.assertEqual(q.idle(im,name),(name,x+62,y+59))
