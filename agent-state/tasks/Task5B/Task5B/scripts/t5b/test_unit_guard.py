import sys, os
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_yuan, unit_wan, selfcheck_units

print('① 萬/坪自動辨識:', unit_yuan(75.02), '元/坪（5B 事故場景：現被正確換算）')
print('② 元/坪直通:', unit_yuan(750200), '元/坪（5A 尺度不受影響）')
print('③ 分帶統一尺度: unit_wan(75.02)=', unit_wan(75.02), '/ unit_wan(750200)=', unit_wan(750200))
try:
    unit_yuan(50000)
    print('④ 模糊尺度: 未擋住（BUG）')
except ValueError as e:
    print('④ 模糊尺度被拒:', e)
try:
    selfcheck_units([{'id': 'X', 'unit': 75.02 * 10000 * 10000}])  # 反向事故：元再乘萬
    print('⑤ 反向超倍: 未擋住（BUG）')
except ValueError as e:
    print('⑤ 反向超倍被拒:', str(e)[:60])
try:
    selfcheck_units([{'id': 'Y', 'unit': 3.2}])  # 3.2萬/坪 = 3.2萬 < 5萬 下限
    print('⑥ 過低值: 未擋住（BUG）')
except ValueError as e:
    print('⑥ 過低值被拒:', str(e)[:60])
