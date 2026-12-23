from mapwise.qc import technical


def test_new_long_videos_are_8_to_10_minutes():
    assert technical.duration_range("long", "L005_uji") == (480, 600)
    assert technical.duration_range("long") == (480, 600)


def test_videos_approved_under_the_5_minute_rule_keep_it():
    assert technical.duration_range("long", "L004_highjump") == (270, 390)
    assert technical.duration_range("long", "L0040_uji") == (480, 600)


def test_shorts_are_unchanged():
    assert technical.duration_range("short", "0036_uji") == (20, 27)
