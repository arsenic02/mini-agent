from utils import clamp

def discount(price, pct):
    pct = clamp(pct, 0, 100)
    return price - pct / 100