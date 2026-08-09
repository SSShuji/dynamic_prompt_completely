from dynamicprompts.wildcards import WildcardManager

from sd_dynamic_prompts.balanced_wildcards import (
    BalancedRandomPromptGenerator,
    BalancedWildcardHistory,
)


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_nested_wildcards_use_each_parent_once_per_cycle(tmp_path):
    _write(
        tmp_path / "SDXL" / "ill_situations.txt",
        "\n".join(
            [
                "__SDXL/ill_situations_1__",
                "__SDXL/ill_situations_2__",
                "__SDXL/ill_situations_3__",
            ]
        ),
    )
    _write(tmp_path / "SDXL" / "ill_situations_1.txt", "A1\nA2\n")
    _write(tmp_path / "SDXL" / "ill_situations_2.txt", "B1\nB2\n")
    _write(tmp_path / "SDXL" / "ill_situations_3.txt", "C1\nC2\n")

    history = BalancedWildcardHistory()
    generator = BalancedRandomPromptGenerator(
        WildcardManager(tmp_path),
        seed=123,
        history=history,
    )

    prompts = generator.generate("__SDXL/ill_situations__", 6)

    assert set(prompt[0] for prompt in prompts[:3]) == {"A", "B", "C"}
    assert set(prompt[0] for prompt in prompts[3:6]) == {"A", "B", "C"}


def test_each_child_file_keeps_independent_history(tmp_path):
    _write(tmp_path / "parent.txt", "__child_a__\n__child_b__\n")
    _write(tmp_path / "child_a.txt", "A1\nA2\n")
    _write(tmp_path / "child_b.txt", "B1\nB2\n")

    history = BalancedWildcardHistory()
    generator = BalancedRandomPromptGenerator(
        WildcardManager(tmp_path),
        seed=456,
        history=history,
    )

    prompts = generator.generate("__parent__", 4)

    assert set(prompt for prompt in prompts if prompt.startswith("A")) == {"A1", "A2"}
    assert set(prompt for prompt in prompts if prompt.startswith("B")) == {"B1", "B2"}


def test_history_is_shared_across_new_generator_instances(tmp_path):
    _write(tmp_path / "values.txt", "A\nB\nC\n")

    history = BalancedWildcardHistory()
    manager = WildcardManager(tmp_path)

    first = BalancedRandomPromptGenerator(manager, seed=1, history=history)
    first_value = first.generate("__values__", 1)[0]

    second = BalancedRandomPromptGenerator(manager, seed=1, history=history)
    second_value = second.generate("__values__", 1)[0]

    assert first_value != second_value


def test_wildcard_manager_shuffle_option_does_not_reset_history(tmp_path):
    _write(tmp_path / "values.txt", "A\nB\nC\n")

    history = BalancedWildcardHistory()
    manager = WildcardManager(tmp_path)
    manager.shuffle_wildcards = True
    generator = BalancedRandomPromptGenerator(
        manager,
        seed=789,
        history=history,
    )

    prompts = generator.generate("__values__", 3)

    assert set(prompts) == {"A", "B", "C"}


def test_reset_interval_resets_namespace_after_generated_prompt_count(tmp_path):
    _write(tmp_path / "values.txt", "A\nB\nC\nD\n")

    history = BalancedWildcardHistory()
    generator = BalancedRandomPromptGenerator(
        WildcardManager(tmp_path),
        seed=7,
        history=history,
        namespace="positive",
        reset_interval=2,
    )

    generator.generate("__values__", 2)
    assert history.prompt_counts()["positive"] == 2

    # The third prompt starts a new two-image history window.
    generator.generate("__values__", 1)
    assert history.prompt_counts()["positive"] == 1


def test_minus_one_keeps_file_exhaustion_behaviour(tmp_path):
    _write(tmp_path / "values.txt", "A\nB\nC\n")

    history = BalancedWildcardHistory()
    generator = BalancedRandomPromptGenerator(
        WildcardManager(tmp_path),
        seed=123,
        history=history,
        reset_interval=-1,
    )

    prompts = generator.generate("__values__", 6)

    assert set(prompts[:3]) == {"A", "B", "C"}
    assert set(prompts[3:]) == {"A", "B", "C"}


def test_reset_counters_are_independent_per_namespace(tmp_path):
    _write(tmp_path / "values.txt", "A\nB\nC\n")

    history = BalancedWildcardHistory()
    manager = WildcardManager(tmp_path)
    positive = BalancedRandomPromptGenerator(
        manager,
        seed=1,
        history=history,
        namespace="positive",
        reset_interval=2,
    )
    negative = BalancedRandomPromptGenerator(
        manager,
        seed=1,
        history=history,
        namespace="negative",
        reset_interval=2,
    )

    positive.generate("__values__", 3)
    negative.generate("__values__", 1)

    assert history.prompt_counts() == {"positive": 1, "negative": 1}
