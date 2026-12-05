#!/usr/bin/env python
"""Raw-text mapping preserves the former rows, schema, order and rejection behavior. Plain-text sources need no
filter pass; overlapping output columns keep the source feature inference of the per-row map."""

import logging

import pytest
from datasets import Dataset, Features, Sequence, Value

from halo.data.pipeline.coordinated_map import coordinated_filter, coordinated_map
from halo.data.pipeline.map_cache_key import map_cache_file_name
from halo.data.pipeline.rejected_rows import build_rejection_row, is_valid_example
from halo.data.pipeline.text_rows import build_text_batch_processor
from halo.data.preprocessed import tokenization
from halo.data.preprocessed.metadata import PreprocessingConfig
from halo.data.preprocessed.tokenization import tokenize_dataset

EOS = 7
# Rows per writer batch in datasets' map, so a block of this many rejected rows fills a whole first batch.
_BATCH = 1000


@pytest.fixture(autouse=True)
def _isolated_datasets_cache(tmp_path, monkeypatch):
    """A fresh coordinated-op cache: a stale hit would skip the map under test."""
    monkeypatch.setenv("HF_DATASETS_CACHE", str(tmp_path / "hf_datasets"))


class _WordTokenizer:
    """Whitespace tokenizer; ``__empty__`` and whitespace-only text encode to no ids, as a tokenizer can."""

    name_or_path = "org/word-tokenizer"
    vocab_size = 32000
    bos_token = None
    bos_token_id = None
    chat_template = "{{ messages }}"

    def __init__(self, eos_token_id=EOS):
        self.eos_token_id = eos_token_id

    def __len__(self):
        return self.vocab_size

    def __call__(self, text, add_special_tokens=True, truncation=False, padding=False, max_length=None, **kwargs):
        words = [] if text == "__empty__" else text.split()
        ids = [2 + (len(word) * 31 + index) % 97 for index, word in enumerate(words)]
        if truncation and max_length is not None:
            ids = ids[:max_length]
        return {"input_ids": ids, "attention_mask": [1] * len(ids)}


def _former_row_processor(tokenizer, max_length, text_field, append_eos, truncate):
    """db5cca3f's build_text_row_processor, the oracle the batched map must reproduce."""
    eos_id = tokenizer.eos_token_id

    def process_row(row):
        text = row.get(text_field)
        if not isinstance(text, str) or not text:
            return build_rejection_row()
        ids = tokenizer(text, add_special_tokens=False, truncation=False)["input_ids"]
        add_eos = append_eos and eos_id is not None
        if truncate:
            cap = max_length - 1 if add_eos else max_length
            if len(ids) > cap:
                ids = ids[:cap]
        if add_eos:
            ids = ids + [eos_id]
        return {"input_ids": ids, "attention_mask": [1] * len(ids)}

    return process_row


def _former(dataset, tokenizer, max_length, append_eos, truncate, num_proc, text_field="text"):
    mapped = coordinated_map(
        dataset,
        _former_row_processor(tokenizer, max_length, text_field, append_eos, truncate),
        desc="former tokenize",
        num_proc=num_proc,
        remove_columns=list(dataset.column_names),
    )
    return coordinated_filter(mapped, is_valid_example, desc="former filter", num_proc=num_proc)


def _texts():
    long = " ".join(f"w{i}" for i in range(40))
    return ["one two three", "", "  \n", "__empty__", long, "four five", "", "six"]


def _config(append_eos, pack, num_proc, max_length=16):
    return PreprocessingConfig(
        model_name_or_path="fake/model",
        mode="text",
        max_length=max_length,
        append_eos=append_eos,
        pack_sequences=pack,
        num_proc=num_proc,
    )


@pytest.mark.parametrize("num_proc", [1, 2])
@pytest.mark.parametrize("pack", [False, True])
@pytest.mark.parametrize("append_eos", [False, True])
@pytest.mark.parametrize("eos_token_id", [EOS, None])
def test_matches_the_former_map_and_filter(eos_token_id, append_eos, pack, num_proc):
    tokenizer = _WordTokenizer(eos_token_id)
    dataset = Dataset.from_dict({"text": _texts() * 3})
    expected = _former(dataset, tokenizer, 16, append_eos, not pack, num_proc)

    actual = tokenize_dataset(dataset, tokenizer, _config(append_eos, pack, num_proc))

    assert actual.column_names == expected.column_names
    assert actual.features == expected.features
    assert actual["input_ids"] == expected["input_ids"]
    assert actual["attention_mask"] == expected["attention_mask"]


@pytest.mark.parametrize("num_proc", [1, 2])
@pytest.mark.parametrize("source_columns", [("input_ids",), ("attention_mask",), ("attention_mask", "input_ids")])
def test_source_output_columns_keep_former_features_and_order(source_columns, num_proc, caplog):
    columns = {name: [[-1]] * 4 for name in source_columns}
    columns["text"] = ["one two", "", "three", "__empty__"]
    features = Features({name: Sequence(Value("int64")) for name in source_columns} | {"text": Value("string")})
    dataset = Dataset.from_dict(columns, features=features)
    expected = _former(dataset, _WordTokenizer(), 16, True, True, num_proc)

    with caplog.at_level(logging.INFO):
        actual = tokenize_dataset(dataset, _WordTokenizer(), _config(True, False, num_proc))

    assert actual.column_names == expected.column_names
    assert actual.features == expected.features
    assert actual.to_dict() == expected.to_dict()
    assert "source features and column order" in caplog.text


@pytest.mark.parametrize("append_eos", [False, True])
def test_batch_callable_keeps_what_the_former_row_map_and_predicate_kept(append_eos):
    """Per row: empty text is dropped; text with no ids (whitespace here, ``__empty__``) is dropped without an EOS
    and kept as the EOS alone with one; order is kept."""
    texts = ["  \n", "", "__empty__", "a b", "c"]
    former = _former_row_processor(_WordTokenizer(), 16, "text", append_eos, True)
    kept = [row for row in (former({"text": text}) for text in texts) if is_valid_example(row)]

    out = build_text_batch_processor(_WordTokenizer(), max_length=16, append_eos=append_eos)({"text": texts})

    assert out == {"input_ids": [r["input_ids"] for r in kept], "attention_mask": [r["attention_mask"] for r in kept]}
    assert len(kept) == (4 if append_eos else 2)


@pytest.mark.parametrize("value", [None, 3, 2.5, ["a"], {"t": "a"}, b"a"])
def test_non_string_text_keeps_no_row(value):
    """Typed Arrow datasets cannot hold these beside strings, so the batch callable is called directly."""
    out = build_text_batch_processor(_WordTokenizer(), max_length=16)({"text": [value, "kept words"]})
    assert len(out["input_ids"]) == 1 and out["attention_mask"] == [[1, 1, 1]]


def test_missing_text_field_drops_every_row_and_fails_loud():
    dataset = Dataset.from_dict({"other": ["a b", "c d"]})
    with pytest.raises(ValueError, match="Every example in the 'train' split was dropped"):
        tokenize_dataset(dataset, _WordTokenizer(), _config(True, True, 1))


@pytest.mark.parametrize("pack", [False, True])
def test_truncation_reserves_eos_and_packing_keeps_the_overflow(pack):
    long = " ".join(f"w{i}" for i in range(40))
    row = tokenize_dataset(Dataset.from_dict({"text": [long]}), _WordTokenizer(), _config(True, pack, 1))[0]
    assert row["input_ids"][-1] == EOS
    assert len(row["input_ids"]) == (41 if pack else 16)


@pytest.mark.parametrize("num_proc", [1, 2])
def test_first_and_all_rejected_writer_batches_keep_typed_columns(num_proc):
    texts = [""] * _BATCH + ["real words here"] * _BATCH + [""] * _BATCH + ["more"] * 3
    dataset = Dataset.from_dict({"text": texts})
    expected = _former(dataset, _WordTokenizer(), 16, True, True, num_proc)

    actual = tokenize_dataset(dataset, _WordTokenizer(), _config(True, False, num_proc))

    assert len(actual) == _BATCH + 3
    assert actual.features == expected.features
    assert actual["input_ids"] == expected["input_ids"]


def test_all_rejected_split_fails_loud():
    with pytest.raises(ValueError, match="Every example in the 'train' split was dropped"):
        tokenize_dataset(Dataset.from_dict({"text": ["", "", ""]}), _WordTokenizer(), _config(True, True, 1))


def test_rejection_report_counts_match(caplog):
    dataset = Dataset.from_dict({"text": ["a", "", "b", ""]})
    with caplog.at_level(logging.INFO):
        tokenize_dataset(dataset, _WordTokenizer(), _config(True, True, 1))
    assert "Filtered out 2/4 examples (50.0%)" in caplog.text


def test_plain_text_mode_runs_no_filter_pass(monkeypatch):
    calls = []
    real = tokenization.coordinated_filter

    def counting_filter(*args, **kwargs):
        calls.append(kwargs.get("desc"))
        return real(*args, **kwargs)

    monkeypatch.setattr(tokenization, "coordinated_filter", counting_filter)
    tokenize_dataset(Dataset.from_dict({"text": ["a b", ""]}), _WordTokenizer(), _config(True, True, 1))
    assert calls == []


@pytest.mark.parametrize(
    "change", [{"max_length": 32}, {"append_eos": False}, {"truncate": False}, {"text_field": "body"}]
)
def test_output_affecting_knobs_change_the_map_cache_name(change):
    dataset = Dataset.from_dict({"text": ["a b"]})
    base = {"max_length": 16, "append_eos": True, "truncate": True, "text_field": "text"}
    names = {
        map_cache_file_name("map", build_text_batch_processor(_WordTokenizer(), **kwargs), dataset, "tok", {})
        for kwargs in (base, {**base, **change})
    }
    assert len(names) == 2


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
