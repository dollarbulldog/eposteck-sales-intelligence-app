import unittest
from engine import *
class Tests(unittest.TestCase):
    def test_scope(self):
        p=normalize({"Project Name":"A","Country":"Vietnam"})
        self.assertFalse(scope(p,True))
        self.assertTrue(scope(normalize({"Project Name":"B","Country":"Thailand"})))
        self.assertFalse(scope(normalize({"Project Name":"C"})))
        self.assertTrue(scope(normalize({"Project Name":"C"}),True))
    def test_rank(self):
        p=normalize({"Project Name":"Hotel","Description":"post-tensioned reinforced concrete building","floors":20,"stage":"Design","developer":"Owner","consultant":"Engineer"})
        self.assertEqual(score(p)["base_score"],100)
        q=normalize({"Project Name":"Warehouse","Description":"steel frame","stage":"Completed"})
        self.assertLess(score(q)["base_score"],40)
        self.assertLess(merge_ai(q,score(q),dict(adjustment=15,reason="x",next_action="x",uncertainty="x"))["score"],40)
    def test_validation(self):
        p=normalize({"Project Name":"A"})
        with self.assertRaises(ValueError): merge_ai(p,score(p),{"adjustment":100})
    def test_dedup(self):
        a=normalize({"Project Name":"A","Project ID":"1","Country":"Thailand"})
        b=normalize({"Project Name":"A","Project ID":"1","Stage":"Tender"})
        self.assertEqual(len(dedup([a,b])),1)
        self.assertEqual(dedup([a,b])[0]["country"],"Thailand")
    def test_ai_payload(self):
        p=normalize({"Project Name":"A","developer":"PRIVATE PERSON"})
        self.assertNotIn("PRIVATE PERSON",ai_input(p,["new criterion"],score(p)))
        self.assertIn("new criterion",ai_input(p,["new criterion"],score(p)))
if __name__=="__main__": unittest.main()
