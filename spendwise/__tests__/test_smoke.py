def test_project_packages_are_importable() -> None:
    import ai
    import app
    import eval

    assert ai is not None
    assert app is not None
    assert eval is not None
