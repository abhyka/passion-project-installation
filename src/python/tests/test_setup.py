import seen_twice


def test_package_can_be_imported():
    assert seen_twice.__version__ == "0.0.1"
