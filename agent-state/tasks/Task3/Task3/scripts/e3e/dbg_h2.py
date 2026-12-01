import pickle, os, collections
H, L = pickle.load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))
hh = [x for x in H if x.get('_dist') in ('鳳山區', '前鎮區')]
print('鳳山前鎮 H', len(hh))
print('建物型態', collections.Counter(x.get('建物型態') for x in hh).most_common(12))
print('建材', collections.Counter(x.get('主要建材') for x in hh).most_common(8))
print('完成年月 sample', [x.get('建築完成年月') for x in hh[:5]])
print('土地面積>0', sum(1 for x in hh if float(x.get('土地移轉總面積平方公尺') or 0) > 0))
print('交易標的', collections.Counter(x.get('交易標的') for x in hh).most_common(6))
