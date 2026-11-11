from eval.data.generator import generate_users, load_personas


def test_generates_three_users():
    users, categories = generate_users(load_personas(), 1337)

    assert len(users) == 3
    assert len({user["id"] for user in users}) == 3
    assert len({user["email"] for user in users}) == 3


def test_user_and_category_ids_are_deterministic():
    first = generate_users(load_personas(), 1337)
    second = generate_users(load_personas(), 1337)

    assert first == second


def test_different_seeds_produce_different_ids():
    first_users, _ = generate_users(load_personas(), 1337)
    second_users, _ = generate_users(load_personas(), 42)

    assert [u["id"] for u in first_users] != [u["id"] for u in second_users]


def test_categories_belong_to_correct_users():
    users, categories = generate_users(load_personas(), 1337)

    categories_by_user = {
        user["id"]: {
            category["name"]
            for category in categories
            if category["user_id"] == user["id"]
        }
        for user in users
    }

    assert (
        "Rent"
        not in categories_by_user[
            next(u["id"] for u in users if u["email"] == "student@example.test")
        ]
    )
