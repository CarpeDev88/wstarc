import pathlib,sys,unittest,datetime
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import stewardship_check
class T(unittest.TestCase):
    def test_current_repo_passes(self):
        errs,notes=stewardship_check.check(today=datetime.date(2026,12,26))
        self.assertEqual(errs,[]); self.assertTrue(notes)
    def test_expired_detected(self):
        errs,_=stewardship_check.check(today=datetime.date(2099,1,1))
        self.assertTrue(any("expired" in e for e in errs))
if __name__=="__main__": unittest.main()
