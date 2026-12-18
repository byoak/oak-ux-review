import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image

CLI = Path(__file__).resolve().parents[1]/'scripts'/'oak.py'

class Audit(unittest.TestCase):
    def cmd(self, action, status=0):
        x = subprocess.run([sys.executable, str(CLI), action, str(self.root)], capture_output=True, text=True)
        self.assertEqual(x.returncode, status, x.stderr+x.stdout)
        return x.stdout+x.stderr

    def save(self):
        self.file.write_text(json.dumps(self.d),encoding='utf8')

    def turn(self, values):
        return dict(scores={k:[[v,'现场检查 '+name] for name in names] for (k,names),v in zip(self.d['rubric'].items(),values)}, checks='桌面、窄屏与键盘回归', verified=True, change='恢复入口')

    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.file=self.root/'review.json'
        self.cmd('init'); self.d=json.loads(self.file.read_text())
        self.d.update(title='<script>test</script>',task='确认订单',scope='测试环境', rationale='阅读任务',limits='没有真实流量', issues=[dict(id='Q1',priority='P1',title='支付入口',problem='按钮被遮挡',why='用户无法继续',fix='固定入口',accept='长页也可提交',benefit='减少滚动',metric='滚动次数',state='open',result='未修改')], pairs=[dict(title='订单',context='同一订单，桌面',before='b.png',after='a.png',marks=[dict(id='Q1',before=[2,4,44,24],after=[2,35,44,52])])],
            copy=dict(standard='目标用户不看文档能知道点下去会怎样',glossary=[dict(term='支付 / 付款',current='支付、付款混用',decision='统一用「支付」',note='按钮、错误同改')],
                      pages=[dict(name='确认订单',items=[dict(where='提交按钮',before='付款',risk='不知道是否已经支付',after='支付订单',accept='点击后只提交一次并显示状态',issue='Q1')])],
                      keep=['订单','支付']))
        self.d['rounds']=[self.turn([7.6,7.3,7.6,7.5])]; self.save()
        for f,c in [('b','white'),('a','gray')]:Image.new('RGB',(100,90),c).save(self.root/(f+'.png'))

    def begin(self):
        self.assertIn('75.1',self.cmd('score')); self.assertTrue((self.root/'diagnosis.md').is_file()); self.cmd('seal')
        self.d['issues'][0].update(state='fixed',result='点击成功'); self.d['rounds'].append(self.turn([9.4,9.7,9.6,9.4])); self.save()

    def test_flow(self):
        self.begin(); self.assertIn('95.35',self.cmd('review')); self.cmd('report')
        text=(self.root/'report.html').read_text(); self.assertIn('data:image/png;base64,',text); self.assertNotIn('<script>test',text); self.assertIn('95.35',text); self.assertEqual(len(list((self.root/'annotated').glob('*.png'))),2)

    def test_copy_required(self):
        self.d.pop('copy'); self.save(); self.cmd('score',1)

    def test_copy_invalid_ref(self):
        self.d['copy']['pages'][0]['items'][0]['issue']='Q9'; self.save(); self.cmd('score',1)

    def test_summary_tables(self):
        out=self.cmd('summary')
        self.assertIn('| 维度 | 均分 | 权重 | 贡献 |',out)
        self.assertIn('| 术语 / 对象 | 当前叫法 | 决定 | 说明 |',out)
        self.assertIn('| 页面 | 位置 | 原词 | 改成什么 | 验收 |',out)
        self.assertIn('统一用「支付」',out)
        self.assertFalse((self.root/'summary.md').exists())

    def test_copy_rendered(self):
        out=self.cmd('score')
        diag=(self.root/'diagnosis.md').read_text()
        self.assertIn('文案与术语审查',diag); self.assertIn('统一用「支付」',diag); self.assertIn('提交按钮',diag); self.assertIn('保留不改的领域词',diag)
        self.begin(); self.cmd('review'); self.cmd('report')
        report=(self.root/'report.html').read_text()
        self.assertIn('id="copy"',report); self.assertIn('支付订单',report); self.assertNotIn('$copy',report)

    def test_unbranded_html(self):
        import re
        self.begin(); self.cmd('review'); self.cmd('report')
        report = self.root/'report.html'
        markup = re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+', '', report.read_text(encoding='utf8'))
        self.assertEqual(re.findall('oak', report.name + markup, re.I), [])

    def test_threshold(self):
        self.d['target']=95.36; self.save(); self.begin(); self.cmd('review',2); self.cmd('report',2)
        self.d['rounds'].append(self.turn([9.8]*4)); self.save(); self.cmd('review'); self.cmd('report')

    def test_strict(self):
        self.d.update(target=95.35,strict=True); self.save(); self.begin(); self.cmd('review',2)

    def test_new_issue(self):
        self.begin(); self.d['issues'].append(dict(self.d['issues'][0],id='Q2',priority='P0',state='open')); self.save(); self.cmd('review',2)
        self.d['issues'].pop(); self.d['rounds'].append(self.turn([10]*4)); self.save(); self.cmd('review',1)

    def test_after_reused(self):
        self.begin(); self.cmd('review'); self.d['pairs'][0]['after']='b.png'; self.save(); self.cmd('report',1)

    def test_gate(self):
        self.d['issues'][0]['priority']='P0'; self.save(); self.begin(); self.d['issues'][0]['state']='open'; self.save(); self.cmd('review',2)

    def test_no_evidence(self):
        self.begin(); self.d['rounds'][1]['verified']=False; self.save(); self.cmd('review',2)

    def test_lock(self):
        self.begin(); self.d['target']=80; self.save(); self.cmd('review',1)

    def test_original(self):
        self.begin(); Image.new('RGB',(100,90),'blue').save(self.root/'b.png'); self.cmd('review',1)

    def test_bad_score(self):
        self.d['rounds'][0]['scores']['视觉'][0][0]=11; self.save(); self.cmd('score',1)

    def test_bad_weight(self):
        self.d['weights']['交互']=26; self.save(); self.cmd('score',1)

    def test_bad_image(self):
        self.begin(); self.cmd('review'); Image.new('RGB',(120,90)).save(self.root/'a.png'); self.cmd('report',1)

    def test_bad_box(self):
        self.begin(); self.cmd('review'); self.d['pairs'][0]['marks'][0]['after'][2]=101; self.save(); self.cmd('report',1)

if __name__=='__main__':unittest.main()
