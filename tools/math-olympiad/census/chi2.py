# -*- coding: utf-8 -*-
# 两个检验，只留这一份实现。以前 chart.py 和临时脚本各写一套，同一批数据
# 报出过 p=0.0005 和 p=0.011 两个数（临时脚本那套是错的，夸大了显著性）。
import math

def chi2_p(obs, exp, df):
    """卡方拟合优度检验的上尾概率（下不完全 gamma 级数，不要 scipy）。"""
    x = sum((o - e) ** 2 / e for o, e in zip(obs, exp))
    a, xx = df / 2.0, x / 2.0
    if xx <= 0:
        return x, 1.0
    ap, summ, term = a, 1.0 / a, 1.0 / a
    for _ in range(500):
        ap += 1; term *= xx / ap; summ += term
        if abs(term) < abs(summ) * 1e-15:
            break
    return x, 1 - summ * math.exp(-xx + a * math.log(xx) - math.lgamma(a))

def z2p(w1, l1, w2, l2):
    """两个比例的双侧 z 检验。"""
    p = (w1 + w2) / (l1 + l2)
    z = (w1 / l1 - w2 / l2) / math.sqrt(p * (1 - p) * (1 / l1 + 1 / l2))
    return z, 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
