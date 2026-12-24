"""python3 test_pit.py    Checks that nothing filed later can leak in, and that returns handle splits, dividends, demergers and exits."""
import unittest,pit,returns,panel,parse,run
def f(e,filed,adj=10,rev=100,sh=1.0,**k): return dict(e=e,b='C',filed=filed,fin=False,sh=sh,y=dict(rev=rev,adj=adj,own=adj,op=20,pbt=14,int=2),q=dict(rev=rev/4,adj=adj/4),bs=dict(eq=50,tot=120,debt=20,cash=5),cf=dict(cfo=12,lease=1,fcf=5),**k)
class T(unittest.TestCase):
    def test_not_known_until_filed(self):
        a,b=f('2023-03-31','2023-05-10T18:00:00',10),f('2024-03-31','2024-05-20T18:00:00',99)
        self.assertEqual(pit.figures([a,b],[],'2024-05-19',10)['adj'],10);self.assertEqual(pit.figures([a,b],[],'2024-05-20',10)['adj'],10)   # same day: may be after the close
        self.assertEqual(pit.figures([a,b],[],'2024-05-21',10)['adj'],99)
    def test_later_filings_change_nothing(self):
        L=[f('2022-03-31','2022-05-10T18:00:00'),f('2023-03-31','2023-05-10T18:00:00')];late=f('2024-03-31','2024-05-20T18:00:00',99,999,5.0);self.assertEqual(pit.figures(L,[],'2023-07-03',10),pit.figures(L+[late],[],'2023-07-03',10))
    def test_later_split_changes_nothing(self):
        L=[f('2023-03-31','2023-05-10T18:00:00')];self.assertEqual(pit.figures(L,[],'2023-07-03',10),pit.figures(L,[('2023-07-04',5.0,0,False)],'2023-07-03',10))
    def test_split_between_filing_and_day(self):
        L=[f('2023-03-31','2023-05-10T18:00:00')];self.assertAlmostEqual(pit.figures(L,[('2023-06-01',5.0,0,False)],'2023-07-03',2)['mc'],pit.figures(L,[],'2023-05-15',10)['mc'])
    def test_share_issue_shows_but_split_does_not(self):
        a,b=f('2022-03-31','2022-05-10T18:00:00',sh=1.0),f('2023-03-31','2023-05-10T18:00:00',sh=2.2);self.assertAlmostEqual(pit.figures([a,b],[('2022-10-01',2.0,0,False)],'2023-07-03',10)['iss'],.1)
    def test_old_results_expire(self): self.assertIsNone(pit.figures([f('2022-03-31','2022-05-10T18:00:00')],[],'2023-09-01',10))
    def test_nothing_filed(self): self.assertIsNone(pit.figures([f('2023-03-31','2023-05-10T18:00:00')],[],'2023-05-01',10))
    def test_quarters(self): self.assertEqual(pit.quarters_back('2024-03-31',4),['2024-03-31','2023-12-31','2023-09-30','2023-06-30'])
    def test_split_return(self): self.assertAlmostEqual(returns.chain([('2023-01-01',100),('2023-01-02',21)],[('2023-01-02',5.0,0,False)])[-1],1.05)
    def test_dividend_return(self): self.assertAlmostEqual(returns.chain([('2023-01-01',100),('2023-01-02',98)],[('2023-01-02',1.0,3.0,False)])[-1],1.01)
    def test_demerger_day_is_flat(self): self.assertAlmostEqual(returns.chain([('2023-01-01',100),('2023-01-02',60),('2023-01-03',66)],[('2023-01-02',1.0,0,True)])[-1],1.1)
    def test_action_before_start_ignored(self): self.assertAlmostEqual(returns.chain([('2023-01-05',100),('2023-01-06',110)],[('2023-01-02',5.0,0,False)])[-1],1.1)
    def test_action_text(self):
        self.assertEqual(panel.factors('Bonus 1:2')[0],1.5);self.assertEqual(panel.factors('Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share')[0],5)
        self.assertEqual(panel.factors('Interim Dividend - Rs 18 Per Share Special Dividend - Rs 40 Per Share')[1],58);self.assertEqual(panel.factors('Annual General Meeting/Dividend Rs 2.70/-')[1],2.7);self.assertTrue(panel.factors('Demerger')[2])
    def test_one_off_removed(self): self.assertAlmostEqual(parse.pl(dict(RevenueFromOperations=1e9,ProfitBeforeTax=3e8,ExceptionalItemsBeforeTax=1e8,ProfitLossForPeriod=2.2e8,ProfitOrLossAttributableToOwnersOfParent=2.2e8))['adj'],14.5)
    def test_rename_chain(self): self.assertEqual(panel.current('A','20200101',{'A':[('20210101','B')],'B':[('20220101','C')]}),'C');self.assertEqual(panel.current('A','20210601',{'A':[('20210101','B')]}),'A')
    def test_rank(self):
        R=[dict(s=str(i),v=i) for i in range(10)];r=run.ranks(R,'v');self.assertEqual((r['0'],r['9']),(5,95));self.assertEqual(run.ranks(R,'v',True)['0'],95)
    def test_samples_do_not_overlap(self):
        z=dict(day='2024-09-02',ends={3:'2024-12-02',6:'2025-03-03'});self.assertTrue(run.DEV(z,3));self.assertFalse(run.DEV(z,6));self.assertFalse(run.HOLD(z,3))
if __name__=='__main__': unittest.main()
