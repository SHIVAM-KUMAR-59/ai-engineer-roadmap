from eval.data.generator import load_catalog, load_personas


def test_load_catalog():
    catalog = load_catalog()

    assert len(catalog.categories) == 12
    assert len(catalog.description_styles) >= 40


def test_load_personas():
    personas = load_personas()

    assert len(personas.personas) == 3
    assert {persona.id for persona in personas.personas} == {
        "student",
        "salaried_professional",
        "freelancer",
    }
