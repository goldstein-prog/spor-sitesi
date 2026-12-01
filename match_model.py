"""Kramponomi maç modeli: kazanma ihtimali (açık formül).

Takım gücü  r = 0,55 x ln(kadro değeri / lig ortalaması) + 0,45 x (maç başı averaj)
Beklenen gol (Poisson):  ev = 1,45 x e^(0,32 x (r_ev - r_dep)),  deplasman = 1,15 x e^(-0,32 x (r_ev - r_dep))
1,45 / 1,15: Avrupa liglerinde ev sahibi ve deplasman takımının maç başı ortalama golü (iç saha avantajı).
Ev, beraberlik ve deplasman ihtimali iki bağımsız Poisson dağılımından (0-10 gol) hesaplanır.
Bahis oranı kullanılmaz; model sadece kadro değeri, sezon averajı ve iç saha avantajına bakar.
"""
import math

W_VALUE, W_GD, K = 0.55, 0.45, 0.32
HOME_GOALS, AWAY_GOALS = 1.45, 1.15


def rating(total, league_mean, gd_per_game):
    return W_VALUE * math.log(max(total, 0.01) / max(league_mean, 0.01)) + W_GD * gd_per_game


def _pois(lam, k):
    return math.exp(-lam) * lam ** k / math.factorial(k)


def probs(r_home, r_away):
    d = r_home - r_away
    lh, la = HOME_GOALS * math.exp(K * d), AWAY_GOALS * math.exp(-K * d)
    ph = pd = pa = 0.0
    best, best_p = (1, 1), 0.0
    for i in range(11):
        for j in range(11):
            p = _pois(lh, i) * _pois(la, j)
            if i > j:
                ph += p
            elif i == j:
                pd += p
            else:
                pa += p
            if p > best_p:
                best, best_p = (i, j), p
    s = ph + pd + pa
    return {"home": ph / s, "draw": pd / s, "away": pa / s, "xg_home": lh, "xg_away": la, "score": best}
