from services import calculate_total, make_pickup_pin, make_order_code

def test_total_bw_single():
    total, rate = calculate_total(10, 2, "bw", "single", 2.5, 5.0, "none")
    assert rate == 2.5
    assert total == 50.0

def test_total_double_sided():
    total, _ = calculate_total(10, 1, "bw", "double", 2.5, 5.0, "none")
    assert total == 12.5

def test_codes():
    assert len(make_pickup_pin()) == 4
    assert make_order_code().startswith("PD-")
