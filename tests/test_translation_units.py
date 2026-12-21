"""
tests/test_translation_units.py
================================
Unit tests for ``split_text_into_translation_units`` in ``backend/ai_logic``.

These tests cover:
- Abbreviations (``Dr.``, ``e.g.``, ``U.S.``) kept together with the next word
- Single-letter initials kept together (``J. R.``)
- Real sentence boundaries still split (``1994. That``)
- ``!`` and ``?`` still terminate sentences
"""

from __future__ import annotations

from backend.ai_logic import split_text_into_translation_units


def test_abbreviation_keeps_sentence_together():
    assert split_text_into_translation_units("Dr. Smith went home. Then he slept.") == [
        "Dr. Smith went home.",
        "Then he slept.",
    ]


def test_dotted_acronym_not_split():
    assert split_text_into_translation_units("The U.S. Army won. Really.") == [
        "The U.S. Army won.",
        "Really.",
    ]


def test_eg_kept_with_next_word():
    units = split_text_into_translation_units("Please send it e.g. tomorrow.")
    assert units == ["Please send it e.g. tomorrow."]


def test_fig_reference_not_split():
    units = split_text_into_translation_units("See fig. 3 and fig. 4 at 5p.m.")
    assert units == ["See fig. 3 and fig. 4 at 5p.m."]


def test_numbered_sentence_still_splits():
    assert split_text_into_translation_units("In 1994. That was the year.") == [
        "In 1994.",
        "That was the year.",
    ]


def test_single_letter_initials_kept_together():
    units = split_text_into_translation_units("J. R. Trailing ends now. Next part.")
    assert units == [
        "J. R. Trailing ends now.",
        "Next part.",
    ]


def test_exclamation_and_question_marks_still_split():
    assert split_text_into_translation_units("Hello world? Yes! Bye.") == [
        "Hello world?",
        "Yes!",
        "Bye.",
    ]


def test_closing_quote_stays_with_its_sentence():
    units = split_text_into_translation_units('He said "Stop." Then ran.')
    assert units == ['He said "Stop."', "Then ran."]


def test_closing_single_quote_stays_with_its_sentence():
    units = split_text_into_translation_units("She asked 'Why?' He answered.")
    assert units == ["She asked 'Why?'", "He answered."]


def test_exclamation_before_closing_quote_stays_with_sentence():
    units = split_text_into_translation_units('He yelled "Help!" She came.')
    assert units == ['He yelled "Help!"', "She came."]


def test_closing_bracket_absorbed_into_finished_sentence():
    # "(Stop.)" is a complete quoted unit; the closing bracket must not
    # be orphaned onto the next unit.
    units = split_text_into_translation_units("The guard called (Stop.) Then left.")
    assert units == ["The guard called (Stop.)", "Then left."]


def test_quoted_fragment_with_lowercase_follow_does_not_split():
    # "after" starts lowercase, so "quote." is not a real sentence end —
    # the quote must stay inline with the rest of the line.
    units = split_text_into_translation_units('Single "quote." after.')
    assert units == ['Single "quote." after.']


def test_chinese_sentences_split_without_spaces():
    # 。！？ are followed directly by the next character in CJK text, so the
    # "next char must be a space/quote/bracket" rule kept the whole paragraph as
    # one unit.
    assert split_text_into_translation_units(
        "\u4eca\u5929\u5929\u6c14\u5f88\u597d\u3002\u6211\u4eec\u53bb\u516c\u56ed\u5427\u3002\u660e\u5929\u518d\u8bf4\u3002"
    ) == [
        "\u4eca\u5929\u5929\u6c14\u5f88\u597d\u3002",
        "\u6211\u4eec\u53bb\u516c\u56ed\u5427\u3002",
        "\u660e\u5929\u518d\u8bf4\u3002",
    ]


def test_fullwidth_question_and_exclamation_split():
    assert split_text_into_translation_units(
        "\u4f60\u53bb\u5417\uff1f\u6211\u4e0d\u77e5\u9053\uff01\u771f\u7684\u3002"
    ) == [
        "\u4f60\u53bb\u5417\uff1f",
        "\u6211\u4e0d\u77e5\u9053\uff01",
        "\u771f\u7684\u3002",
    ]


def test_japanese_sentences_split():
    assert split_text_into_translation_units(
        "\u3053\u308c\u306f\u672c\u3067\u3059\u3002\u305d\u308c\u306f\u30da\u30f3\u3067\u3059\u3002"
    ) == [
        "\u3053\u308c\u306f\u672c\u3067\u3059\u3002",
        "\u305d\u308c\u306f\u30da\u30f3\u3067\u3059\u3002",
    ]


def test_cjk_closing_quote_stays_with_its_sentence():
    # 「停。」 is one unit; the closing bracket must not be orphaned onto the
    # next unit the way ASCII closing quotes are guarded against.
    assert split_text_into_translation_units(
        "\u7136\u540e\u4ed6\u8bf4\u300c\u505c\u3002\u300d\u63a5\u7740\u8d70\u4e86\u3002"
    ) == [
        "\u7136\u540e\u4ed6\u8bf4\u300c\u505c\u3002\u300d",
        "\u63a5\u7740\u8d70\u4e86\u3002",
    ]


def test_cjk_closing_parenthesis_stays_with_its_sentence():
    assert split_text_into_translation_units(
        "\u770b\u8fd9\u4e2a\uff08\u597d\u3002\uff09\u7136\u540e\u5462\uff1f"
    ) == [
        "\u770b\u8fd9\u4e2a\uff08\u597d\u3002\uff09",
        "\u7136\u540e\u5462\uff1f",
    ]


def test_mixed_cjk_and_ascii_text_splits():
    assert split_text_into_translation_units(
        "Hello world. \u4f60\u597d\u3002\u4e16\u754c\u3002"
    ) == [
        "Hello world. \u4f60\u597d\u3002",
        "\u4e16\u754c\u3002",
    ]


def test_single_cjk_sentence_is_unchanged():
    assert split_text_into_translation_units("\u7ed3\u675f\u3002") == [
        "\u7ed3\u675f\u3002"
    ]


def test_ascii_sentence_splitting_is_unchanged():
    # The full-width rule must not relax the ASCII rule. These are the exact
    # results on main before this change.
    assert split_text_into_translation_units("One. Two. Three.") == [
        "One.",
        "Two.",
        "Three.",
    ]
    assert split_text_into_translation_units("Version 1.2. Next") == [
        "Version 1.2.",
        "Next",
    ]
    assert split_text_into_translation_units("Dr. Smith went home. Then he slept.") == [
        "Dr. Smith went home.",
        "Then he slept.",
    ]
    assert split_text_into_translation_units('He said "Stop." Then ran.') == [
        'He said "Stop."',
        "Then ran.",
    ]


def test_translation_keeps_matching_fenced_blocks_intact():
    for block in (
        "~~~js\nfoo. Bar!\n\n# Code\n  ~~~~",
        "````md\n```js\nfoo. Bar!\n```\n````",
        "```md\n~~~\n```text\n    ```\nfoo. Bar!\n```",
    ):
        assert split_text_into_translation_units(f"Intro!\n{block}\nOutro?") == [
            "Intro!",
            block,
            "Outro?",
        ]


def test_translation_does_not_open_a_fence_on_inline_or_indented_code():
    for line in ("```inline```", "    ~~~", "\t~~~"):
        assert split_text_into_translation_units(f"{line}\n\nNext!") == [
            line.strip(),
            "Next!",
        ]


def test_leading_whitespace_before_an_abbreviation_is_ignored():
    assert split_text_into_translation_units("\u00a0Dr. Smith arrived. Next!") == [
        "Dr. Smith arrived.",
        "Next!",
    ]


def test_translation_fence_indentation_is_relative_to_the_list_item():
    for item, block in (
        ("- Example", "    ```js\n    const n = 1. Next!\n    ```"),
        ("- Example", "  ```js\n  const n = 1. Next!\n    ```"),
        ("- Example", "  ~~~js\n\tconst n = 1. Next!\n  ~~~"),
        ("- Example", " \t~~~js\n\n\t \n  \tcode. Next!\n\t~~~"),
        ("- Example", "  ~~~js\n\t  ~~~\n  code. Next!\n  \t~~~"),
        ("10. Example", "       ~~~\n    Code. Next!\n     ~~~"),
    ):
        assert split_text_into_translation_units(f"{item}\n\n{block}\n\nOutro?") == [
            item,
            block.strip(),
            "Outro?",
        ]


def test_translation_returns_to_the_enclosing_list_indent():
    text = (
        "- Outer\n  - Inner\n       ~~~\n    Code. Next!\n      ~~~\n    More!\n  End!"
    )
    assert split_text_into_translation_units(text) == [
        "- Outer",
        "  - Inner",
        "~~~\n    Code. Next!\n      ~~~",
        "More!",
        "End!",
    ]


def test_translation_leaves_the_list_on_dedent():
    text = "- Example\n  ~~~\n      ~~~\n  Code. Next!\nOutro?\n    ~~~\n\nEnd!"
    assert split_text_into_translation_units(text) == [
        "- Example",
        "~~~\n      ~~~\n  Code. Next!",
        "Outro?",
        "~~~",
        "End!",
    ]
