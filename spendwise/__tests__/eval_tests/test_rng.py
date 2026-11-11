from eval.data.generator import make_rng


def test_same_seed_and_namespace_produce_same_sequence():
    first = make_rng(1337, "student")
    second = make_rng(1337, "student")

    assert [first.randint(1, 1000) for _ in range(10)] == [
        second.randint(1, 1000) for _ in range(10)
    ]


def test_different_namespaces_produce_different_sequences():
    first = make_rng(1337, "student")
    second = make_rng(1337, "professional")

    assert [first.randint(1, 1000) for _ in range(10)] != [
        second.randint(1, 1000) for _ in range(10)
    ]


def test_different_seeds_produce_different_sequences():
    first = make_rng(1337, "student")
    second = make_rng(42, "student")

    assert [first.randint(1, 1000) for _ in range(10)] != [
        second.randint(1, 1000) for _ in range(10)
    ]
