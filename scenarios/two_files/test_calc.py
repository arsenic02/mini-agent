from calc import discount

def test_discount():
    assert discount(200, 10) == 180

def test_discount_clamped():
    assert discount(100, 150) == 0